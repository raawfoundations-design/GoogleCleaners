import pickle
import os.path
import logging
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

logger = logging.getLogger(__name__)

SCOPES = [
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/drive.modify'
]

def get_creds(account_email=None, credentials_file='credentials.json'):
    """Get or refresh credentials for a Google account.
    
    Args:
        account_email: Email address of the account (used for token file naming)
        credentials_file: Path to credentials.json file
    
    Returns:
        Credentials object
    """
    # Generate token path based on account email
    if account_email:
        token_path = f'token_{account_email.replace("@", "_")}.pickle'
    else:
        token_path = 'token.pickle'
    
    creds = None
    if os.path.exists(token_path):
        logger.info(f"Found existing token: {token_path}")
        with open(token_path, 'rb') as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            logger.info(f"Refreshing credentials for {account_email or 'default account'}...")
            try:
                creds.refresh(Request())
            except Exception as e:
                logger.warning(f"Refresh failed: {e}. Requesting new credentials...")
                creds = None
        
        if not creds:
            logger.info(f"Requesting new credentials for {account_email or 'default account'}...")
            if not os.path.exists(credentials_file):
                raise FileNotFoundError(f"credentials.json not found at {credentials_file}")
            
            flow = InstalledAppFlow.from_client_secrets_file(credentials_file, SCOPES)
            
            # Try to run local server first (for GUI environments)
            try:
                logger.info("Opening browser for authentication...")
                creds = flow.run_local_server(port=0, open_browser=True)
            except Exception as e:
                logger.warning(f"Browser authentication failed: {e}")
                logger.info("Falling back to console authentication...")
                try:
                    # Fallback to console mode
                    creds = flow.run_console()
                except Exception as e2:
                    logger.error(f"Console authentication also failed: {e2}")
                    raise

        with open(token_path, 'wb') as token:
            pickle.dump(creds, token)
        logger.info(f"Credentials saved to {token_path}")

    return creds
