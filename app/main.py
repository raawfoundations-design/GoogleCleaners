import yaml
import argparse
import logging
import os
from .auth import get_creds
from .gmail_cleaner import clean_gmail
from .drive_cleaner import clean_drive
from googleapiclient.discovery import build

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description='Google Cleaners - Clean up Gmail and Drive')
    parser.add_argument('--dry-run', action='store_true', help='Preview changes without applying them')
    parser.add_argument('--test-mode', action='store_true', help='Limit to 5 emails/files for testing (enables dry-run)')
    parser.add_argument('--gmail-only', action='store_true', help='Only clean Gmail')
    parser.add_argument('--drive-only', action='store_true', help='Only clean Drive')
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

    # Clean each account
    total_gmail_moved = 0
    total_gmail_deleted = 0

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
                clean_drive(drive_service, config['drive'], dry_run=dry_run, limit=limit)
        
        except Exception as e:
            logger.error(f"Error processing account {account_email}: {e}")
            continue

    logger.info(f"\n{'='*60}")
    logger.info("✅ All cleanup operations complete!")
    logger.info(f"{'='*60}")

if __name__ == "__main__":
    main()
