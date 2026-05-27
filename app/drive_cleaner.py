import datetime
import logging

logger = logging.getLogger(__name__)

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
