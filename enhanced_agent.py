import os
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import time
import asyncio
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from multi_account_manager import (
    AccountManager, TaskManager, TaskType, TaskStatus, Task, Account
)
from multi_account_google_services import MultiAccountGoogleServices
from llm_core import LLMCore

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class EnhancedAutonomousAgent:
    """
    Enhanced autonomous agent that can work with multiple accounts
    and execute custom tasks at assigned times
    """
    
    def __init__(self):
        self.account_manager = AccountManager()
        self.task_manager = TaskManager()
        self.google_services = MultiAccountGoogleServices(self.account_manager)
        self.llm_core = LLMCore()
        self.is_running = False
        self.executor = ThreadPoolExecutor(max_workers=5)
    
    def add_account(self, email: str, credentials_file: str, display_name: str) -> str:
        """Add a new Google account to the agent"""
        try:
            account_id = self.account_manager.add_account(email, credentials_file, display_name)
            logger.info(f"Added account: {display_name} ({email}) with ID: {account_id}")
            return account_id
        except Exception as e:
            logger.error(f"Failed to add account {email}: {e}")
            raise
    
    def authenticate_account(self, account_id: str, authorization_code: str = None) -> bool:
        """Authenticate a specific account"""
        return self.google_services.authenticate_account(account_id, authorization_code)
    
    def get_authorization_url(self, account_id: str) -> str:
        """Get OAuth authorization URL for an account"""
        return self.google_services.get_authorization_url(account_id)
    
    def schedule_task(self, account_id: str, task_type: str, title: str, 
                     description: str, scheduled_time: datetime, 
                     parameters: Dict[str, Any] = None) -> str:
        """Schedule a task to be executed at a specific time"""
        try:
            task_type_enum = TaskType(task_type)
            task_id = self.task_manager.create_task(
                account_id=account_id,
                task_type=task_type_enum,
                title=title,
                description=description,
                scheduled_time=scheduled_time,
                parameters=parameters or {}
            )
            logger.info(f"Scheduled task '{title}' for {scheduled_time}")
            return task_id
        except Exception as e:
            logger.error(f"Failed to schedule task: {e}")
            raise
    
    def schedule_meeting_prep(self, account_id: str, scheduled_time: datetime, 
                            meeting_filter: Dict[str, Any] = None) -> str:
        """Schedule a meeting preparation task"""
        parameters = {
            'hours_ahead': 24,
            'email_days_back': 14,
            'max_emails': 3,
            'meeting_filter': meeting_filter or {}
        }
        
        return self.schedule_task(
            account_id=account_id,
            task_type=TaskType.MEETING_PREP.value,
            title="Automated Meeting Preparation",
            description="Analyze upcoming meetings and prepare briefings",
            scheduled_time=scheduled_time,
            parameters=parameters
        )
    
    def schedule_email_summary(self, account_id: str, scheduled_time: datetime,
                              email_query: str = "is:unread", max_emails: int = 20) -> str:
        """Schedule an email summary task"""
        parameters = {
            'query': email_query,
            'max_emails': max_emails,
            'include_attachments': False
        }
        
        return self.schedule_task(
            account_id=account_id,
            task_type=TaskType.EMAIL_SUMMARY.value,
            title="Email Summary Report",
            description=f"Summarize emails matching: {email_query}",
            scheduled_time=scheduled_time,
            parameters=parameters
        )
    
    def schedule_calendar_analysis(self, account_id: str, scheduled_time: datetime,
                                 analysis_period_days: int = 30) -> str:
        """Schedule a calendar analysis task"""
        parameters = {
            'analysis_period_days': analysis_period_days,
            'include_metrics': True,
            'include_patterns': True
        }
        
        return self.schedule_task(
            account_id=account_id,
            task_type=TaskType.CALENDAR_ANALYSIS.value,
            title="Calendar Analysis Report",
            description=f"Analyze calendar patterns for the last {analysis_period_days} days",
            scheduled_time=scheduled_time,
            parameters=parameters
        )
    
    def schedule_contact_research(self, account_id: str, scheduled_time: datetime,
                                contact_emails: List[str]) -> str:
        """Schedule a contact research task"""
        parameters = {
            'contact_emails': contact_emails,
            'include_recent_interactions': True,
            'interaction_days_back': 90
        }
        
        return self.schedule_task(
            account_id=account_id,
            task_type=TaskType.CONTACT_RESEARCH.value,
            title="Contact Research Report",
            description=f"Research {len(contact_emails)} contacts and recent interactions",
            scheduled_time=scheduled_time,
            parameters=parameters
        )
    
    def execute_pending_tasks(self):
        """Execute all pending tasks across all accounts"""
        pending_tasks = self.task_manager.get_pending_tasks()
        
        if not pending_tasks:
            logger.debug("No pending tasks to execute")
            return
        
        logger.info(f"Executing {len(pending_tasks)} pending tasks")
        
        for task in pending_tasks:
            try:
                self.task_manager.update_task_status(task.task_id, TaskStatus.IN_PROGRESS)
                
                # Execute task based on type
                result = self._execute_task(task)
                
                if result:
                    self.task_manager.update_task_status(
                        task.task_id, TaskStatus.COMPLETED, result=result
                    )
                    logger.info(f"Completed task: {task.title}")
                else:
                    self._handle_task_failure(task, "Task execution returned no result")
                    
            except Exception as e:
                self._handle_task_failure(task, str(e))
    
    def _execute_task(self, task: Task) -> Optional[Dict[str, Any]]:
        """Execute a specific task"""
        logger.info(f"Executing task: {task.title} (Type: {task.task_type.value})")
        
        # Ensure account is authenticated
        if not self.google_services.switch_to_account(task.account_id):
            raise Exception(f"Failed to authenticate account: {task.account_id}")
        
        if task.task_type == TaskType.MEETING_PREP:
            return self._execute_meeting_prep(task)
        elif task.task_type == TaskType.EMAIL_SUMMARY:
            return self._execute_email_summary(task)
        elif task.task_type == TaskType.CALENDAR_ANALYSIS:
            return self._execute_calendar_analysis(task)
        elif task.task_type == TaskType.CONTACT_RESEARCH:
            return self._execute_contact_research(task)
        elif task.task_type == TaskType.DOCUMENT_REVIEW:
            return self._execute_document_review(task)
        elif task.task_type == TaskType.FOLLOW_UP_REMINDERS:
            return self._execute_follow_up_reminders(task)
        else:
            raise Exception(f"Unknown task type: {task.task_type}")
    
    def _execute_meeting_prep(self, task: Task) -> Dict[str, Any]:
        """Execute meeting preparation task"""
        params = task.parameters
        hours_ahead = params.get('hours_ahead', 24)
        
        # Get upcoming events
        now = datetime.utcnow()
        end_time = now + timedelta(hours=hours_ahead)
        
        events = self.google_services.get_calendar_events(
            task.account_id,
            time_min=now.isoformat() + 'Z',
            time_max=end_time.isoformat() + 'Z'
        )
        
        # Filter events with attendees
        meetings = [e for e in events if e.get('attendees') and len(e.get('attendees', [])) > 1]
        
        briefings = []
        for meeting in meetings:
            # Get attendee emails
            attendee_emails = [a.get('email') for a in meeting.get('attendees', []) if a.get('email')]
            
            if attendee_emails:
                # Search for emails with attendees
                email_query = f"({' OR '.join([f'from:{email} OR to:{email}' for email in attendee_emails])})"
                emails = self.google_services.search_emails(
                    task.account_id, email_query, max_results=params.get('max_emails', 3)
                )
                
                # Generate briefing using LLM
                briefing = self.llm_core.generate_meeting_brief(meeting, emails)
                
                # Save briefing
                briefing_file = self._save_briefing(meeting, briefing)
                
                briefings.append({
                    'meeting_title': meeting.get('summary'),
                    'meeting_time': meeting.get('start', {}).get('dateTime'),
                    'briefing_file': briefing_file,
                    'attendee_count': len(attendee_emails)
                })
        
        # Send notification email
        self._send_task_notification(task, f"Generated {len(briefings)} meeting briefings")
        
        return {
            'meetings_processed': len(meetings),
            'briefings_generated': len(briefings),
            'briefing_details': briefings
        }
    
    def _execute_email_summary(self, task: Task) -> Dict[str, Any]:
        """Execute email summary task"""
        params = task.parameters
        query = params.get('query', 'is:unread')
        max_emails = params.get('max_emails', 20)
        
        # Get emails
        emails = self.google_services.search_emails(task.account_id, query, max_emails)
        
        # Process emails for summary
        email_summaries = []
        for email in emails:
            headers = email.get('payload', {}).get('headers', [])
            subject = next((h['value'] for h in headers if h['name'].lower() == 'subject'), 'No Subject')
            sender = next((h['value'] for h in headers if h['name'].lower() == 'from'), 'Unknown Sender')
            
            email_summaries.append({
                'subject': subject,
                'sender': sender,
                'snippet': email.get('snippet', ''),
                'id': email.get('id')
            })
        
        # Generate AI summary
        summary_prompt = self._build_email_summary_prompt(email_summaries)
        ai_summary = self.llm_core.model.generate_content(summary_prompt).text
        
        # Save summary report
        summary_file = self._save_email_summary(task, ai_summary, email_summaries)
        
        # Send notification
        self._send_task_notification(task, f"Processed {len(emails)} emails")
        
        return {
            'emails_processed': len(emails),
            'summary_file': summary_file,
            'ai_summary': ai_summary[:500] + '...' if len(ai_summary) > 500 else ai_summary
        }
    
    def _execute_calendar_analysis(self, task: Task) -> Dict[str, Any]:
        """Execute calendar analysis task"""
        params = task.parameters
        days_back = params.get('analysis_period_days', 30)
        
        # Get calendar events for analysis period
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days_back)
        
        events = self.google_services.get_calendar_events(
            task.account_id,
            time_min=start_time.isoformat() + 'Z',
            time_max=end_time.isoformat() + 'Z',
            max_results=200
        )
        
        # Analyze patterns
        analysis = self._analyze_calendar_patterns(events)
        
        # Generate AI insights
        insights_prompt = self._build_calendar_analysis_prompt(analysis)
        ai_insights = self.llm_core.model.generate_content(insights_prompt).text
        
        # Save analysis report
        analysis_file = self._save_calendar_analysis(task, analysis, ai_insights)
        
        # Send notification
        self._send_task_notification(task, f"Analyzed {len(events)} calendar events")
        
        return {
            'events_analyzed': len(events),
            'analysis_file': analysis_file,
            'total_meeting_hours': analysis.get('total_hours', 0),
            'average_meetings_per_day': analysis.get('avg_meetings_per_day', 0)
        }
    
    def _execute_contact_research(self, task: Task) -> Dict[str, Any]:
        """Execute contact research task"""
        params = task.parameters
        contact_emails = params.get('contact_emails', [])
        
        contact_reports = []
        for email in contact_emails:
            # Search for interactions with this contact
            query = f"from:{email} OR to:{email}"
            interactions = self.google_services.search_emails(task.account_id, query, max_results=10)
            
            # Get contact info
            contacts = self.google_services.get_contacts(task.account_id)
            contact_info = next((c for c in contacts 
                               if any(e.get('value', '').lower() == email.lower() 
                                     for e in c.get('emailAddresses', []))), None)
            
            contact_reports.append({
                'email': email,
                'interaction_count': len(interactions),
                'contact_info': contact_info,
                'recent_interactions': interactions[:3]  # Latest 3
            })
        
        # Generate research summary
        research_file = self._save_contact_research(task, contact_reports)
        
        # Send notification
        self._send_task_notification(task, f"Researched {len(contact_emails)} contacts")
        
        return {
            'contacts_researched': len(contact_emails),
            'research_file': research_file,
            'total_interactions': sum(r['interaction_count'] for r in contact_reports)
        }
    
    def _execute_document_review(self, task: Task) -> Dict[str, Any]:
        """Execute document review task"""
        # Implementation for document review
        # This would analyze Google Drive documents
        return {'status': 'not_implemented'}
    
    def _execute_follow_up_reminders(self, task: Task) -> Dict[str, Any]:
        """Execute follow-up reminders task"""
        # Implementation for follow-up reminders
        # This would check for emails that need responses
        return {'status': 'not_implemented'}
    
    def _handle_task_failure(self, task: Task, error_message: str):
        """Handle task execution failure"""
        task.retry_count += 1
        
        if task.retry_count < task.max_retries:
            # Reschedule for retry
            new_time = datetime.now() + timedelta(minutes=30)  # Retry in 30 minutes
            task.scheduled_time = new_time
            self.task_manager.update_task_status(
                task.task_id, TaskStatus.PENDING, error_message=error_message
            )
            logger.warning(f"Task {task.task_id} failed, retrying at {new_time}: {error_message}")
        else:
            # Mark as failed
            self.task_manager.update_task_status(
                task.task_id, TaskStatus.FAILED, error_message=error_message
            )
            logger.error(f"Task {task.task_id} failed permanently: {error_message}")
    
    def _save_briefing(self, meeting: Dict[str, Any], briefing: str) -> str:
        """Save briefing to file"""
        # Implementation from original agent.py
        title = meeting.get('summary', 'Meeting')
        start_time = meeting.get('start', {}).get('dateTime', '')
        
        try:
            if start_time:
                dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                date_str = dt.strftime("%Y-%m-%d")
            else:
                date_str = datetime.now().strftime("%Y-%m-%d")
            
            clean_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).strip()
            clean_title = clean_title.replace(' ', '-')[:50]
            
            filename = f"{date_str}_{clean_title}.md"
            filepath = os.path.join("briefings", filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(briefing)
            
            return filepath
        except Exception as e:
            logger.error(f"Failed to save briefing: {e}")
            return ""
    
    def _send_task_notification(self, task: Task, summary: str):
        """Send task completion notification"""
        account = self.account_manager.get_account(task.account_id)
        if not account:
            return
        
        subject = f"Task Completed: {task.title}"
        body = f"""
Task: {task.title}
Description: {task.description}
Status: Completed
Summary: {summary}
Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

This is an automated notification from your Autonomous Agent.
"""
        
        self.google_services.send_email(task.account_id, account.email, subject, body)
    
    def _build_email_summary_prompt(self, email_summaries: List[Dict[str, Any]]) -> str:
        """Build prompt for email summary generation"""
        emails_text = "\n".join([
            f"From: {email['sender']}\nSubject: {email['subject']}\nSnippet: {email['snippet']}\n---"
            for email in email_summaries
        ])
        
        return f"""
Please create a concise summary of the following emails:

{emails_text}

Provide:
1. Overall themes and topics
2. Urgent items requiring attention
3. Action items or next steps
4. Key people and relationships

Keep the summary professional and actionable.
"""
    
    def _save_email_summary(self, task: Task, summary: str, emails: List[Dict[str, Any]]) -> str:
        """Save email summary to file"""
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"email_summary_{timestamp}.md"
        filepath = os.path.join("briefings", filename)
        
        content = f"""# Email Summary Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Account:** {task.account_id}
**Emails Processed:** {len(emails)}

## AI Summary

{summary}

## Email Details

"""
        
        for email in emails:
            content += f"""### {email['subject']}
**From:** {email['sender']}
**Snippet:** {email['snippet']}

---

"""
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return filepath
    
    def _analyze_calendar_patterns(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze calendar patterns"""
        # Basic analysis implementation
        total_events = len(events)
        total_hours = 0
        meeting_days = set()
        
        for event in events:
            start = event.get('start', {}).get('dateTime')
            end = event.get('end', {}).get('dateTime')
            
            if start and end:
                try:
                    start_dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                    end_dt = datetime.fromisoformat(end.replace('Z', '+00:00'))
                    duration = (end_dt - start_dt).total_seconds() / 3600
                    total_hours += duration
                    meeting_days.add(start_dt.date())
                except:
                    pass
        
        days_with_meetings = len(meeting_days)
        avg_meetings_per_day = total_events / max(days_with_meetings, 1)
        
        return {
            'total_events': total_events,
            'total_hours': round(total_hours, 2),
            'days_with_meetings': days_with_meetings,
            'avg_meetings_per_day': round(avg_meetings_per_day, 2),
            'avg_hours_per_day': round(total_hours / max(days_with_meetings, 1), 2)
        }
    
    def _build_calendar_analysis_prompt(self, analysis: Dict[str, Any]) -> str:
        """Build prompt for calendar analysis"""
        return f"""
Please analyze the following calendar metrics and provide insights:

Total Events: {analysis['total_events']}
Total Meeting Hours: {analysis['total_hours']}
Days with Meetings: {analysis['days_with_meetings']}
Average Meetings per Day: {analysis['avg_meetings_per_day']}
Average Hours per Day: {analysis['avg_hours_per_day']}

Provide insights about:
1. Meeting workload and productivity
2. Time management recommendations
3. Pattern observations
4. Suggestions for optimization
"""
    
    def _save_calendar_analysis(self, task: Task, analysis: Dict[str, Any], insights: str) -> str:
        """Save calendar analysis to file"""
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"calendar_analysis_{timestamp}.md"
        filepath = os.path.join("briefings", filename)
        
        content = f"""# Calendar Analysis Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Account:** {task.account_id}
**Analysis Period:** {task.parameters.get('analysis_period_days', 30)} days

## Metrics

- **Total Events:** {analysis['total_events']}
- **Total Meeting Hours:** {analysis['total_hours']}
- **Days with Meetings:** {analysis['days_with_meetings']}
- **Average Meetings per Day:** {analysis['avg_meetings_per_day']}
- **Average Hours per Day:** {analysis['avg_hours_per_day']}

## AI Insights

{insights}
"""
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return filepath
    
    def _save_contact_research(self, task: Task, reports: List[Dict[str, Any]]) -> str:
        """Save contact research to file"""
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"contact_research_{timestamp}.md"
        filepath = os.path.join("briefings", filename)
        
        content = f"""# Contact Research Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Account:** {task.account_id}
**Contacts Researched:** {len(reports)}

"""
        
        for report in reports:
            content += f"""## {report['email']}

**Interaction Count:** {report['interaction_count']}

"""
            if report['contact_info']:
                content += f"**Contact Info:** Found in address book\n"
            else:
                content += f"**Contact Info:** Not found in address book\n"
            
            content += "\n---\n\n"
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return filepath
    
    def start_autonomous_mode(self):
        """Start the autonomous agent in background mode"""
        self.is_running = True
        logger.info("Enhanced Autonomous Agent started")
        
        while self.is_running:
            try:
                self.execute_pending_tasks()
                time.sleep(60)  # Check every minute
            except KeyboardInterrupt:
                logger.info("Agent stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in autonomous mode: {e}")
                time.sleep(60)
    
    def stop_autonomous_mode(self):
        """Stop the autonomous agent"""
        self.is_running = False
        logger.info("Enhanced Autonomous Agent stopped")
    
    def get_task_history(self, account_id: str = None) -> List[Dict[str, Any]]:
        """Get task execution history"""
        tasks = self.task_manager.get_task_history(account_id)
        return [
            {
                'task_id': task.task_id,
                'title': task.title,
                'type': task.task_type.value,
                'status': task.status.value,
                'scheduled_time': task.scheduled_time.isoformat(),
                'completed_time': task.updated_at.isoformat() if task.updated_at else None,
                'account_id': task.account_id
            }
            for task in tasks
        ]
    
    def get_accounts_status(self) -> List[Dict[str, Any]]:
        """Get status of all accounts"""
        accounts = self.account_manager.list_accounts()
        return [
            {
                'account_id': acc.account_id,
                'email': acc.email,
                'display_name': acc.display_name,
                'is_authenticated': self.google_services.is_account_authenticated(acc.account_id),
                'last_used': acc.last_used
            }
            for acc in accounts
        ]
