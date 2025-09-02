#!/usr/bin/env python3
"""
Google Cloud credentials validator.
This script helps validate your credentials.json file.
"""

import json
import os

def validate_credentials():
    """Validate the credentials.json file"""
    print("🔍 Validating Google Cloud credentials...")
    
    if not os.path.exists('credentials.json'):
        print("❌ credentials.json file not found!")
        print("\nPlease:")
        print("1. Go to https://console.cloud.google.com/apis/credentials")
        print("2. Create OAuth 2.0 Client ID (Desktop application)")
        print("3. Download the JSON file")
        print("4. Save it as 'credentials.json' in this directory")
        return False
    
    try:
        with open('credentials.json', 'r') as f:
            creds = json.load(f)
        
        # Check if it's the right format
        if 'installed' in creds:
            client_info = creds['installed']
            print("✅ Valid OAuth 2.0 credentials found!")
            print(f"   Client ID: {client_info.get('client_id', 'Unknown')[:20]}...")
            print(f"   Project ID: {client_info.get('project_id', 'Unknown')}")
            
            # Check required fields
            required_fields = ['client_id', 'client_secret', 'auth_uri', 'token_uri']
            missing_fields = [field for field in required_fields if field not in client_info]
            
            if missing_fields:
                print(f"⚠️  Missing fields: {', '.join(missing_fields)}")
                return False
            
            print("✅ All required fields present")
            return True
            
        elif 'web' in creds:
            print("❌ This appears to be a web application credential.")
            print("   Please create a 'Desktop application' credential instead.")
            return False
        else:
            print("❌ Unrecognized credential format.")
            return False
            
    except json.JSONDecodeError:
        print("❌ Invalid JSON format in credentials.json")
        return False
    except Exception as e:
        print(f"❌ Error reading credentials: {e}")
        return False

def check_env_file():
    """Check .env file configuration"""
    print("\n🔍 Checking environment configuration...")
    
    if not os.path.exists('.env'):
        print("❌ .env file not found!")
        print("Please create .env file with:")
        print("GEMINI_API_KEY=your_api_key_here")
        print("USER_EMAIL=your_email@gmail.com")
        return False
    
    with open('.env', 'r') as f:
        content = f.read()
    
    # Check for required variables
    has_gemini_key = 'GEMINI_API_KEY=' in content and 'your_gemini_api_key_here' not in content
    has_user_email = 'USER_EMAIL=' in content and 'your_email_address@gmail.com' not in content
    
    if has_gemini_key:
        print("✅ GEMINI_API_KEY found")
    else:
        print("❌ GEMINI_API_KEY missing or not configured")
        print("   Get your API key from: https://makersuite.google.com/app/apikey")
    
    if has_user_email:
        print("✅ USER_EMAIL found")
    else:
        print("❌ USER_EMAIL missing or not configured")
    
    return has_gemini_key and has_user_email

def main():
    print("🤖 Google Cloud Credentials Validator")
    print("=" * 50)
    
    creds_valid = validate_credentials()
    env_valid = check_env_file()
    
    print("\n" + "=" * 50)
    
    if creds_valid and env_valid:
        print("🎉 All configurations are valid!")
        print("You can now run: python main.py")
    else:
        print("❌ Please fix the issues above before proceeding.")
        
        if not creds_valid:
            print("\n📋 To get credentials.json:")
            print("1. Visit: https://console.cloud.google.com/apis/credentials")
            print("2. Create OAuth 2.0 Client ID (Desktop application)")
            print("3. Download JSON and save as credentials.json")
        
        if not env_valid:
            print("\n📋 To configure .env:")
            print("1. Get Gemini API key: https://makersuite.google.com/app/apikey")
            print("2. Edit .env file with your actual values")

if __name__ == "__main__":
    main()
