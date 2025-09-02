import os
import logging
import pickle
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import re

logger = logging.getLogger(__name__)

class GoogleServices:
    """
    Handles all interactions with Google APIs (Calendar and Gmail).
    Manages OAuth authentication and provides methods for data retrieval and email sending.
    """
    
    # OAuth 2.0 scopes required for the application
    SCOPES = [
        'https://www.googleapis.com/auth/calendar.readonly',
        'https://www.googleapis.com/auth/gmail.readonly',
        'https://www.googleapis.com/auth/gmail.send'
    ]
    
    def __init__(self):
        """Initialize Google Services with authentication setup."""
        self.credentials = None
        self.calendar_service = None
        self.gmail_service = None
        self.credentials_file = 'credentials.json'
        self.token_file = 'token.json'
        self.redirect_uri = 'http://localhost:8080/callback'
        
        # Load existing credentials if available
        self._load_credentials()
    
    def _load_credentials(self):
        """Load saved credentials from token file."""
        try:
            if os.path.exists(self.token_file):
                self.credentials = Credentials.from_authorized_user_file(
                    self.token_file, self.SCOPES
                )
                
                # Refresh credentials if needed
                if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                    self.credentials.refresh(Request())
                    self._save_credentials()
                    
                # Initialize services if credentials are valid
                if self.credentials and self.credentials.valid:
                    self._initialize_services()
                    logger.info("Google credentials loaded successfully")
                
        except Exception as e:
            logger.error(f"Failed to load credentials: {e}")
            self.credentials = None
    
    def _save_credentials(self):
        """Save credentials to token file."""
        try:
            if self.credentials:
                with open(self.token_file, 'w') as token:
                    token.write(self.credentials.to_json())
        except Exception as e:
            logger.error(f"Failed to save credentials: {e}")
    
    def _initialize_services(self):
        """Initialize Google API service clients."""
        try:
            if self.credentials and self.credentials.valid:
                self.calendar_service = build('calendar', 'v3', credentials=self.credentials)
                self.gmail_service = build('gmail', 'v1', credentials=self.credentials)
                logger.info("Google services initialized")
        except Exception as e:
            logger.error(f"Failed to initialize services: {e}")
    
    def is_authenticated(self) -> bool:
        """
        Check if the user is properly authenticated.
        
        Returns:
            True if authenticated and services are ready, False otherwise
        """
        return (self.credentials is not None and 
                self.credentials.valid and 
                self.calendar_service is not None and 
                self.gmail_service is not None)
    
    def get_authorization_url(self) -> str:
        """
        Generate OAuth authorization URL for user authentication.
        
        Returns:
            Authorization URL string
        """
        try:
            if not os.path.exists(self.credentials_file):
                raise FileNotFoundError(
                    f"Credentials file '{self.credentials_file}' not found. "
                    "Please download it from Google Cloud Console."
                )
            
            flow = Flow.from_client_secrets_file(
                self.credentials_file,
                scopes=self.SCOPES,
                redirect_uri=self.redirect_uri
            )
            
            auth_url, _ = flow.authorization_url(
                access_type='offline',
                include_granted_scopes='true'
            )
            
            return auth_url
            
        except Exception as e:
            logger.error(f"Failed to generate authorization URL: {e}")
            raise
    
    def handle_callback(self, authorization_code: str):
        """
        Handle OAuth callback and exchange code for credentials.
        
        Args:
            authorization_code: Authorization code from OAuth callback
        """
        try:
            flow = Flow.from_client_secrets_file(
                self.credentials_file,
                scopes=self.SCOPES,
                redirect_uri=self.redirect_uri
            )
            
            flow.fetch_token(code=authorization_code)
            self.credentials = flow.credentials
            
            self._save_credentials()
            self._initialize_services()
            
            # Note: Scheduler will be started by main.py after authentication
            
            logger.info("OAuth flow completed successfully")
            
        except Exception as e:
            logger.error(f"Failed to handle OAuth callback: {e}")
            raise
    
    def get_upcoming_events(self, time_min: str, time_max: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """
        Fetch upcoming calendar events within specified time range.
        
        Args:
            time_min: Start time in ISO format
            time_max: End time in ISO format
            max_results: Maximum number of events to return
            
        Returns:
            List of calendar events
        """
        try:
            if not self.calendar_service:
                raise RuntimeError("Calendar service not initialized")
            
            events_result = self.calendar_service.events().list(
                calendarId='primary',
                timeMin=time_min,
                timeMax=time_max,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            logger.info(f"Retrieved {len(events)} calendar events")
            
            return events
            
        except Exception as e:
            logger.error(f"Failed to get calendar events: {e}")
            return []
    
    def search_emails_with_attendees(self, attendee_emails: List[str], max_results: int = 3, days_back: int = 14) -> List[Dict[str, Any]]:
        """
        Search for recent email threads with specified attendees.
        
        Args:
            attendee_emails: List of email addresses to search for
            max_results: Maximum number of threads to return
            days_back: How many days back to search
            
        Returns:
            List of email thread data with content
        """
        try:
            if not self.gmail_service:
                raise RuntimeError("Gmail service not initialized")
            
            # Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days_back)
            
            # Build search query
            query_parts = []
            for email in attendee_emails:
                query_parts.append(f'from:{email} OR to:{email}')
            
            query = f"({' OR '.join(query_parts)}) after:{start_date.strftime('%Y/%m/%d')}"
            
            logger.info(f"Searching emails with query: {query}")
            
            # Search for messages
            results = self.gmail_service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results * 2  # Get more to account for filtering
            ).execute()
            
            messages = results.get('messages', [])
            
            # Get thread details for each message
            email_threads = []
            processed_threads = set()
            
            for message in messages:
                if len(email_threads) >= max_results:
                    break
                
                try:
                    msg_data = self.gmail_service.users().messages().get(
                        userId='me',
                        id=message['id'],
                        format='full'
                    ).execute()
                    
                    thread_id = msg_data.get('threadId')
                    if thread_id in processed_threads:
                        continue
                    
                    processed_threads.add(thread_id)
                    
                    # Extract email content and metadata
                    email_data = self._extract_email_data(msg_data, attendee_emails)
                    if email_data:
                        email_threads.append(email_data)
                    
                except Exception as e:
                    logger.warning(f"Failed to process email {message['id']}: {e}")
                    continue
            
            logger.info(f"Retrieved {len(email_threads)} email threads")
            return email_threads
            
        except Exception as e:
            logger.error(f"Failed to search emails: {e}")
            return []
    
    def _extract_email_data(self, message_data: Dict[str, Any], attendee_emails: List[str]) -> Optional[Dict[str, Any]]:
        """
        Extract relevant data from email message.
        
        Args:
            message_data: Gmail message data
            attendee_emails: List of attendee emails to match against
            
        Returns:
            Extracted email data or None if not relevant
        """
        try:
            headers = message_data.get('payload', {}).get('headers', [])
            
            # Extract headers
            subject = ''
            sender = ''
            recipients = ''
            date = ''
            
            for header in headers:
                name = header.get('name', '').lower()
                value = header.get('value', '')
                
                if name == 'subject':
                    subject = value
                elif name == 'from':
                    sender = value
                elif name == 'to':
                    recipients = value
                elif name == 'date':
                    date = value
            
            # Check if email involves any of the attendees
            all_participants = f"{sender} {recipients}".lower()
            if not any(email.lower() in all_participants for email in attendee_emails):
                return None
            
            # Extract email body
            body = self._extract_email_body(message_data.get('payload', {}))
            
            if not body or len(body.strip()) < 10:  # Skip very short emails
                return None
            
            return {
                'subject': subject,
                'sender': sender,
                'recipients': recipients,
                'date': date,
                'body': body[:2000],  # Limit body length
                'thread_id': message_data.get('threadId', ''),
                'message_id': message_data.get('id', '')
            }
            
        except Exception as e:
            logger.warning(f"Failed to extract email data: {e}")
            return None
    
    def _extract_email_body(self, payload: Dict[str, Any]) -> str:
        """
        Extract text content from email payload.
        
        Args:
            payload: Email payload from Gmail API
            
        Returns:
            Extracted text content
        """
        try:
            # Handle different payload structures
            if 'parts' in payload:
                # Multipart message
                text_content = []
                for part in payload['parts']:
                    if part.get('mimeType') == 'text/plain':
                        data = part.get('body', {}).get('data', '')
                        if data:
                            decoded = base64.urlsafe_b64decode(data).decode('utf-8')
                            text_content.append(decoded)
                return '\n'.join(text_content)
            
            elif payload.get('mimeType') == 'text/plain':
                # Single part text message
                data = payload.get('body', {}).get('data', '')
                if data:
                    return base64.urlsafe_b64decode(data).decode('utf-8')
            
            return ''
            
        except Exception as e:
            logger.warning(f"Failed to extract email body: {e}")
            return ''
    
    def send_notification_email(self, subject: str, body: str) -> bool:
        """
        Send notification email to the user.
        
        Args:
            subject: Email subject line
            body: Email body content
            
        Returns:
            True if sent successfully, False otherwise
        """
        try:
            if not self.gmail_service:
                raise RuntimeError("Gmail service not initialized")
            
            # Get user email address
            user_email = os.getenv('USER_EMAIL')
            if not user_email:
                # Try to get from profile
                profile = self.gmail_service.users().getProfile(userId='me').execute()
                user_email = profile.get('emailAddress')
            
            if not user_email:
                logger.error("User email address not found")
                return False
            
            # Create email message
            message = MIMEMultipart()
            message['to'] = user_email
            message['subject'] = subject
            
            # Add body as plain text (the body already contains markdown)
            text_part = MIMEText(body, 'plain', 'utf-8')
            message.attach(text_part)
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Send email
            send_result = self.gmail_service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            logger.info(f"Notification email sent successfully: {send_result.get('id')}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send notification email: {e}")
            return False
