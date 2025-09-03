import os
import logging
from typing import Dict, List, Any, Optional
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from multi_account_manager import Account, AccountManager

logger = logging.getLogger(__name__)

class MultiAccountGoogleServices:
    """Enhanced Google Services that can handle multiple accounts"""
    
    # OAuth 2.0 scopes required for the application
    SCOPES = [
        'https://www.googleapis.com/auth/calendar.readonly',
        'https://www.googleapis.com/auth/gmail.readonly',
        'https://www.googleapis.com/auth/gmail.send',
        'https://www.googleapis.com/auth/contacts.readonly',
        'https://www.googleapis.com/auth/drive.readonly'
    ]
    
    def __init__(self, account_manager: AccountManager):
        self.account_manager = account_manager
        self.active_services: Dict[str, Dict[str, Any]] = {}
        self.redirect_uri = 'http://localhost:8080/auth/callback'
    
    def authenticate_account(self, account_id: str, authorization_code: str = None) -> bool:
        """Authenticate a specific account"""
        account = self.account_manager.get_account(account_id)
        if not account:
            logger.error(f"Account not found: {account_id}")
            return False
        
        try:
            credentials = None
            
            # Try to load existing credentials
            if os.path.exists(account.token_file):
                credentials = Credentials.from_authorized_user_file(
                    account.token_file, self.SCOPES
                )
            
            # Refresh credentials if needed
            if credentials and credentials.expired and credentials.refresh_token:
                credentials.refresh(Request())
                self._save_credentials(account, credentials)
            
            # If no valid credentials, need authorization
            if not credentials or not credentials.valid:
                if authorization_code:
                    credentials = self._exchange_code_for_credentials(
                        account, authorization_code
                    )
                else:
                    logger.warning(f"Account {account_id} needs authorization")
                    return False
            
            # Initialize services for this account
            if credentials and credentials.valid:
                self._initialize_services(account_id, credentials)
                self.account_manager.update_last_used(account_id)
                logger.info(f"Authenticated account: {account.display_name}")
                return True
            
        except Exception as e:
            logger.error(f"Failed to authenticate account {account_id}: {e}")
        
        return False
    
    def _exchange_code_for_credentials(self, account: Account, authorization_code: str):
        """Exchange authorization code for credentials"""
        # Use shared credentials.json file for all accounts
        shared_credentials_file = 'credentials.json'
        flow = Flow.from_client_secrets_file(
            shared_credentials_file,
            scopes=self.SCOPES,
            redirect_uri=self.redirect_uri
        )
        
        flow.fetch_token(code=authorization_code)
        credentials = flow.credentials
        
        self._save_credentials(account, credentials)
        return credentials
    
    def _save_credentials(self, account: Account, credentials):
        """Save credentials to token file"""
        try:
            with open(account.token_file, 'w') as token:
                token.write(credentials.to_json())
        except Exception as e:
            logger.error(f"Failed to save credentials for {account.account_id}: {e}")
    
    def _initialize_services(self, account_id: str, credentials):
        """Initialize Google API service clients for an account"""
        try:
            services = {
                'calendar': build('calendar', 'v3', credentials=credentials),
                'gmail': build('gmail', 'v1', credentials=credentials),
                'drive': build('drive', 'v3', credentials=credentials),
                'people': build('people', 'v1', credentials=credentials)
            }
            self.active_services[account_id] = services
            logger.info(f"Initialized services for account: {account_id}")
        except Exception as e:
            logger.error(f"Failed to initialize services for {account_id}: {e}")
    
    def get_authorization_url(self, account_id: str) -> str:
        """Generate OAuth authorization URL for a specific account"""
        account = self.account_manager.get_account(account_id)
        if not account:
            raise ValueError(f"Account not found: {account_id}")
        
        # Use shared credentials.json file for all accounts
        shared_credentials_file = 'credentials.json'
        if not os.path.exists(shared_credentials_file):
            raise FileNotFoundError(
                f"Credentials file not found: {shared_credentials_file}"
            )
        
        flow = Flow.from_client_secrets_file(
            shared_credentials_file,
            scopes=self.SCOPES,
            redirect_uri=self.redirect_uri
        )
        
        auth_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            state=account_id  # Include account_id in state
        )
        
        return auth_url
    
    def is_account_authenticated(self, account_id: str) -> bool:
        """Check if an account is properly authenticated"""
        return account_id in self.active_services
    
    def switch_to_account(self, account_id: str) -> bool:
        """Switch active context to a specific account"""
        if not self.is_account_authenticated(account_id):
            return self.authenticate_account(account_id)
        
        self.account_manager.update_last_used(account_id)
        return True
    
    def get_calendar_events(self, account_id: str, time_min: str, time_max: str, 
                          max_results: int = 10) -> List[Dict[str, Any]]:
        """Get calendar events for a specific account"""
        if not self.switch_to_account(account_id):
            return []
        
        try:
            calendar_service = self.active_services[account_id]['calendar']
            events_result = calendar_service.events().list(
                calendarId='primary',
                timeMin=time_min,
                timeMax=time_max,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            logger.info(f"Retrieved {len(events)} events for account {account_id}")
            return events
            
        except Exception as e:
            logger.error(f"Failed to get calendar events for {account_id}: {e}")
            return []
    
    def search_emails(self, account_id: str, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Search emails for a specific account"""
        if not self.switch_to_account(account_id):
            return []
        
        try:
            gmail_service = self.active_services[account_id]['gmail']
            
            # Search for messages
            results = gmail_service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            
            # Get detailed message content
            detailed_messages = []
            for message in messages:
                try:
                    msg_data = gmail_service.users().messages().get(
                        userId='me',
                        id=message['id'],
                        format='full'
                    ).execute()
                    detailed_messages.append(msg_data)
                except Exception as e:
                    logger.warning(f"Failed to get message {message['id']}: {e}")
            
            logger.info(f"Retrieved {len(detailed_messages)} emails for account {account_id}")
            return detailed_messages
            
        except Exception as e:
            logger.error(f"Failed to search emails for {account_id}: {e}")
            return []
    
    def send_email(self, account_id: str, to: str, subject: str, body: str) -> bool:
        """Send email from a specific account"""
        if not self.switch_to_account(account_id):
            return False
        
        try:
            gmail_service = self.active_services[account_id]['gmail']
            
            from email.mime.text import MIMEText
            import base64
            
            message = MIMEText(body, 'plain', 'utf-8')
            message['to'] = to
            message['subject'] = subject
            
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            send_result = gmail_service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            logger.info(f"Email sent from account {account_id}: {send_result.get('id')}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email from {account_id}: {e}")
            return False
    
    def get_contacts(self, account_id: str, max_results: int = 100) -> List[Dict[str, Any]]:
        """Get contacts for a specific account"""
        if not self.switch_to_account(account_id):
            return []
        
        try:
            people_service = self.active_services[account_id]['people']
            
            results = people_service.people().connections().list(
                resourceName='people/me',
                pageSize=max_results,
                personFields='names,emailAddresses,organizations,phoneNumbers'
            ).execute()
            
            connections = results.get('connections', [])
            logger.info(f"Retrieved {len(connections)} contacts for account {account_id}")
            return connections
            
        except Exception as e:
            logger.error(f"Failed to get contacts for {account_id}: {e}")
            return []
    
    def get_drive_files(self, account_id: str, query: str = "", max_results: int = 10) -> List[Dict[str, Any]]:
        """Get Drive files for a specific account"""
        if not self.switch_to_account(account_id):
            return []
        
        try:
            drive_service = self.active_services[account_id]['drive']
            
            results = drive_service.files().list(
                q=query,
                pageSize=max_results,
                fields="nextPageToken, files(id, name, mimeType, modifiedTime, webViewLink)"
            ).execute()
            
            files = results.get('files', [])
            logger.info(f"Retrieved {len(files)} files for account {account_id}")
            return files
            
        except Exception as e:
            logger.error(f"Failed to get Drive files for {account_id}: {e}")
            return []
    
    def get_account_info(self, account_id: str) -> Dict[str, Any]:
        """Get basic account information"""
        if not self.switch_to_account(account_id):
            return {}
        
        try:
            gmail_service = self.active_services[account_id]['gmail']
            profile = gmail_service.users().getProfile(userId='me').execute()
            
            account = self.account_manager.get_account(account_id)
            
            return {
                'account_id': account_id,
                'email': profile.get('emailAddress'),
                'display_name': account.display_name if account else 'Unknown',
                'messages_total': profile.get('messagesTotal', 0),
                'threads_total': profile.get('threadsTotal', 0),
                'last_used': account.last_used if account else None
            }
            
        except Exception as e:
            logger.error(f"Failed to get account info for {account_id}: {e}")
            return {}
    
    def list_authenticated_accounts(self) -> List[Dict[str, Any]]:
        """List all authenticated accounts with their info"""
        accounts_info = []
        
        for account_id in self.active_services.keys():
            info = self.get_account_info(account_id)
            if info:
                accounts_info.append(info)
        
        return accounts_info
