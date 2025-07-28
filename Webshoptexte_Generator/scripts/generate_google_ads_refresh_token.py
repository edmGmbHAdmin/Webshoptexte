#!/usr/bin/env python3
"""
Generate Google Ads API Refresh Token

This script helps generate the OAuth2 refresh token needed for Google Ads API authentication.
Run this script once to get your refresh token, then add it to your google-ads.yaml config.
"""

import sys
import os
import json
import argparse
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from google_auth_oauthlib.flow import Flow
    from google.auth.transport.requests import Request
except ImportError:
    print("Error: Required packages not installed.")
    print("Please install: pip install google-auth-oauthlib google-auth")
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Generate OAuth2 refresh token for Google Ads API"
    )
    parser.add_argument(
        "--client-secrets",
        required=True,
        help="Path to client secrets JSON file from Google Cloud Console"
    )
    parser.add_argument(
        "--scopes",
        nargs="+",
        default=["https://www.googleapis.com/auth/adwords"],
        help="OAuth scopes (default: adwords)"
    )
    
    args = parser.parse_args()
    
    # Validate client secrets file
    if not os.path.exists(args.client_secrets):
        print(f"Error: Client secrets file not found: {args.client_secrets}")
        sys.exit(1)
    
    print("Google Ads API OAuth2 Setup")
    print("=" * 50)
    print()
    
    # Load client secrets
    with open(args.client_secrets, 'r') as f:
        client_config = json.load(f)
    
    # Determine the client type
    if "installed" in client_config:
        app_config = client_config["installed"]
        redirect_uri = "urn:ietf:wg:oauth:2.0:oob"
    elif "web" in client_config:
        app_config = client_config["web"]
        redirect_uri = "http://localhost:8080"
        print("Note: Web application credentials detected.")
        print("Make sure http://localhost:8080 is in your authorized redirect URIs.")
    else:
        print("Error: Invalid client secrets format")
        sys.exit(1)
    
    # Create flow
    flow = Flow.from_client_config(
        {"installed": app_config} if "installed" in client_config else {"web": app_config},
        scopes=args.scopes
    )
    flow.redirect_uri = redirect_uri
    
    # Get authorization URL
    auth_url, _ = flow.authorization_url(
        prompt="consent",
        access_type="offline"
    )
    
    print("1. Open this URL in your browser:")
    print()
    print(auth_url)
    print()
    print("2. Grant access to your Google Ads account")
    print()
    print("3. Copy the authorization code")
    print()
    
    # Get authorization code from user
    code = input("Enter the authorization code: ").strip()
    
    if not code:
        print("Error: No authorization code provided")
        sys.exit(1)
    
    try:
        # Exchange code for tokens
        flow.fetch_token(code=code)
        credentials = flow.credentials
        
        print()
        print("Success! Here are your tokens:")
        print("=" * 50)
        print()
        print(f"Refresh Token: {credentials.refresh_token}")
        print()
        print(f"Access Token: {credentials.token}")
        print(f"Token Expiry: {credentials.expiry}")
        print()
        
        # Generate config snippet
        print("Add this to your google-ads.yaml:")
        print("=" * 50)
        print(f"""
developer_token: YOUR_DEVELOPER_TOKEN_HERE
client_id: {app_config.get('client_id')}
client_secret: {app_config.get('client_secret')}
refresh_token: {credentials.refresh_token}
login_customer_id: YOUR_LOGIN_CUSTOMER_ID_HERE
""")
        
        # Save tokens to file
        save_tokens = input("\nSave tokens to file? (y/n): ").lower()
        if save_tokens == 'y':
            output_file = "google_ads_tokens.json"
            with open(output_file, 'w') as f:
                json.dump({
                    'refresh_token': credentials.refresh_token,
                    'client_id': app_config.get('client_id'),
                    'client_secret': app_config.get('client_secret'),
                    'token': credentials.token,
                    'expiry': credentials.expiry.isoformat() if credentials.expiry else None
                }, f, indent=2)
            print(f"\nTokens saved to: {output_file}")
            print("Remember to keep this file secure and add it to .gitignore!")
        
    except Exception as e:
        print(f"\nError exchanging authorization code: {str(e)}")
        print("\nCommon issues:")
        print("- Authorization code already used")
        print("- Code expired (use within 10 minutes)")
        print("- Incorrect redirect URI configuration")
        sys.exit(1)
    
    print("\nNext steps:")
    print("1. Get a developer token from Google Ads API Center")
    print("2. Update your google-ads.yaml with all credentials")
    print("3. Test the connection with the example scripts")
    print()
    print("For more information, see:")
    print("https://developers.google.com/google-ads/api/docs/oauth/overview")


if __name__ == "__main__":
    main()