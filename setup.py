#!/usr/bin/env python3
"""
Setup script for the Autonomous Meeting Prep Agent.
This script helps users configure their environment and validate their setup.
"""

import os
import sys
import json
from pathlib import Path

def check_python_version():
    """Check if Python version is 3.10+"""
    if sys.version_info < (3, 10):
        print("❌ Python 3.10+ is required")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version.split()[0]}")
    return True

def check_credentials_file():
    """Check if credentials.json exists"""
    if os.path.exists('credentials.json'):
        try:
            with open('credentials.json', 'r') as f:
                creds = json.load(f)
                if 'installed' in creds or 'web' in creds:
                    print("✅ credentials.json found and appears valid")
                    return True
                else:
                    print("❌ credentials.json found but format appears invalid")
                    return False
        except json.JSONDecodeError:
            print("❌ credentials.json found but contains invalid JSON")
            return False
    else:
        print("❌ credentials.json not found")
        print("Please download from Google Cloud Console:")
        print("1. Go to https://console.cloud.google.com/")
        print("2. Create/select project")
        print("3. Enable Gmail & Calendar APIs")
        print("4. Create OAuth 2.0 credentials")
        print("5. Download as credentials.json")
        return False

def check_env_file():
    """Check if .env file exists and has required variables"""
    if os.path.exists('.env'):
        with open('.env', 'r') as f:
            content = f.read()
            
        has_gemini_key = 'GEMINI_API_KEY=' in content
        has_user_email = 'USER_EMAIL=' in content
        
        if has_gemini_key and has_user_email:
            print("✅ .env file found with required variables")
            return True
        else:
            missing = []
            if not has_gemini_key:
                missing.append("GEMINI_API_KEY")
            if not has_user_email:
                missing.append("USER_EMAIL")
            print(f"❌ .env file missing: {', '.join(missing)}")
            return False
    else:
        print("❌ .env file not found")
        print("Please create .env file with:")
        print("GEMINI_API_KEY=your_api_key_here")
        print("USER_EMAIL=your_email@gmail.com")
        return False

def check_briefings_directory():
    """Check if briefings directory exists"""
    if os.path.exists('briefings'):
        print("✅ briefings directory exists")
        return True
    else:
        print("📁 Creating briefings directory...")
        os.makedirs('briefings')
        print("✅ briefings directory created")
        return True

def check_dependencies():
    """Check if required packages are installed"""
    required_packages = [
        'flask',
        'google-api-python-client',
        'google-auth-oauthlib',
        'google-auth-httplib2',
        'apscheduler',
        'google-generativeai',
        'python-dotenv'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Missing packages: {', '.join(missing_packages)}")
        print("Run: pip install -r requirements.txt")
        return False
    else:
        print("✅ All required packages are installed")
        return True

def create_env_template():
    """Create a template .env file"""
    template = """# Autonomous Meeting Prep Agent Configuration

# Get your Gemini API key from: https://makersuite.google.com/app/apikey
GEMINI_API_KEY=your_gemini_api_key_here

# Your Gmail address (where notifications will be sent)
USER_EMAIL=your_email_address@gmail.com

# Optional: Set logging level (DEBUG, INFO, WARNING, ERROR)
LOG_LEVEL=INFO
"""
    
    with open('.env.template', 'w') as f:
        f.write(template)
    print("📝 Created .env.template file for reference")

def main():
    """Run the setup validation"""
    print("🤖 Autonomous Meeting Prep Agent - Setup Validation")
    print("=" * 60)
    
    checks = [
        check_python_version,
        check_dependencies,
        check_credentials_file,
        check_env_file,
        check_briefings_directory
    ]
    
    all_passed = True
    for check in checks:
        if not check():
            all_passed = False
        print()
    
    create_env_template()
    print()
    
    if all_passed:
        print("🎉 All checks passed! You're ready to run the agent.")
        print("Start with: python main.py")
    else:
        print("❌ Some checks failed. Please fix the issues above and run again.")
        print("For detailed setup instructions, see README.md")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()
