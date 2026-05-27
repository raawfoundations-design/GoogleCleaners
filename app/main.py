import yaml
import argparse
import logging
import os
import json
from datetime import datetime
from .auth import get_creds
from .gmail_cleaner import clean_gmail
from .drive_cleaner import clean_drive, backup_large_folders_to_s3
from googleapiclient.discovery import build

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def save_s3_backup_report(report):
    """Save S3 backup report to a JSON file.
    
    Args:
        report: Report dictionary with backup details
    """
    try:
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        report_file = f's3_backup_report_{timestamp}.json'
        
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"\n📄 S3 Backup Report saved to: {report_file}")
        
        # Print summary
        logger.info("\n" + "="*60)
        logger.info("S3 BACKUP SUMMARY")
        logger.info("="*60)
        for backup in report['s3_backups']:
            logger.info(f"\nAccount: {backup['account']}")
            logger.info(f"  Folders Processed: {backup['folders_processed']}")
            logger.info(f"  Successful: {backup['folders_successful']}")
            logger.info(f"  Failed: {backup['folders_failed']}")
            logger.info(f"  Total Uploaded: {backup['total_uploaded_mb']:.2f} MB")
            
            if backup['uploads']:
                for upload in backup['uploads']:
                    status = "✓" if upload['success'] else "✗"
                    logger.info(f"    {status} {upload['folder_name']}: {upload['files_uploaded']} files")
    
    except Exception as e:
        logger.error(f"Error saving report: {e}")

def main():
    parser = argparse.ArgumentParser(description='Google Cleaners - Clean up Gmail and Drive')
    parser.add_argument('--dry-run', action='store_true', help='Preview changes without applying them')
    parser.add_argument('--test-mode', action='store_true', help='Limit to 5 emails/files for testing (enables dry-run)')
    parser.add_argument('--gmail-only', action='store_true', help='Only clean Gmail')
    parser.add_argument('--drive-only', action='store_true', help='Only clean Drive')
    parser.add_argument('--s3-backup', action='store_true', help='Backup large Drive folders to S3')
    parser.add_argument('--account', type=str, help='Specific account email to clean (optional)')
    args = parser.parse_args()

    # Test mode implies dry-run
    dry_run = args.dry_run or args.test_mode
    limit = 5 if args.test_mode else None

    if dry_run:
        logger.info("🔍 DRY-RUN MODE: No changes will be applied")
    if args.test_mode:
        logger.info("🧪 TEST MODE: Limited to 5 items")

    # Use config.yaml from the app directory
    config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
    with open(config_path) as f:
        config = yaml.safe_load(f)

    # Determine which accounts to clean
    accounts_to_clean = []
    if args.account:
        accounts_to_clean = [args.account]
    elif config['gmail'].get('accounts'):
        accounts_to_clean = config['gmail']['accounts']
    else:
        # If no accounts specified, use default (current authenticated account)
        accounts_to_clean = [None]

    # Collect reports for final summary
    all_reports = {
        'timestamp': datetime.utcnow().isoformat(),
        'accounts_processed': len(accounts_to_clean),
        's3_backups': [],
        'mode': 'dry_run' if dry_run else 'live'
    }

    for account_email in accounts_to_clean:
        logger.info(f"\n{'='*60}")
        logger.info(f"Processing account: {account_email or 'Default/Current Account'}")
        logger.info(f"{'='*60}")
        
        try:
            creds = get_creds(account_email=account_email)
            
            if not args.drive_only:
                gmail_service = build('gmail', 'v1', credentials=creds)
                clean_gmail(gmail_service, config['gmail'], dry_run=dry_run, limit=limit, account_email=account_email)
            
            if not args.gmail_only:
                drive_service = build('drive', 'v3', credentials=creds)
                
                if args.s3_backup or config['drive'].get('s3_backup_enabled'):
                    # Run S3 backup
                    backup_report = backup_large_folders_to_s3(
                        drive_service, config['drive'],
                        dry_run=dry_run, limit=limit, account_email=account_email
                    )
                    if backup_report:
                        all_reports['s3_backups'].append(backup_report)
                else:
                    # Run regular drive cleanup
                    clean_drive(drive_service, config['drive'], dry_run=dry_run, limit=limit)
        
        except Exception as e:
            logger.error(f"Error processing account {account_email}: {e}")
            continue

    logger.info(f"\n{'='*60}")
    logger.info("✅ All operations complete!")
    logger.info(f"{'='*60}")
    
    # Save report if S3 backups occurred
    if all_reports['s3_backups']:
        save_s3_backup_report(all_reports)

if __name__ == "__main__":
    main()
