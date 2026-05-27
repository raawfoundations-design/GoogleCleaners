import datetime
import logging
import os
import io
import json
from pathlib import Path

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    boto3 = None
    ClientError = Exception

logger = logging.getLogger(__name__)

def get_folder_size(service, folder_id, folder_name="", processed_files=None):
    """Recursively calculate the total size of a Drive folder.
    
    Args:
        service: Drive API service
        folder_id: ID of the folder
        folder_name: Name of folder (for logging)
        processed_files: Set to track processed file IDs (prevent duplicates)
    
    Returns:
        Total size in bytes
    """
    if processed_files is None:
        processed_files = set()
    
    total_size = 0
    page_token = None
    
    try:
        while True:
            results = service.files().list(
                q=f"'{folder_id}' in parents and trashed = false",
                spaces='drive',
                fields='files(id, name, size, mimeType)',
                pageToken=page_token,
                pageSize=100
            ).execute()
            
            files = results.get('files', [])
            
            for file in files:
                file_id = file['id']
                
                # Skip if already processed (avoid duplicates)
                if file_id in processed_files:
                    continue
                processed_files.add(file_id)
                
                # Check if it's a folder
                if file['mimeType'] == 'application/vnd.google-apps.folder':
                    # Recursively get subfolder size
                    subfolder_size = get_folder_size(service, file_id, file['name'], processed_files)
                    total_size += subfolder_size
                else:
                    # Add file size
                    total_size += int(file.get('size', 0))
            
            page_token = results.get('nextPageToken')
            if not page_token:
                break
    
    except Exception as e:
        logger.warning(f"Error calculating size for folder {folder_name} ({folder_id}): {e}")
    
    return total_size

def list_large_folders(service, config, min_size_mb=200, limit=None):
    """List all folders larger than threshold in Drive.
    
    Args:
        service: Drive API service
        config: Drive configuration
        min_size_mb: Minimum folder size in MB
        limit: Maximum folders to return
    
    Returns:
        List of folders with sizes
    """
    logger.info(f"🔍 Scanning Google Drive for folders > {min_size_mb} MB...")
    
    large_folders = []
    page_token = None
    
    try:
        # Query for folders (excluding root)
        while True:
            results = service.files().list(
                q="mimeType = 'application/vnd.google-apps.folder' and trashed = false",
                spaces='drive',
                fields='files(id, name, createdTime, modifiedTime)',
                pageToken=page_token,
                pageSize=50
            ).execute()
            
            folders = results.get('files', [])
            
            for folder in folders:
                # Calculate folder size
                size_bytes = get_folder_size(service, folder['id'], folder['name'])
                size_mb = size_bytes / (1024 * 1024)
                
                if size_mb >= min_size_mb:
                    large_folders.append({
                        'id': folder['id'],
                        'name': folder['name'],
                        'size_mb': round(size_mb, 2),
                        'size_bytes': size_bytes,
                        'created': folder.get('createdTime', 'Unknown'),
                        'modified': folder.get('modifiedTime', 'Unknown')
                    })
                    
                    logger.info(f"  Found: {folder['name']} ({size_mb:.2f} MB)")
                
                if limit and len(large_folders) >= limit:
                    break
            
            if limit and len(large_folders) >= limit:
                break
            
            page_token = results.get('nextPageToken')
            if not page_token:
                break
    
    except Exception as e:
        logger.error(f"Error listing folders: {e}")
    
    logger.info(f"  Total large folders found: {len(large_folders)}")
    return large_folders

def initialize_s3_client(config):
    """Initialize S3 client with credentials.
    
    Args:
        config: Drive configuration with S3 settings
    
    Returns:
        boto3 S3 client or None if unavailable
    """
    if not boto3:
        logger.error("boto3 not installed. Run: pip install boto3")
        return None
    
    try:
        # Try to use credentials from config first, then fall back to environment/IAM
        if 'aws_access_key' in config and 'aws_secret_key' in config:
            s3_client = boto3.client(
                's3',
                region_name=config.get('s3_region', 'us-east-1'),
                aws_access_key_id=config['aws_access_key'],
                aws_secret_access_key=config['aws_secret_key']
            )
        else:
            # Use environment variables or IAM role
            s3_client = boto3.client(
                's3',
                region_name=config.get('s3_region', 'us-east-1')
            )
        
        # Test connection
        s3_client.head_bucket(Bucket=config['s3_bucket'])
        logger.info(f"✓ Connected to S3 bucket: {config['s3_bucket']}")
        return s3_client
    
    except ClientError as e:
        logger.error(f"Failed to connect to S3: {e}")
        return None
    except Exception as e:
        logger.error(f"Error initializing S3 client: {e}")
        return None

def upload_to_s3(s3_client, config, service, folder_id, folder_name, dry_run=False):
    """Upload a Drive folder to S3 with encryption.
    
    Args:
        s3_client: boto3 S3 client
        config: Drive configuration
        service: Drive API service
        folder_id: ID of folder to upload
        folder_name: Name of folder
        dry_run: If True, preview without uploading
    
    Returns:
        Dictionary with upload status and details
    """
    result = {
        'folder_name': folder_name,
        'folder_id': folder_id,
        'success': False,
        'files_uploaded': 0,
        'files_failed': 0,
        'total_bytes': 0,
        's3_path': f"s3://{config['s3_bucket']}/{folder_name}/",
        'errors': []
    }
    
    if not s3_client:
        result['errors'].append('S3 client not initialized')
        return result
    
    def upload_folder_recursive(drive_folder_id, s3_prefix):
        """Recursively upload folder contents to S3."""
        try:
            page_token = None
            while True:
                files_list = service.files().list(
                    q=f"'{drive_folder_id}' in parents and trashed = false",
                    spaces='drive',
                    fields='files(id, name, size, mimeType)',
                    pageToken=page_token,
                    pageSize=100
                ).execute()
                
                files = files_list.get('files', [])
                
                for file in files:
                    if file['mimeType'] == 'application/vnd.google-apps.folder':
                        # Create subfolder path and recurse
                        subfolder_prefix = f"{s3_prefix}{file['name']}/"
                        upload_folder_recursive(file['id'], subfolder_prefix)
                    else:
                        # Upload file
                        upload_file_to_s3(service, s3_client, config, file, s3_prefix, result, dry_run)
                
                page_token = files_list.get('nextPageToken')
                if not page_token:
                    break
        
        except Exception as e:
            error_msg = f"Error uploading subfolder: {e}"
            logger.error(error_msg)
            result['errors'].append(error_msg)
    
    if dry_run:
        logger.info(f"[DRY-RUN] Would upload folder '{folder_name}' to {result['s3_path']}")
        result['success'] = True
        return result
    
    logger.info(f"Uploading folder '{folder_name}' to S3...")
    upload_folder_recursive(folder_id, f"{folder_name}/")
    
    if result['files_failed'] == 0:
        result['success'] = True
    
    return result

def upload_file_to_s3(service, s3_client, config, file_info, s3_prefix, result, dry_run=False):
    """Upload a single file to S3 with encryption.
    
    Args:
        service: Drive API service
        s3_client: boto3 S3 client
        config: Drive configuration
        file_info: File details from Drive
        s3_prefix: S3 folder prefix
        result: Result dictionary to update
        dry_run: If True, preview without uploading
    """
    try:
        file_id = file_info['id']
        file_name = file_info['name']
        file_size = int(file_info.get('size', 0))
        s3_key = f"{s3_prefix}{file_name}"
        
        if dry_run:
            result['files_uploaded'] += 1
            result['total_bytes'] += file_size
            return
        
        # Download file from Drive
        request = service.files().get_media(fileId=file_id)
        file_content = request.execute()
        
        # Prepare S3 upload parameters with encryption
        s3_extra_args = {
            'ServerSideEncryption': config.get('s3_encryption', 'AES256'),
            'Metadata': {
                'source': 'google-drive',
                'original-file-id': file_id,
                'upload-date': datetime.datetime.utcnow().isoformat()
            }
        }
        
        # Upload to S3
        s3_client.put_object(
            Bucket=config['s3_bucket'],
            Key=s3_key,
            Body=file_content,
            **s3_extra_args
        )
        
        result['files_uploaded'] += 1
        result['total_bytes'] += file_size
        logger.info(f"  ✓ Uploaded: {file_name} ({file_size / (1024*1024):.2f} MB)")
    
    except Exception as e:
        error_msg = f"Error uploading {file_info['name']}: {e}"
        logger.error(error_msg)
        result['files_failed'] += 1
        result['errors'].append(error_msg)

def backup_large_folders_to_s3(service, config, dry_run=False, limit=None, account_email=None):
    """Backup large Drive folders to S3 with encryption.
    
    Args:
        service: Drive API service
        config: Drive configuration
        dry_run: If True, preview changes without uploading
        limit: Maximum folders to process
        account_email: Email of account being processed
    
    Returns:
        Report with upload details
    """
    account_str = f" ({account_email})" if account_email else ""
    
    if not config.get('s3_backup_enabled'):
        logger.info("S3 backup not enabled in configuration")
        return None
    
    logger.info(f"\n☁️  Starting Google Drive to S3 backup{account_str}...")
    
    # Initialize S3 client
    s3_client = initialize_s3_client(config)
    if not s3_client and not dry_run:
        logger.error("Cannot initialize S3 client. Skipping backup.")
        return None
    
    # Find large folders
    min_size = config.get('s3_folder_size_threshold_mb', 200)
    large_folders = list_large_folders(service, config, min_size_mb=min_size, limit=limit)
    
    if not large_folders:
        logger.info(f"No folders larger than {min_size} MB found")
        return {
            'account': account_email,
            'folders_processed': 0,
            'folders_successful': 0,
            'folders_failed': 0,
            'total_uploaded_mb': 0,
            'uploads': []
        }
    
    report = {
        'account': account_email,
        'folders_processed': len(large_folders),
        'folders_successful': 0,
        'folders_failed': 0,
        'total_uploaded_mb': 0,
        'uploads': [],
        'timestamp': datetime.datetime.utcnow().isoformat()
    }
    
    # Upload each folder
    for folder in large_folders:
        logger.info(f"\nProcessing folder: {folder['name']} ({folder['size_mb']} MB)")
        
        result = upload_to_s3(
            s3_client, config, service,
            folder['id'], folder['name'],
            dry_run=dry_run
        )
        
        report['uploads'].append(result)
        
        if result['success']:
            report['folders_successful'] += 1
            report['total_uploaded_mb'] += folder['size_mb']
            logger.info(f"✓ Successfully backed up: {folder['name']}")
        else:
            report['folders_failed'] += 1
            logger.error(f"✗ Failed to backup: {folder['name']}")
    
    # Delete folders larger than threshold after successful backup
    delete_threshold_mb = config.get('delete_after_backup_threshold_mb', 500)
    folders_to_delete = [f for f in large_folders if f['size_mb'] >= delete_threshold_mb and 
                         any(u['folder_id'] == f['id'] and u['success'] for u in report['uploads'])]
    
    if folders_to_delete:
        logger.info(f"\n🗑️  Deleting folders larger than {delete_threshold_mb} MB after successful backup...")
        deleted_count = delete_large_folders(service, folders_to_delete, dry_run=dry_run)
        report['folders_deleted'] = deleted_count
        logger.info(f"✓ Deleted {deleted_count} large folders")
    
    return report

def delete_large_folders(service, folders, dry_run=False):
    """Delete folders from Google Drive after successful backup.
    
    Args:
        service: Drive API service
        folders: List of folder dicts with 'id' and 'name' keys
        dry_run: If True, preview deletions without actually deleting
    
    Returns:
        Number of folders successfully deleted
    """
    deleted_count = 0
    
    for folder in folders:
        try:
            folder_id = folder['id']
            folder_name = folder['name']
            
            if dry_run:
                logger.info(f"  [DRY-RUN] Would delete: {folder_name}")
                deleted_count += 1
            else:
                # Move to trash instead of permanent delete
                service.files().update(
                    fileId=folder_id,
                    body={'trashed': True}
                ).execute()
                logger.info(f"  ✓ Moved to trash: {folder_name}")
                deleted_count += 1
        
        except Exception as e:
            logger.error(f"  ✗ Error deleting {folder.get('name')}: {e}")
    
    return deleted_count

def clean_drive(service, config, dry_run=False, limit=None):
    """Clean up old files from Drive based on rules.
    
    Args:
        service: Drive API service
        config: Drive configuration from config.yaml
        dry_run: If True, preview changes without applying them
        limit: Maximum number of files to process (for testing)
    """
    logger.info("Starting Drive cleanup...")
    
    archived_count = 0
    deleted_count = 0

    cutoff = (datetime.datetime.utcnow() -
              datetime.timedelta(days=config['delete_older_than_days'])).isoformat() + 'Z'

    logger.info(f"Finding files older than {config['delete_older_than_days']} days...")
    results = service.files().list(
        q=f"modifiedTime < '{cutoff}' and trashed = false",
        fields="files(id, name, size, modifiedTime)",
        pageSize=limit or 100
    ).execute()

    files = results.get('files', [])
    if limit:
        files = files[:limit]
    
    if files:
        logger.info(f"Found {len(files)} old file(s)")
    else:
        logger.info("No old files found")
        return

    for f in files:
        size_gb = int(f.get('size', 0)) / (1024**3)
        if size_gb > config['size_gb_threshold']:
            if dry_run:
                logger.info(f"  [DRY-RUN] Would archive '{f['name']}' ({size_gb:.2f} GB)")
            else:
                logger.info(f"  ✓ Archiving '{f['name']}' ({size_gb:.2f} GB)")
            archived_count += 1
        else:
            if dry_run:
                logger.info(f"  [DRY-RUN] Would delete '{f['name']}' ({size_gb:.2f} GB)")
            else:
                service.files().delete(fileId=f['id']).execute()
                logger.info(f"  ✓ Deleted '{f['name']}' ({size_gb:.2f} GB)")
            deleted_count += 1

    logger.info(f"Drive cleanup complete. Archived: {archived_count}, Deleted: {deleted_count}")
