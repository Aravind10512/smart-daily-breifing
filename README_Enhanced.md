# Enhanced Autonomous Meeting Prep Agent

A sophisticated multi-account autonomous agent that can manage tasks across multiple Google accounts with intelligent scheduling and execution capabilities.

## 🚀 Features

### Multi-Account Management
- **Multiple Google Accounts**: Connect and manage multiple Google accounts
- **Account Authentication**: Secure OAuth 2.0 authentication flow
- **Account Switching**: Seamless switching between accounts for task execution
- **Account Status Monitoring**: Real-time status tracking for all connected accounts

### Advanced Task Scheduling
- **Custom Task Scheduling**: Schedule tasks for specific dates and times
- **Multiple Task Types**: 
  - Meeting Preparation
  - Email Summary & Analysis
  - Calendar Pattern Analysis
  - Contact Research
  - Document Review
  - Follow-up Reminders
- **Quick Task Templates**: Pre-configured tasks for common scenarios
- **Automatic Retry Logic**: Failed tasks are automatically retried
- **Task History**: Complete audit trail of all task executions

### Intelligent Automation
- **Autonomous Execution**: Runs continuously in background mode
- **AI-Powered Analysis**: Uses Google Gemini Pro for intelligent insights
- **Smart Briefing Generation**: Context-aware meeting preparation
- **Email Pattern Recognition**: Identifies important emails and patterns
- **Calendar Analytics**: Provides insights on meeting patterns and productivity

### Web Dashboard
- **Real-time Monitoring**: Live status updates and system monitoring
- **Intuitive Interface**: Easy-to-use web interface for all operations
- **Quick Actions**: One-click scheduling for common tasks
- **Task Management**: View, schedule, and monitor all tasks
- **Account Management**: Add, authenticate, and manage Google accounts

## 🏗️ Architecture

```
Enhanced Autonomous Agent
├── Web Interface (Flask)
├── Multi-Account Manager
├── Task Scheduler & Executor
├── Google Services Integration
├── AI Processing (Gemini)
└── Database (SQLite)
```

### Core Components

1. **enhanced_main.py**: Flask web application with full dashboard
2. **enhanced_agent.py**: Core autonomous agent with multi-account support
3. **multi_account_manager.py**: Account and task management system
4. **multi_account_google_services.py**: Google API integration with account switching
5. **llm_core.py**: AI processing with Google Gemini Pro

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.10 or higher
- Google Cloud Project with APIs enabled
- Google OAuth 2.0 credentials

### 1. Clone and Install Dependencies
```bash
git clone https://github.com/yourusername/smart-daily-briefing.git
cd smart-daily-briefing
pip install -r requirements_enhanced.txt
```

### 2. Set up Google Cloud Credentials
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the following APIs:
   - Gmail API
   - Google Calendar API
   - Google People API
   - Google Drive API (optional)

4. Create OAuth 2.0 credentials:
   - Go to "Credentials" → "Create Credentials" → "OAuth 2.0 Client ID"
   - Application type: "Web application"
   - Authorized redirect URIs: `http://localhost:8080/auth/callback`
   - Download the JSON file

### 3. Configure Environment
```bash
# Create environment file
cp .env.example .env

# Edit .env with your settings
GOOGLE_CLIENT_ID=your_client_id
GOOGLE_CLIENT_SECRET=your_client_secret
GEMINI_API_KEY=your_gemini_api_key
FLASK_SECRET_KEY=your_secret_key
```

### 4. Initialize Database
```bash
python -c "from multi_account_manager import AccountManager, TaskManager; AccountManager(); TaskManager()"
```

## 🚀 Running the Agent

### Start the Web Interface
```bash
python enhanced_main.py
```

The dashboard will be available at: `http://localhost:8080`

### Using the Dashboard

1. **Add Accounts**: Navigate to "Accounts" → "Add Account"
2. **Authenticate**: Complete OAuth flow for each account
3. **Schedule Tasks**: Use "Quick Tasks" or "Schedule Task" for custom tasks
4. **Monitor**: Use "Control Panel" to start/stop the agent and monitor execution

## 📋 Task Types

### 1. Meeting Preparation
- Analyzes upcoming meetings (next 24 hours by default)
- Searches for related emails with attendees
- Generates AI-powered briefings with context
- Saves briefings as markdown files

**Parameters:**
- `hours_ahead`: How many hours ahead to look for meetings
- `max_emails`: Maximum emails to analyze per meeting

### 2. Email Summary
- Searches emails based on query (unread, important, etc.)
- Generates AI summary of key themes and action items
- Identifies urgent items requiring attention

**Parameters:**
- `query`: Gmail search query (e.g., "is:unread", "is:important")
- `max_emails`: Maximum emails to process

### 3. Calendar Analysis
- Analyzes calendar patterns over specified period
- Calculates meeting metrics and productivity insights
- Provides AI-generated recommendations

**Parameters:**
- `analysis_period_days`: Number of days to analyze

### 4. Contact Research
- Researches specified contacts
- Finds recent email interactions
- Provides interaction history and patterns

**Parameters:**
- `contact_emails`: List of email addresses to research

## 🎯 Quick Task Templates

### Morning Meeting Prep
- **When**: Tomorrow at 8:00 AM
- **What**: Prepares briefings for all meetings in next 24 hours
- **Perfect for**: Daily morning routine

### Daily Email Summary
- **When**: Tomorrow at 9:00 AM  
- **What**: Summarizes all unread emails
- **Perfect for**: Daily email triage

### Weekly Calendar Analysis
- **When**: Next Monday at 10:00 AM
- **What**: Analyzes previous week's calendar patterns
- **Perfect for**: Weekly productivity review

### Urgent Email Summary
- **When**: Immediately
- **What**: Analyzes urgent and important unread emails
- **Perfect for**: Quick urgent email check

## ⚙️ Configuration

### Task Execution Settings
- **Check Interval**: 60 seconds
- **Max Retries**: 3 attempts per task
- **Retry Delay**: 30 minutes between retries
- **Notification**: Email notifications on completion

### Google API Scopes
```python
SCOPES = [
    'https://www.googleapis.com/auth/calendar.readonly',
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/contacts.readonly'
]
```

## 📊 Database Schema

### Accounts Table
- `account_id`: Unique identifier
- `email`: Google account email
- `display_name`: User-friendly name
- `credentials_file`: Path to stored credentials
- `created_at`: Account creation timestamp
- `last_used`: Last time account was used

### Tasks Table
- `task_id`: Unique identifier
- `account_id`: Associated account
- `task_type`: Type of task (enum)
- `title`: Task title
- `description`: Task description
- `status`: Current status (pending, in_progress, completed, failed)
- `scheduled_time`: When to execute
- `parameters`: JSON parameters for task
- `result`: Execution result
- `retry_count`: Number of retry attempts
- `created_at`: Task creation time
- `updated_at`: Last update time

## 🔒 Security Features

- **OAuth 2.0**: Secure Google account authentication
- **Encrypted Storage**: Secure credential storage
- **Scoped Access**: Minimal required permissions
- **Session Management**: Secure web session handling
- **No Data Persistence**: Temporary data processing only

## 🚨 Troubleshooting

### Common Issues

**OAuth Error**: "redirect_uri_mismatch"
- Ensure redirect URI in Google Console matches: `http://localhost:8080/auth/callback`

**Import Errors**:
```bash
pip install -r requirements_enhanced.txt
```

**Database Issues**:
```bash
# Reset database
rm accounts.db tasks.db
python -c "from multi_account_manager import AccountManager, TaskManager; AccountManager(); TaskManager()"
```

**Port 8080 in use**:
```bash
# Find and kill process using port 8080
lsof -ti:8080 | xargs kill -9
```

## 📈 Monitoring & Logs

### Web Dashboard Monitoring
- Real-time agent status
- Task execution progress
- Account authentication status
- System performance metrics

### Log Files
```bash
# View application logs
tail -f logs/agent.log

# View Flask logs
tail -f logs/flask.log
```

## 🔄 API Endpoints

### REST API
- `GET /api/accounts` - List all accounts
- `GET /api/tasks` - List tasks (optional: filter by account)
- `GET /api/agent_status` - Get current agent status
- `POST /start_agent` - Start autonomous mode
- `POST /stop_agent` - Stop autonomous mode
- `POST /execute_pending` - Execute pending tasks immediately

## 🎨 Customization

### Adding New Task Types

1. **Add to TaskType enum** in `multi_account_manager.py`:
```python
class TaskType(Enum):
    CUSTOM_TASK = "custom_task"
```

2. **Implement execution logic** in `enhanced_agent.py`:
```python
def _execute_custom_task(self, task: Task) -> Dict[str, Any]:
    # Implementation here
    pass
```

3. **Add to web interface** in templates.

### Custom AI Prompts
Modify prompts in `llm_core.py` to customize AI behavior:
```python
def generate_custom_analysis(self, data):
    prompt = f"Custom analysis prompt: {data}"
    return self.model.generate_content(prompt).text
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Google APIs for integration capabilities
- Google Gemini Pro for AI processing
- Flask for web framework
- Bootstrap for UI components

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Check the troubleshooting section
- Review the logs for error details

---

**Built with ❤️ for intelligent work automation**
