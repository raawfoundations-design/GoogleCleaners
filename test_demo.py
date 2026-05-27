"""Demo script with mocked services to show the cleanup in action"""
import logging
import sys
from unittest.mock import MagicMock, Mock
from app.gmail_cleaner import clean_gmail
from app.drive_cleaner import clean_drive

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_mock_gmail_service():
    """Create a mock Gmail service with sample data"""
    service = MagicMock()
    
    # Mock old emails
    old_emails = [
        {'id': 'email_1', 'snippet': 'Old email from 2024'},
        {'id': 'email_2', 'snippet': 'Another old email'},
    ]
    
    # Mock spam emails
    spam_emails = [
        {'id': 'spam_1', 'snippet': 'Buy now - 50% off!'},
        {'id': 'spam_2', 'snippet': 'Sale on winter coats'},
        {'id': 'spam_3', 'snippet': 'Flash sale - limited time'},
    ]
    
    # Setup mock for list() calls
    list_mock = service.users().messages().list()
    list_mock.execute.side_effect = [
        {'messages': old_emails},  # First call (old emails)
        {'messages': spam_emails[:1]},  # Second call (Buy now)
        {'messages': spam_emails[1:]},  # Third call (Sale)
    ]
    
    return service

def create_mock_drive_service():
    """Create a mock Drive service with sample data"""
    service = MagicMock()
    
    # Mock old files
    old_files = [
        {'id': 'file_1', 'name': 'Project_Archive_2023.zip', 'size': '2147483648', 'modifiedTime': '2023-01-15'},
        {'id': 'file_2', 'name': 'old_backup.tar.gz', 'size': '536870912', 'modifiedTime': '2023-06-20'},
        {'id': 'file_3', 'name': 'small_file.txt', 'size': '1024', 'modifiedTime': '2023-12-01'},
    ]
    
    # Setup mock for list()
    list_mock = service.files().list()
    list_mock.execute.return_value = {'files': old_files}
    
    return service

def main_demo():
    logger.info("🔍 DRY-RUN MODE: No changes will be applied")
    logger.info("🧪 TEST MODE: Limited to 5 items")
    logger.info("")
    
    # Create mock services
    gmail_service = create_mock_gmail_service()
    drive_service = create_mock_drive_service()
    
    # Test configuration
    config = {
        'gmail': {
            'archive_older_than_days': 90,
            'delete_subject_contains': ['Buy now', 'Sale']
        },
        'drive': {
            'delete_older_than_days': 365,
            'archive_folder_name': 'Old Archive',
            'size_gb_threshold': 1
        }
    }
    
    # Run cleanup with dry-run enabled
    logger.info("=" * 60)
    clean_gmail(gmail_service, config['gmail'], dry_run=True, limit=5)
    logger.info("=" * 60)
    logger.info("")
    logger.info("=" * 60)
    clean_drive(drive_service, config['drive'], dry_run=True, limit=5)
    logger.info("=" * 60)
    logger.info("")
    
    logger.info("✅ Demo cleanup complete")

if __name__ == "__main__":
    main_demo()
