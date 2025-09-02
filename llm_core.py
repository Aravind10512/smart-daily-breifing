import os
import logging
from typing import List, Dict, Any
import google.generativeai as genai
from datetime import datetime

logger = logging.getLogger(__name__)

class LLMCore:
    """
    Handles all interactions with the Google Gemini AI API.
    Responsible for synthesizing calendar and email data into structured meeting briefings.
    """
    
    def __init__(self):
        """Initialize the LLM core with Gemini API."""
        self.api_key = os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required")
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        
        # Initialize the model
        self.model = genai.GenerativeModel('gemini-pro')
        
        logger.info("LLM Core initialized with Gemini Pro")
    
    def generate_meeting_brief(self, event_data: Dict[str, Any], email_threads: List[Dict[str, Any]]) -> str:
        """
        Generate a comprehensive meeting briefing using AI.
        
        Args:
            event_data: Calendar event information
            email_threads: List of relevant email conversations
            
        Returns:
            Formatted meeting briefing as markdown string
        """
        try:
            # Prepare the prompt with event and email data
            prompt = self._build_briefing_prompt(event_data, email_threads)
            
            # Generate content using Gemini
            logger.info("Generating briefing with Gemini AI...")
            response = self.model.generate_content(prompt)
            
            if not response.text:
                logger.error("Empty response from Gemini API")
                return self._generate_fallback_briefing(event_data)
            
            # Add metadata header
            briefing = self._add_briefing_metadata(event_data, response.text)
            
            logger.info("Briefing generated successfully")
            return briefing
            
        except Exception as e:
            logger.error(f"Failed to generate briefing with AI: {e}")
            return self._generate_fallback_briefing(event_data)
    
    def _build_briefing_prompt(self, event_data: Dict[str, Any], email_threads: List[Dict[str, Any]]) -> str:
        """
        Build the prompt for the AI model with all relevant context.
        
        Args:
            event_data: Calendar event information
            email_threads: List of email conversations
            
        Returns:
            Complete prompt string for the AI model
        """
        
        # Extract event details
        event_title = event_data.get('summary', 'Untitled Meeting')
        event_description = event_data.get('description', 'No description provided')
        
        # Format start time
        start_time = event_data.get('start', {}).get('dateTime', 'Unknown time')
        try:
            if start_time != 'Unknown time':
                dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                formatted_time = dt.strftime("%B %d, %Y at %I:%M %p")
            else:
                formatted_time = start_time
        except:
            formatted_time = start_time
        
        # Extract attendees
        attendees = event_data.get('attendees', [])
        attendee_list = [
            f"- {attendee.get('email', 'Unknown')} {'(Organizer)' if attendee.get('organizer') else ''}"
            for attendee in attendees
        ]
        
        # Format email threads
        email_context = self._format_email_threads(email_threads)
        
        prompt = f"""You are an expert executive assistant tasked with creating a comprehensive meeting briefing. 

**MEETING INFORMATION:**
- **Title:** {event_title}
- **Date & Time:** {formatted_time}
- **Description:** {event_description}

**ATTENDEES:**
{chr(10).join(attendee_list) if attendee_list else '- No attendees listed'}

**RECENT EMAIL CONTEXT:**
{email_context}

**INSTRUCTIONS:**
Please create a structured meeting briefing in Markdown format that includes the following sections:

## Meeting Objective
A clear, one-sentence summary of what this meeting aims to accomplish based on the title, description, and email context.

## Attendee Profiles
For each attendee, provide a brief summary of:
- Their role/relationship (if identifiable from emails)
- Key points from recent communications
- Any pending items or concerns they've raised

## Key Discussion Points
A bulleted list of topics, action items, or unresolved questions identified from the email threads that are likely to be discussed in this meeting.

## Suggested Talking Points
2-3 proactive questions or discussion points you recommend the user bring up during the meeting to drive value and engagement.

## Action Items to Track
Any follow-up items or commitments that should be monitored coming out of this meeting.

**IMPORTANT GUIDELINES:**
- Be concise but thorough
- Focus on actionable insights
- If email context is limited, base recommendations on the meeting title and description
- Use professional, executive-level language
- Prioritize information that will help the user be more prepared and effective
- If you cannot determine specific details, provide general but helpful guidance

Generate the briefing now:"""

        return prompt
    
    def _format_email_threads(self, email_threads: List[Dict[str, Any]]) -> str:
        """
        Format email thread data for inclusion in the prompt.
        
        Args:
            email_threads: List of email conversations
            
        Returns:
            Formatted email context string
        """
        if not email_threads:
            return "No recent email conversations found with the attendees."
        
        formatted_emails = []
        for i, thread in enumerate(email_threads, 1):
            email_text = f"""
**Email Thread {i}:**
- **Subject:** {thread.get('subject', 'No subject')}
- **From:** {thread.get('sender', 'Unknown sender')}
- **Date:** {thread.get('date', 'Unknown date')}
- **Content Preview:** {thread.get('body', 'No content')[:500]}...
"""
            formatted_emails.append(email_text)
        
        return "\n".join(formatted_emails)
    
    def _add_briefing_metadata(self, event_data: Dict[str, Any], ai_content: str) -> str:
        """
        Add metadata header to the generated briefing.
        
        Args:
            event_data: Calendar event information
            ai_content: AI-generated briefing content
            
        Returns:
            Complete briefing with metadata
        """
        event_title = event_data.get('summary', 'Untitled Meeting')
        generation_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        metadata = f"""# Meeting Briefing: {event_title}

**Generated:** {generation_time}  
**Agent:** Autonomous Meeting Prep Agent  

---

"""
        
        return metadata + ai_content
    
    def _generate_fallback_briefing(self, event_data: Dict[str, Any]) -> str:
        """
        Generate a basic briefing when AI generation fails.
        
        Args:
            event_data: Calendar event information
            
        Returns:
            Basic briefing content
        """
        event_title = event_data.get('summary', 'Untitled Meeting')
        event_description = event_data.get('description', 'No description provided')
        
        # Format start time
        start_time = event_data.get('start', {}).get('dateTime', 'Unknown time')
        try:
            if start_time != 'Unknown time':
                dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                formatted_time = dt.strftime("%B %d, %Y at %I:%M %p")
            else:
                formatted_time = start_time
        except:
            formatted_time = start_time
        
        # Extract attendees
        attendees = event_data.get('attendees', [])
        attendee_list = [attendee.get('email', 'Unknown') for attendee in attendees]
        
        generation_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        fallback_briefing = f"""# Meeting Briefing: {event_title}

**Generated:** {generation_time}  
**Agent:** Autonomous Meeting Prep Agent  
**Status:** Fallback briefing (AI generation unavailable)

---

## Meeting Details

**Date & Time:** {formatted_time}  
**Description:** {event_description}

## Attendees

{chr(10).join([f"- {email}" for email in attendee_list]) if attendee_list else "- No attendees listed"}

## Meeting Objective

Based on the meeting title "{event_title}", this appears to be a {self._infer_meeting_type(event_title)} meeting.

## Suggested Preparation

- Review the meeting description and any shared documents
- Prepare any questions or updates relevant to the topic
- Bring any materials or information that may be needed

## Key Points to Consider

- Clarify meeting objectives at the start
- Take notes on action items and next steps
- Confirm follow-up responsibilities before ending

---

*Note: This is a basic briefing generated when AI analysis was unavailable. For enhanced briefings with email context analysis, ensure your Gemini API key is properly configured.*
"""
        
        return fallback_briefing
    
    def _infer_meeting_type(self, title: str) -> str:
        """
        Infer meeting type from title for fallback briefing.
        
        Args:
            title: Meeting title
            
        Returns:
            Inferred meeting type
        """
        title_lower = title.lower()
        
        if any(word in title_lower for word in ['standup', 'daily', 'scrum']):
            return 'daily standup'
        elif any(word in title_lower for word in ['review', 'retrospective', 'retro']):
            return 'review'
        elif any(word in title_lower for word in ['planning', 'plan']):
            return 'planning'
        elif any(word in title_lower for word in ['1:1', 'one on one', 'check-in']):
            return 'one-on-one'
        elif any(word in title_lower for word in ['interview', 'candidate']):
            return 'interview'
        elif any(word in title_lower for word in ['demo', 'presentation', 'showcase']):
            return 'presentation'
        else:
            return 'business'
