import os
import logging
from flask import Flask, request, redirect, url_for, session, render_template_string
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from google_services import GoogleServices
from agent import MeetingPrepAgent
from dotenv import load_dotenv
import atexit

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.urandom(24)

# Initialize services
google_services = GoogleServices()
agent = MeetingPrepAgent(google_services)

# Initialize scheduler
scheduler = BackgroundScheduler()

# HTML template for the authorization page
AUTH_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Meeting Prep Agent - Authorization</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 600px; margin: 50px auto; padding: 20px; }
        .container { text-align: center; }
        .btn { background-color: #4285f4; color: white; padding: 15px 30px; 
               text-decoration: none; border-radius: 5px; display: inline-block; margin: 10px; }
        .status { padding: 20px; margin: 20px 0; border-radius: 5px; }
        .success { background-color: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .info { background-color: #d1ecf1; color: #0c5460; border: 1px solid #bee5eb; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🤖 Autonomous Meeting Prep Agent</h1>
        {% if authorized %}
            <div class="status success">
                <h2>✅ Successfully Authorized!</h2>
                <p>Your Google account has been connected successfully.</p>
                <p>The agent is now running and will check for upcoming meetings every hour.</p>
            </div>
            <div class="status info">
                <h3>What happens next?</h3>
                <ul style="text-align: left;">
                    <li>The agent monitors your calendar for events in the next 24 hours</li>
                    <li>For each meeting, it analyzes recent emails with attendees</li>
                    <li>AI-generated briefings are saved to the <code>briefings/</code> folder</li>
                    <li>You'll receive email notifications when briefings are ready</li>
                </ul>
            </div>
        {% else %}
            <div class="status info">
                <h2>Authorization Required</h2>
                <p>To start using the Meeting Prep Agent, please authorize access to your Google Calendar and Gmail.</p>
                <a href="{{ auth_url }}" class="btn">🔐 Authorize with Google</a>
            </div>
        {% endif %}
    </div>
</body>
</html>
'''

@app.route('/')
def index():
    """Main page - handles authorization flow"""
    try:
        # Check if already authorized
        if google_services.is_authenticated():
            return render_template_string(AUTH_TEMPLATE, authorized=True)
        
        # Generate authorization URL
        auth_url = url_for('authorize')
        return render_template_string(AUTH_TEMPLATE, authorized=False, auth_url=auth_url)
    
    except Exception as e:
        logger.error(f"Error in index route: {e}")
        return f"Error: {e}", 500

@app.route('/authorize')
def authorize():
    """Initiate Google OAuth flow"""
    try:
        auth_url = google_services.get_authorization_url()
        return redirect(auth_url)
    except Exception as e:
        logger.error(f"Error in authorize route: {e}")
        return f"Authorization error: {e}", 500

@app.route('/callback')
def callback():
    """Handle OAuth callback"""
    try:
        # Get the authorization code from the callback
        code = request.args.get('code')
        if not code:
            return "Authorization failed: No code received", 400
        
        # Complete the OAuth flow
        google_services.handle_callback(code)
        
        # Start the scheduler after successful authentication
        start_agent_scheduler()
        
        # Redirect back to main page
        return redirect(url_for('index'))
    
    except Exception as e:
        logger.error(f"Error in callback route: {e}")
        return f"Callback error: {e}", 500

@app.route('/status')
def status():
    """Check agent status"""
    try:
        is_auth = google_services.is_authenticated()
        is_running = scheduler.running
        
        status_info = {
            "authenticated": is_auth,
            "scheduler_running": is_running,
            "next_run": None
        }
        
        if is_running:
            jobs = scheduler.get_jobs()
            if jobs:
                status_info["next_run"] = jobs[0].next_run_time.isoformat() if jobs[0].next_run_time else None
        
        return status_info
    
    except Exception as e:
        logger.error(f"Error in status route: {e}")
        return {"error": str(e)}, 500

def start_agent_scheduler():
    """Start the background scheduler for the agent"""
    try:
        if not scheduler.running:
            # Add the agent job to run every hour
            scheduler.add_job(
                func=agent.check_calendar_and_prepare_briefings,
                trigger=IntervalTrigger(hours=1),
                id='meeting_prep_agent',
                name='Meeting Prep Agent - Check Calendar',
                replace_existing=True
            )
            
            scheduler.start()
            logger.info("Meeting Prep Agent scheduler started - running every hour")
            
            # Run once immediately after authentication
            try:
                agent.check_calendar_and_prepare_briefings()
            except Exception as e:
                logger.warning(f"Initial agent run failed: {e}")
        
    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}")

def stop_scheduler():
    """Stop the scheduler on app shutdown"""
    try:
        if scheduler.running:
            scheduler.shutdown()
            logger.info("Scheduler stopped")
    except Exception as e:
        logger.error(f"Error stopping scheduler: {e}")

# Register shutdown handler
atexit.register(stop_scheduler)

def create_briefings_directory():
    """Create the briefings directory if it doesn't exist"""
    briefings_dir = "briefings"
    if not os.path.exists(briefings_dir):
        os.makedirs(briefings_dir)
        logger.info(f"Created {briefings_dir} directory")

if __name__ == '__main__':
    try:
        # Create necessary directories
        create_briefings_directory()
        
        logger.info("Starting Autonomous Meeting Prep Agent...")
        
        # Check if already authenticated
        if google_services.is_authenticated():
            logger.info("Already authenticated - starting scheduler")
            start_agent_scheduler()
        else:
            logger.info("Authentication required - visit http://localhost:8080 to authorize")
        
        # Start Flask app
        app.run(host='localhost', port=8080, debug=False)
        
    except KeyboardInterrupt:
        logger.info("Application stopped by user")
    except Exception as e:
        logger.error(f"Application startup error: {e}")
    finally:
        stop_scheduler()
