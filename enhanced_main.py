from flask import Flask, render_template, request, redirect, url_for, jsonify, session, flash
import os
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
import logging
import threading
import time
from dotenv import load_dotenv
from enhanced_agent import EnhancedAutonomousAgent
from multi_account_manager import TaskType

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'your-secret-key-here')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global agent instance
agent = EnhancedAutonomousAgent()

# Scheduler for autonomous execution
scheduler = BackgroundScheduler()
scheduler.start()

# Agent monitoring thread
agent_thread = None
agent_running = False

@app.route('/')
def index():
    """Dashboard showing accounts and recent tasks"""
    accounts = agent.get_accounts_status()
    recent_tasks = agent.get_task_history()[-10:]  # Last 10 tasks
    
    return render_template('dashboard.html', 
                         accounts=accounts, 
                         recent_tasks=recent_tasks)

@app.route('/accounts')
def accounts():
    """Account management page"""
    accounts = agent.get_accounts_status()
    return render_template('accounts.html', accounts=accounts)

@app.route('/add_account', methods=['GET', 'POST'])
def add_account():
    """Add a new Google account"""
    if request.method == 'POST':
        email = request.form.get('email')
        display_name = request.form.get('display_name')
        
        if not email or not display_name:
            flash('Email and display name are required', 'error')
            return render_template('add_account.html')
        
        try:
            # Check if active account already exists
            existing_account_id = agent.account_manager.account_exists(email)
            if existing_account_id:
                flash(f'Account with email {email} already exists! Redirecting to authorize existing account.', 'warning')
                # Get authorization URL for existing account
                auth_url = agent.get_authorization_url(existing_account_id)
                session['pending_account_id'] = existing_account_id
                return redirect(auth_url)
            
            # Check if inactive account exists
            inactive_account_id = agent.account_manager.get_inactive_account(email)
            if inactive_account_id:
                flash(f'Reactivating previously removed account: {email}', 'info')
            
            # For now, use a placeholder credentials file
            # In production, this would handle OAuth flow properly
            credentials_file = f"credentials_{email.replace('@', '_').replace('.', '_')}.json"
            
            account_id = agent.add_account(email, credentials_file, display_name)
            
            # Get authorization URL
            auth_url = agent.get_authorization_url(account_id)
            
            # Store account_id in session for OAuth callback
            session['pending_account_id'] = account_id
            
            if inactive_account_id:
                flash(f'Account reactivated! Please authorize access.', 'success')
            else:
                flash(f'Account added! Please authorize access.', 'success')
            return redirect(auth_url)
            
        except ValueError as e:
            # Handle specific error messages (like existing account)
            flash(str(e), 'error')
            return render_template('add_account.html')
        except Exception as e:
            flash(f'Error adding account: {str(e)}', 'error')
            return render_template('add_account.html')
    
    return render_template('add_account.html')

@app.route('/auth/callback')
def auth_callback():
    """Handle OAuth callback"""
    authorization_code = request.args.get('code')
    account_id = session.get('pending_account_id')
    
    if not authorization_code or not account_id:
        flash('Authorization failed: Missing code or account ID', 'error')
        return redirect(url_for('accounts'))
    
    try:
        success = agent.authenticate_account(account_id, authorization_code)
        
        if success:
            flash('Account authorized successfully!', 'success')
            session.pop('pending_account_id', None)
        else:
            flash('Authorization failed. Please try again.', 'error')
            
    except Exception as e:
        flash(f'Authorization error: {str(e)}', 'error')
    
    return redirect(url_for('accounts'))

@app.route('/remove_account/<account_id>', methods=['POST'])
def remove_account(account_id):
    """Remove an account"""
    try:
        success = agent.account_manager.remove_account(account_id)
        if success:
            flash('Account removed successfully!', 'success')
        else:
            flash('Failed to remove account.', 'error')
    except Exception as e:
        flash(f'Error removing account: {str(e)}', 'error')
    
    return redirect(url_for('accounts'))

@app.route('/tasks')
def tasks():
    """Task management page"""
    account_id = request.args.get('account_id')
    tasks = agent.get_task_history(account_id)
    accounts = agent.get_accounts_status()
    
    return render_template('tasks.html', 
                         tasks=tasks, 
                         accounts=accounts, 
                         selected_account=account_id)

@app.route('/schedule_task', methods=['GET', 'POST'])
def schedule_task():
    """Schedule a new task"""
    if request.method == 'POST':
        try:
            account_id = request.form.get('account_id')
            task_type = request.form.get('task_type')
            title = request.form.get('title')
            description = request.form.get('description', '')
            
            # Parse scheduled time
            scheduled_date = request.form.get('scheduled_date')
            scheduled_time = request.form.get('scheduled_time')
            scheduled_datetime = datetime.fromisoformat(f"{scheduled_date} {scheduled_time}")
            
            # Build parameters based on task type
            parameters = {}
            if task_type == TaskType.MEETING_PREP.value:
                parameters = {
                    'hours_ahead': int(request.form.get('hours_ahead', 24)),
                    'max_emails': int(request.form.get('max_emails', 3))
                }
            elif task_type == TaskType.EMAIL_SUMMARY.value:
                parameters = {
                    'query': request.form.get('email_query', 'is:unread'),
                    'max_emails': int(request.form.get('max_emails', 20))
                }
            elif task_type == TaskType.CALENDAR_ANALYSIS.value:
                parameters = {
                    'analysis_period_days': int(request.form.get('analysis_days', 30))
                }
            elif task_type == TaskType.CONTACT_RESEARCH.value:
                emails_input = request.form.get('contact_emails', '')
                contact_emails = [email.strip() for email in emails_input.split(',') if email.strip()]
                parameters = {
                    'contact_emails': contact_emails
                }
            
            task_id = agent.schedule_task(
                account_id=account_id,
                task_type=task_type,
                title=title,
                description=description,
                scheduled_time=scheduled_datetime,
                parameters=parameters
            )
            
            flash(f'Task "{title}" scheduled successfully!', 'success')
            return redirect(url_for('tasks'))
            
        except Exception as e:
            flash(f'Error scheduling task: {str(e)}', 'error')
    
    accounts = agent.get_accounts_status()
    task_types = [
        {'value': TaskType.MEETING_PREP.value, 'label': 'Meeting Preparation'},
        {'value': TaskType.EMAIL_SUMMARY.value, 'label': 'Email Summary'},
        {'value': TaskType.CALENDAR_ANALYSIS.value, 'label': 'Calendar Analysis'},
        {'value': TaskType.CONTACT_RESEARCH.value, 'label': 'Contact Research'},
        {'value': TaskType.DOCUMENT_REVIEW.value, 'label': 'Document Review'},
        {'value': TaskType.FOLLOW_UP_REMINDERS.value, 'label': 'Follow-up Reminders'}
    ]
    
    return render_template('schedule_task.html', 
                         accounts=accounts, 
                         task_types=task_types)

@app.route('/quick_tasks')
def quick_tasks():
    """Quick task templates page"""
    accounts = agent.get_accounts_status()
    return render_template('quick_tasks.html', accounts=accounts)

@app.route('/schedule_quick_task/<task_template>', methods=['POST'])
def schedule_quick_task(task_template):
    """Schedule a quick task from template"""
    account_id = request.form.get('account_id')
    
    if not account_id:
        flash('Please select an account', 'error')
        return redirect(url_for('quick_tasks'))
    
    try:
        now = datetime.now()
        
        if task_template == 'morning_prep':
            # Schedule for tomorrow morning at 8 AM
            tomorrow_8am = (now + timedelta(days=1)).replace(hour=8, minute=0, second=0, microsecond=0)
            task_id = agent.schedule_meeting_prep(account_id, tomorrow_8am)
            flash('Morning meeting prep scheduled for tomorrow 8 AM', 'success')
            
        elif task_template == 'daily_email':
            # Schedule for every day at 9 AM
            tomorrow_9am = (now + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
            task_id = agent.schedule_email_summary(account_id, tomorrow_9am)
            flash('Daily email summary scheduled for tomorrow 9 AM', 'success')
            
        elif task_template == 'weekly_calendar':
            # Schedule for next Monday at 10 AM
            days_ahead = 7 - now.weekday()  # Days until next Monday
            if days_ahead <= 0:
                days_ahead += 7
            next_monday = (now + timedelta(days=days_ahead)).replace(hour=10, minute=0, second=0, microsecond=0)
            task_id = agent.schedule_calendar_analysis(account_id, next_monday, 7)
            flash('Weekly calendar analysis scheduled for next Monday 10 AM', 'success')
            
        elif task_template == 'urgent_emails':
            # Schedule immediately
            task_id = agent.schedule_email_summary(account_id, now + timedelta(minutes=1), 
                                                 "is:unread is:important", 10)
            flash('Urgent email summary scheduled for immediate execution', 'success')
            
        else:
            flash('Unknown task template', 'error')
            
    except Exception as e:
        flash(f'Error scheduling task: {str(e)}', 'error')
    
    return redirect(url_for('quick_tasks'))

@app.route('/agent_control')
def agent_control():
    """Agent control panel"""
    global agent_running
    
    return render_template('agent_control.html', 
                         agent_running=agent_running,
                         accounts_count=len(agent.get_accounts_status()),
                         pending_tasks=len(agent.task_manager.get_pending_tasks()))

@app.route('/start_agent', methods=['POST'])
def start_agent():
    """Start the autonomous agent"""
    global agent_thread, agent_running
    
    if not agent_running:
        agent_running = True
        agent_thread = threading.Thread(target=run_agent_loop, daemon=True)
        agent_thread.start()
        flash('Autonomous agent started!', 'success')
    else:
        flash('Agent is already running', 'info')
    
    return redirect(url_for('agent_control'))

@app.route('/stop_agent', methods=['POST'])
def stop_agent():
    """Stop the autonomous agent"""
    global agent_running
    
    if agent_running:
        agent_running = False
        agent.stop_autonomous_mode()
        flash('Autonomous agent stopped!', 'success')
    else:
        flash('Agent is not running', 'info')
    
    return redirect(url_for('agent_control'))

@app.route('/execute_pending', methods=['POST'])
def execute_pending():
    """Manually execute pending tasks"""
    try:
        agent.execute_pending_tasks()
        flash('Pending tasks executed!', 'success')
    except Exception as e:
        flash(f'Error executing tasks: {str(e)}', 'error')
    
    return redirect(url_for('agent_control'))

@app.route('/api/tasks')
def api_tasks():
    """API endpoint for tasks"""
    account_id = request.args.get('account_id')
    tasks = agent.get_task_history(account_id)
    return jsonify(tasks)

@app.route('/api/accounts')
def api_accounts():
    """API endpoint for accounts"""
    accounts = agent.get_accounts_status()
    return jsonify(accounts)

@app.route('/api/agent_status')
def api_agent_status():
    """API endpoint for agent status"""
    global agent_running
    
    return jsonify({
        'running': agent_running,
        'accounts_count': len(agent.get_accounts_status()),
        'pending_tasks': len(agent.task_manager.get_pending_tasks()),
        'total_tasks': len(agent.get_task_history())
    })

def run_agent_loop():
    """Run the autonomous agent in a loop"""
    global agent_running
    
    logger.info("Autonomous agent loop started")
    
    while agent_running:
        try:
            agent.execute_pending_tasks()
            time.sleep(60)  # Check every minute
        except Exception as e:
            logger.error(f"Error in agent loop: {e}")
            time.sleep(60)
    
    logger.info("Autonomous agent loop stopped")

def create_templates_directory():
    """Create templates directory and basic HTML files"""
    import os
    
    templates_dir = "templates"
    if not os.path.exists(templates_dir):
        os.makedirs(templates_dir)
    
    # Base template
    base_template = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Autonomous Agent Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container">
            <a class="navbar-brand" href="{{ url_for('index') }}">
                <i class="fas fa-robot"></i> Autonomous Agent
            </a>
            <div class="navbar-nav">
                <a class="nav-link" href="{{ url_for('index') }}">Dashboard</a>
                <a class="nav-link" href="{{ url_for('accounts') }}">Accounts</a>
                <a class="nav-link" href="{{ url_for('tasks') }}">Tasks</a>
                <a class="nav-link" href="{{ url_for('quick_tasks') }}">Quick Tasks</a>
                <a class="nav-link" href="{{ url_for('agent_control') }}">Control</a>
            </div>
        </div>
    </nav>

    <div class="container mt-4">
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category == 'error' else category }} alert-dismissible fade show">
                        {{ message }}
                        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                    </div>
                {% endfor %}
            {% endif %}
        {% endwith %}

        {% block content %}{% endblock %}
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    {% block scripts %}{% endblock %}
</body>
</html>'''
    
    with open(os.path.join(templates_dir, 'base.html'), 'w') as f:
        f.write(base_template)
    
    # Dashboard template
    dashboard_template = '''{% extends "base.html" %}

{% block content %}
<div class="row">
    <div class="col-md-8">
        <h2>Dashboard</h2>
        
        <div class="row mb-4">
            <div class="col-md-4">
                <div class="card text-center">
                    <div class="card-body">
                        <h5 class="card-title">{{ accounts|length }}</h5>
                        <p class="card-text">Connected Accounts</p>
                    </div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="card text-center">
                    <div class="card-body">
                        <h5 class="card-title">{{ recent_tasks|length }}</h5>
                        <p class="card-text">Recent Tasks</p>
                    </div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="card text-center">
                    <div class="card-body">
                        <h5 class="card-title" id="agent-status">Loading...</h5>
                        <p class="card-text">Agent Status</p>
                    </div>
                </div>
            </div>
        </div>

        <h3>Recent Tasks</h3>
        {% if recent_tasks %}
            <div class="table-responsive">
                <table class="table table-striped">
                    <thead>
                        <tr>
                            <th>Title</th>
                            <th>Type</th>
                            <th>Status</th>
                            <th>Scheduled</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for task in recent_tasks %}
                        <tr>
                            <td>{{ task.title }}</td>
                            <td>{{ task.type }}</td>
                            <td>
                                <span class="badge bg-{{ 'success' if task.status == 'completed' else 'warning' }}">
                                    {{ task.status }}
                                </span>
                            </td>
                            <td>{{ task.scheduled_time }}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        {% else %}
            <p class="text-muted">No recent tasks found.</p>
        {% endif %}
    </div>
    
    <div class="col-md-4">
        <h3>Quick Actions</h3>
        <div class="d-grid gap-2">
            <a href="{{ url_for('add_account') }}" class="btn btn-primary">
                <i class="fas fa-plus"></i> Add Account
            </a>
            <a href="{{ url_for('schedule_task') }}" class="btn btn-success">
                <i class="fas fa-calendar-plus"></i> Schedule Task
            </a>
            <a href="{{ url_for('quick_tasks') }}" class="btn btn-info">
                <i class="fas fa-bolt"></i> Quick Tasks
            </a>
            <a href="{{ url_for('agent_control') }}" class="btn btn-warning">
                <i class="fas fa-cog"></i> Agent Control
            </a>
        </div>
        
        <h4 class="mt-4">Connected Accounts</h4>
        {% for account in accounts %}
            <div class="card mb-2">
                <div class="card-body py-2">
                    <h6 class="card-title mb-1">{{ account.display_name }}</h6>
                    <small class="text-muted">{{ account.email }}</small>
                    <span class="badge bg-{{ 'success' if account.is_authenticated else 'danger' }} float-end">
                        {{ 'Connected' if account.is_authenticated else 'Disconnected' }}
                    </span>
                </div>
            </div>
        {% endfor %}
    </div>
</div>

<script>
// Update agent status
fetch('/api/agent_status')
    .then(response => response.json())
    .then(data => {
        document.getElementById('agent-status').textContent = data.running ? 'Running' : 'Stopped';
    });
</script>
{% endblock %}'''
    
    with open(os.path.join(templates_dir, 'dashboard.html'), 'w') as f:
        f.write(dashboard_template)

    # Simple form templates
    add_account_template = '''{% extends "base.html" %}

{% block content %}
<h2>Add New Account</h2>

<form method="POST">
    <div class="mb-3">
        <label for="email" class="form-label">Email Address</label>
        <input type="email" class="form-control" id="email" name="email" required>
    </div>
    <div class="mb-3">
        <label for="display_name" class="form-label">Display Name</label>
        <input type="text" class="form-control" id="display_name" name="display_name" required>
    </div>
    <button type="submit" class="btn btn-primary">Add Account</button>
    <a href="{{ url_for('accounts') }}" class="btn btn-secondary">Cancel</a>
</form>
{% endblock %}'''
    
    with open(os.path.join(templates_dir, 'add_account.html'), 'w') as f:
        f.write(add_account_template)

if __name__ == '__main__':
    # Create briefings directory if it doesn't exist
    if not os.path.exists('briefings'):
        os.makedirs('briefings')
    
    # Create templates
    create_templates_directory()
    
    logger.info("Starting Enhanced Autonomous Agent Flask App")
    app.run(host='0.0.0.0', port=8080, debug=True)
