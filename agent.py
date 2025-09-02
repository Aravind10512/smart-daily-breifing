import os
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
import time

logger = logging.getLogger(__name__)

class MeetingPrepAgent:
    """
    Core agent that orchestrates the autonomous meeting preparation workflow.
    
    This agent implements the Perception-Reasoning-Action loop:
    1. Perception: Gather calendar events and related email data
    2. Reasoning: Use LLM to synthesize data into briefings
    3. Action: Save briefings and send notifications
    """
    
    def __init__(self, google_services):
        """
        Initialize the agent with required services.
        
        Args:
            google_services: Instance of GoogleServices for API interactions
        """
        self.google_services = google_services
        self.briefings_dir = "briefings"
        
        # Ensure briefings directory exists
        os.makedirs(self.briefings_dir, exist_ok=True)
        
    def check_calendar_and_prepare_briefings(self):
        """
        Main agent function that runs on schedule.
        
        This implements the complete autonomous workflow:
        1. Check for upcoming events in the next 24 hours
        2. For each event, gather relevant email data
        3. Generate AI briefing
        4. Save briefing and send notification
        """
        try:
            logger.info("🤖 Agent starting calendar check...")
            
            # Perception: Get upcoming events
            upcoming_events = self._get_upcoming_events()
            
            if not upcoming_events:
                logger.info("No upcoming events found in the next 24 hours")
                return
            
            logger.info(f"Found {len(upcoming_events)} upcoming events")
            
            # Process each event
            processed_count = 0
            for event in upcoming_events:
                try:
                    success = self._process_single_event(event)
                    if success:
                        processed_count += 1
                        time.sleep(2)  # Rate limiting between events
                        
                except Exception as e:
                    logger.error(f"Failed to process event '{event.get('summary', 'Unknown')}': {e}")
                    continue
            
            logger.info(f"✅ Agent completed - processed {processed_count}/{len(upcoming_events)} events")
            
        except Exception as e:
            logger.error(f"Agent execution failed: {e}")
    
    def _get_upcoming_events(self) -> List[Dict[str, Any]]:
        """
        Perception Phase: Get calendar events starting within 24 hours.
        
        Returns:
            List of calendar events with attendees
        """
        try:
            # Calculate time window (next 24 hours)
            now = datetime.utcnow()
            end_time = now + timedelta(hours=24)
            
            # Get events from Google Calendar
            events = self.google_services.get_upcoming_events(
                time_min=now.isoformat() + 'Z',
                time_max=end_time.isoformat() + 'Z'
            )
            
            # Filter events that have attendees (meetings worth preparing for)
            events_with_attendees = []
            for event in events:
                attendees = event.get('attendees', [])
                if attendees and len(attendees) > 1:  # More than just the user
                    events_with_attendees.append(event)
            
            return events_with_attendees
            
        except Exception as e:
            logger.error(f"Failed to get upcoming events: {e}")
            return []
    
    def _process_single_event(self, event: Dict[str, Any]) -> bool:
        """
        Process a single calendar event through the complete workflow.
        
        Args:
            event: Calendar event data from Google Calendar API
            
        Returns:
            True if successfully processed, False otherwise
        """
        try:
            event_title = event.get('summary', 'Untitled Meeting')
            logger.info(f"📅 Processing event: {event_title}")
            
            # Check if we already have a briefing for this event
            if self._briefing_already_exists(event):
                logger.info(f"Briefing already exists for: {event_title}")
                return False
            
            # Perception: Gather email data for attendees
            email_data = self._gather_email_data(event)
            
            # Reasoning: Generate briefing using LLM
            briefing_content = self._generate_briefing(event, email_data)
            
            if not briefing_content:
                logger.warning(f"Failed to generate briefing for: {event_title}")
                return False
            
            # Action: Save briefing and send notification
            briefing_path = self._save_briefing(event, briefing_content)
            self._send_notification(event, briefing_content, briefing_path)
            
            logger.info(f"✅ Successfully processed: {event_title}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to process event: {e}")
            return False
    
    def _briefing_already_exists(self, event: Dict[str, Any]) -> bool:
        """
        Check if a briefing already exists for this event.
        
        Args:
            event: Calendar event data
            
        Returns:
            True if briefing exists, False otherwise
        """
        try:
            filename = self._generate_briefing_filename(event)
            filepath = os.path.join(self.briefings_dir, filename)
            return os.path.exists(filepath)
        except Exception:
            return False
    
    def _gather_email_data(self, event: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Perception Phase: Gather relevant email conversations with attendees.
        
        Args:
            event: Calendar event data
            
        Returns:
            List of email thread data
        """
        try:
            # Extract attendee email addresses
            attendees = event.get('attendees', [])
            attendee_emails = [
                attendee.get('email', '') 
                for attendee in attendees 
                if attendee.get('email')
            ]
            
            if not attendee_emails:
                logger.warning("No attendee emails found for event")
                return []
            
            logger.info(f"Searching emails with {len(attendee_emails)} attendees")
            
            # Search for recent email threads with attendees
            email_threads = self.google_services.search_emails_with_attendees(
                attendee_emails=attendee_emails,
                max_results=3,
                days_back=14
            )
            
            logger.info(f"Found {len(email_threads)} relevant email threads")
            return email_threads
            
        except Exception as e:
            logger.error(f"Failed to gather email data: {e}")
            return []
    
    def _generate_briefing(self, event: Dict[str, Any], email_data: List[Dict[str, Any]]) -> str:
        """
        Reasoning Phase: Use LLM to generate meeting briefing.
        
        Args:
            event: Calendar event data
            email_data: List of relevant email threads
            
        Returns:
            Generated briefing content as markdown string
        """
        try:
            from llm_core import LLMCore
            
            llm = LLMCore()
            briefing = llm.generate_meeting_brief(event, email_data)
            
            return briefing
            
        except Exception as e:
            logger.error(f"Failed to generate briefing: {e}")
            return ""
    
    def _save_briefing(self, event: Dict[str, Any], content: str) -> str:
        """
        Action Phase: Save briefing to local file.
        
        Args:
            event: Calendar event data
            content: Briefing content
            
        Returns:
            Path to saved briefing file
        """
        try:
            filename = self._generate_briefing_filename(event)
            filepath = os.path.join(self.briefings_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"Briefing saved to: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to save briefing: {e}")
            return ""
    
    def _send_notification(self, event: Dict[str, Any], briefing_content: str, briefing_path: str):
        """
        Action Phase: Send email notification to user.
        
        Args:
            event: Calendar event data
            briefing_content: The briefing content
            briefing_path: Path to saved briefing file
        """
        try:
            event_title = event.get('summary', 'Untitled Meeting')
            start_time = event.get('start', {}).get('dateTime', 'Unknown time')
            
            # Parse start time for better formatting
            try:
                if start_time != 'Unknown time':
                    dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                    formatted_time = dt.strftime("%B %d, %Y at %I:%M %p")
                else:
                    formatted_time = start_time
            except:
                formatted_time = start_time
            
            subject = f"📋 Meeting Briefing Ready: {event_title}"
            
            body = f"""# Meeting Briefing Ready

Your AI-generated briefing for **{event_title}** is ready!

**Meeting Time:** {formatted_time}
**Briefing File:** {os.path.basename(briefing_path)}

---

{briefing_content}

---

*This briefing was automatically generated by your Autonomous Meeting Prep Agent.*
"""
            
            success = self.google_services.send_notification_email(
                subject=subject,
                body=body
            )
            
            if success:
                logger.info(f"Notification sent for: {event_title}")
            else:
                logger.warning(f"Failed to send notification for: {event_title}")
                
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
    
    def _generate_briefing_filename(self, event: Dict[str, Any]) -> str:
        """
        Generate a standardized filename for the briefing.
        
        Args:
            event: Calendar event data
            
        Returns:
            Formatted filename string
        """
        try:
            # Get event start time
            start_time = event.get('start', {}).get('dateTime', '')
            if start_time:
                dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                date_str = dt.strftime("%Y-%m-%d")
            else:
                date_str = datetime.now().strftime("%Y-%m-%d")
            
            # Clean up title for filename
            title = event.get('summary', 'Meeting')
            clean_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).strip()
            clean_title = clean_title.replace(' ', '-')[:50]  # Limit length
            
            return f"{date_str}_{clean_title}.md"
            
        except Exception as e:
            logger.error(f"Failed to generate filename: {e}")
            return f"{datetime.now().strftime('%Y-%m-%d')}_Meeting.md"
