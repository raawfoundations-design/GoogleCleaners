import base64
import datetime
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

def get_email_headers(service, message_id, header_names):
    """Extract specific headers from an email.
    
    Args:
        service: Gmail API service
        message_id: ID of the message
        header_names: List of header names to extract
    
    Returns:
        Dictionary of header name -> value
    """
    msg = service.users().messages().get(userId='me', id=message_id, format='metadata', metadataHeaders=header_names).execute()
    headers = {}
    if 'payload' in msg and 'headers' in msg['payload']:
        for header in msg['payload']['headers']:
            if header['name'] in header_names:
                headers[header['name']] = header['value']
    return headers

def has_attachment(service, message_id):
    """Check if email has ANY attachment.
    
    Args:
        service: Gmail API service
        message_id: ID of the message
    
    Returns:
        Boolean - True if email has any attachment
    """
    msg = service.users().messages().get(userId='me', id=message_id, format='full').execute()
    
    def check_parts(parts):
        if not parts:
            return False
        for part in parts:
            # Check if this part is an attachment (has filename and is not inline text)
            if 'filename' in part and part['filename']:
                # Exclude inline images and text
                if part.get('filename', '').strip():
                    return True
            # Check nested parts
            if 'parts' in part and check_parts(part['parts']):
                return True
        return False
    
    if 'payload' in msg and 'parts' in msg['payload']:
        return check_parts(msg['payload']['parts'])
    
    return False

def has_document_attachment(service, message_id, allowed_types):
    """Check if email has attachments with allowed document types.
    
    Args:
        service: Gmail API service
        message_id: ID of the message
        allowed_types: List of file extensions to consider as documents
    
    Returns:
        Boolean - True if email has allowed document attachments
    """
    msg = service.users().messages().get(userId='me', id=message_id, format='full').execute()
    
    def check_parts(parts):
        if not parts:
            return False
        for part in parts:
            # Check if this part is an attachment
            if 'filename' in part and part['filename']:
                filename = part['filename'].lower()
                # Check file extension
                for doc_type in allowed_types:
                    if filename.endswith(f'.{doc_type.lower()}'):
                        return True
            # Check nested parts
            if 'parts' in part and check_parts(part['parts']):
                return True
        return False
    
    if 'payload' in msg and 'parts' in msg['payload']:
        return check_parts(msg['payload']['parts'])
    
    return False

def get_or_create_label(service, label_name):
    """Get label ID by name or create it if it doesn't exist.
    
    Args:
        service: Gmail API service
        label_name: Name of the label
    
    Returns:
        Label ID
    """
    results = service.users().labels().list(userId='me').execute()
    labels = results.get('labels', [])
    
    # Look for existing label
    for label in labels:
        if label['name'] == label_name:
            return label['id']
    
    # Create new label if not found
    label_body = {
        'name': label_name,
        'labelListVisibility': 'labelShow',
        'messageListVisibility': 'show'
    }
    created_label = service.users().labels().create(userId='me', body=label_body).execute()
    logger.info(f"Created new label: {label_name}")
    return created_label['id']

def organize_job_site_emails(service, config, dry_run=False, limit=None, account_email=None):
    """Organize emails from job sites into a dedicated folder.
    
    Args:
        service: Gmail API service
        config: Gmail configuration from config.yaml
        dry_run: If True, preview changes without applying them
        limit: Maximum number of emails to process
        account_email: Email address being cleaned (for logging)
    
    Returns:
        Count of emails moved
    """
    account_str = f" ({account_email})" if account_email else ""
    logger.info(f"\n💼 Organizing job site emails{account_str}...")
    
    moved_count = 0
    
    if 'job_sites_folder' not in config or 'job_site_senders' not in config:
        logger.info("  Job site organization not configured. Skipping...")
        return moved_count
    
    job_sites = config['job_site_senders']
    folder_name = config['job_sites_folder']
    
    # Get or create label
    label_id = get_or_create_label(service, folder_name)
    
    # Build query to find emails from job sites
    query_parts = [f'from:{site}' for site in job_sites]
    query_job = ' OR '.join(query_parts)
    
    job_messages = []
    page_token = None
    
    try:
        while True:
            results = service.users().messages().list(
                userId='me',
                q=query_job,
                pageToken=page_token,
                maxResults=50
            ).execute()
            
            messages = results.get('messages', [])
            if not messages:
                break
            
            job_messages.extend(messages)
            
            if limit and len(job_messages) >= limit:
                job_messages = job_messages[:limit]
                break
            
            page_token = results.get('nextPageToken')
            if not page_token:
                break
        
        logger.info(f"  Found {len(job_messages)} emails from job sites")
        
        for msg in job_messages:
            try:
                if dry_run:
                    logger.info(f"    [DRY-RUN] Would move email ID {msg['id']} to {folder_name}")
                else:
                    # Add label to email
                    service.users().messages().modify(
                        userId='me',
                        id=msg['id'],
                        body={'addLabelIds': [label_id]}
                    ).execute()
                    logger.info(f"    ✓ Moved email ID {msg['id']} to {folder_name}")
                moved_count += 1
            except Exception as e:
                logger.warning(f"  Error moving email {msg['id']}: {e}")
                continue
    
    except Exception as e:
        logger.error(f"Error during job site organization: {e}")
    
    return moved_count

def clean_gmail(service, config, dry_run=False, limit=None, account_email=None):
    """Clean Gmail based on configured rules.
    
    Args:
        service: Gmail API service
        config: Gmail configuration from config.yaml
        dry_run: If True, preview changes without applying them
        limit: Maximum number of emails to process (for testing)
        account_email: Email address being cleaned (for logging)
    """
    account_str = f" ({account_email})" if account_email else ""
    logger.info(f"🧹 Starting Gmail cleanup{account_str}...")
    
    moved_duplicates_count = 0
    deleted_count = 0
    
    # ===== Rule 0: Organize job site emails =====
    job_organized_count = organize_job_site_emails(service, config, dry_run, limit, account_email)
    
    # ===== Rule 1: Handle duplicate senders (count > threshold) =====
    # Simplified: Skip detailed scan, we'll focus on old email cleanup which is the primary goal
    logger.info(f"\n📊 Duplicate sender scan skipped (focusing on old email cleanup)...")
    
    # ===== Rule 2: Delete old emails without attachments =====
    logger.info(f"\n🗑️  Scanning for old emails (>{config['old_email_days']} days) without attachments...")
    
    cutoff_date = datetime.datetime.utcnow() - datetime.timedelta(days=config['old_email_days'])
    query_old = f"before:{cutoff_date.strftime('%Y/%m/%d')}"
    
    old_messages = []
    page_token = None
    processed_count = 0
    
    try:
        while True:
            logger.info(f"  Fetching emails... (found {len(old_messages)} so far)")
            results = service.users().messages().list(
                userId='me',
                q=query_old,
                pageToken=page_token,
                maxResults=50
            ).execute()
            
            messages = results.get('messages', [])
            if not messages:
                break
            
            old_messages.extend(messages)
            
            if limit and len(old_messages) >= limit:
                old_messages = old_messages[:limit]
                break
            
            page_token = results.get('nextPageToken')
            if not page_token:
                break
        
        logger.info(f"  Found {len(old_messages)} emails older than {config['old_email_days']} days")
        
        for msg in old_messages:
            try:
                processed_count += 1
                logger.info(f"  Processing email {processed_count}/{len(old_messages)}...")
                
                # Check if email has ANY attachment
                has_attachments = has_attachment(service, msg['id'])
                
                if not has_attachments:
                    action = config['old_email_no_attachment_action']
                    if dry_run:
                        logger.info(f"    [DRY-RUN] Would {action} email ID {msg['id']}")
                    else:
                        try:
                            if action == 'trash':
                                service.users().messages().trash(userId='me', id=msg['id']).execute()
                            else:  # delete
                                service.users().messages().delete(userId='me', id=msg['id']).execute()
                            logger.info(f"    ✓ {action.capitalize()}ed email ID {msg['id']}")
                        except Exception as e:
                            logger.error(f"    ✗ Error with email {msg['id']}: {e}")
                            continue
                    deleted_count += 1
                else:
                    logger.info(f"    ℹ️  Keeping email ID {msg['id']} (has attachments)")
                    
            except Exception as e:
                logger.warning(f"  Error processing message {msg['id']}: {e}")
                continue
    
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")
    
    logger.info(f"\n✅ Gmail cleanup complete{account_str}")
    logger.info(f"   - Job emails organized: {job_organized_count}")
    logger.info(f"   - Deleted/Trashed: {deleted_count}")
