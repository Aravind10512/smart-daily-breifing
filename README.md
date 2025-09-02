# Autonomous Meeting Prep Agent

An intelligent Work Automation Agent that proactively prepares briefings for your upcoming meetings by analyzing your calendar and recent email conversations.

## Features

- **Autonomous Operation**: Runs on a schedule to check for upcoming meetings
- **Intelligent Perception**: Fetches calendar events and related email conversations
- **AI-Powered Reasoning**: Uses Google Gemini API to synthesize data into valuable briefings
- **Proactive Action**: Automatically saves briefings and sends email notifications

## Setup Instructions

### 1. Prerequisites

- Python 3.10 or higher
- Google Cloud Console account
- Gmail and Google Calendar access

### 2. Google API Setup

1. **Create a Google Cloud Project**:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select an existing one

2. **Enable Required APIs**:
   - Gmail API
   - Google Calendar API
   - Google Generative AI API

3. **Create OAuth 2.0 Credentials**:
   - Go to "Credentials" in the API & Services section
   - Click "Create Credentials" → "OAuth 2.0 Client ID"
   - Choose "Desktop application"
   - Download the JSON file and rename it to `credentials.json`
   - Place it in the project root directory

4. **Get Gemini API Key**:
   - Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Create an API key for Gemini
   - Save it for the environment configuration

### 3. Installation

1. **Clone or download the project**

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Create environment file**:
   Create a `.env` file in the project root:
   ```
   GEMINI_API_KEY=your_gemini_api_key_here
   USER_EMAIL=your_email_address@gmail.com
   ```

4. **Create briefings directory**:
   ```bash
   mkdir briefings
   ```

### 4. First Run & Authentication

1. **Start the application**:
   ```bash
   python main.py
   ```

2. **Complete OAuth flow**:
   - The app will start a web server on `http://localhost:5000`
   - Visit the URL and click "Authorize with Google"
   - Complete the Google OAuth flow
   - This will create a `token.json` file for future authentication

3. **Verify setup**:
   - The agent will start running automatically
   - Check the console for log messages
   - Briefings will be saved in the `briefings/` directory
   - You'll receive email notifications when briefings are ready

## How It Works

1. **Scheduled Perception**: Every hour, the agent checks your Google Calendar for events starting within the next 24 hours

2. **Data Gathering**: For each upcoming event:
   - Fetches event details (title, description, attendees, time)
   - Searches Gmail for the 3 most recent email threads with attendees from the last 14 days

3. **AI Reasoning**: Uses Google Gemini to synthesize the data into a structured briefing containing:
   - Meeting objective
   - Attendee profiles
   - Key discussion points
   - Suggested talking points

4. **Automated Action**: 
   - Saves the briefing as a Markdown file in `briefings/`
   - Sends an email notification with the complete briefing

## File Structure

```
smart-daily-briefing/
├── main.py              # Application entry point
├── agent.py             # Core agent logic
├── google_services.py   # Google API interactions
├── llm_core.py         # Gemini AI integration
├── requirements.txt     # Python dependencies
├── README.md           # This file
├── .env                # Environment variables
├── credentials.json    # Google OAuth credentials
├── token.json          # Generated after first auth
└── briefings/          # Generated meeting briefings
```

## Troubleshooting

- **Authentication Issues**: Delete `token.json` and restart the app to re-authenticate
- **API Quotas**: Check your Google Cloud Console for API usage limits
- **Missing Events**: Ensure your calendar has events with attendees in the next 24 hours
- **Email Issues**: Verify your Gmail API permissions include sending emails

## Customization

- **Schedule Frequency**: Modify the interval in `main.py` (default: hourly)
- **Email Search Range**: Adjust the date range in `google_services.py` (default: 14 days)
- **Briefing Format**: Customize the prompt in `llm_core.py`

## Security Notes

- Keep `credentials.json` and `token.json` secure and never commit them to version control
- Store your Gemini API key securely in the `.env` file
- The application requires broad Gmail and Calendar permissions for full functionality
