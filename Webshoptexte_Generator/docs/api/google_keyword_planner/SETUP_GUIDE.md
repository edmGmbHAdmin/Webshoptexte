# Google Keyword Planner API Setup Guide

## Overview

This guide provides comprehensive instructions for setting up and integrating the Google Keyword Planner API into the Webshoptexte Generator project. The Google Keyword Planner API is accessed through the Google Ads API, which provides programmatic access to keyword research data, search volumes, and competition metrics.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Google Ads Account Setup](#google-ads-account-setup)
3. [API Credentials Setup](#api-credentials-setup)
4. [Authentication Configuration](#authentication-configuration)
5. [Required Permissions and Scopes](#required-permissions-and-scopes)
6. [API Quotas and Rate Limits](#api-quotas-and-rate-limits)
7. [Development Environment Setup](#development-environment-setup)
8. [Configuration Files](#configuration-files)
9. [Testing the Setup](#testing-the-setup)
10. [Troubleshooting](#troubleshooting)

## Prerequisites

Before setting up the Google Keyword Planner API, ensure you have:

1. A Google account
2. A Google Ads account (can be created without running ads)
3. Python 3.8 or higher installed
4. Basic understanding of OAuth 2.0 authentication
5. Access to create Google Cloud Platform projects

## Google Ads Account Setup

### Step 1: Create a Google Ads Account

1. Visit [Google Ads](https://ads.google.com)
2. Click "Start now"
3. Choose "Create an account without a campaign"
4. Fill in your business information
5. Set your billing country and currency to Germany (EUR) for German market focus

### Step 2: Enable API Access

1. Sign in to your Google Ads account
2. Click the tools icon in the top right
3. Under "Setup," click "API Center"
4. If not already enabled, apply for API access
5. Note your Customer ID (format: XXX-XXX-XXXX)

## API Credentials Setup

### Step 1: Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Click "Create Project"
3. Name it: "webshoptexte-keyword-planner"
4. Note the Project ID

### Step 2: Enable Google Ads API

1. In the Cloud Console, go to "APIs & Services" > "Library"
2. Search for "Google Ads API"
3. Click on it and press "Enable"

### Step 3: Create OAuth 2.0 Credentials

1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth client ID"
3. If prompted, configure the OAuth consent screen:
   - Choose "External" user type
   - Fill in application name: "Webshoptexte Keyword Research"
   - Add your email as a test user
4. For Application type, choose "Desktop app"
5. Name it: "Webshoptexte Keyword Client"
6. Download the credentials JSON file
7. Rename it to `google-ads-credentials.json`

### Step 4: Generate Developer Token

1. In Google Ads, go to "Tools & Settings" > "API Center"
2. Click "Apply for access" if you haven't already
3. Once approved, you'll receive a developer token
4. For testing, you can use the test account with token: "TEST_DEVELOPER_TOKEN"

## Authentication Configuration

### OAuth 2.0 Flow

The Google Ads API uses OAuth 2.0 for authentication. The flow involves:

1. **Authorization**: User grants permission to access their Google Ads data
2. **Token Exchange**: Authorization code is exchanged for access and refresh tokens
3. **API Calls**: Access token is used to make API requests
4. **Token Refresh**: Refresh token is used to obtain new access tokens

### Setting Up Authentication

1. Store credentials securely in environment variables:
```bash
# .env file
GOOGLE_ADS_DEVELOPER_TOKEN=your_developer_token
GOOGLE_ADS_CLIENT_ID=your_client_id
GOOGLE_ADS_CLIENT_SECRET=your_client_secret
GOOGLE_ADS_REFRESH_TOKEN=your_refresh_token
GOOGLE_ADS_CUSTOMER_ID=your_customer_id
GOOGLE_ADS_LOGIN_CUSTOMER_ID=your_login_customer_id
```

2. Use the Google Ads API client library for authentication handling

## Required Permissions and Scopes

### OAuth 2.0 Scopes

The following scope is required for Keyword Planner access:
- `https://www.googleapis.com/auth/adwords`

### Account Permissions

Your Google Ads account needs:
- Read access to Keyword Planner
- No campaign management permissions required
- Test account access for development

### API Permissions

The service account or OAuth credentials need:
- `KeywordPlanService` access
- `KeywordPlanIdeaService` access
- `GeoTargetConstantService` access (for location targeting)
- `LanguageConstantService` access (for language targeting)

## API Quotas and Rate Limits

### Default Quotas

- **Daily Operations**: 15,000 operations per day
- **Operations per Second**: 1,000 operations
- **Mutate Operations**: 5,000 per day

### Rate Limiting Best Practices

1. **Implement Exponential Backoff**:
   - Initial retry delay: 5 seconds
   - Maximum retry delay: 60 seconds
   - Maximum retries: 5

2. **Batch Requests**:
   - Group up to 1,000 keywords per request
   - Use streaming for large datasets

3. **Caching Strategy**:
   - Cache keyword data for 7 days
   - Implement local database for historical data

### Monitoring Usage

```python
# Example quota monitoring
def check_quota_usage(client):
    """Monitor API quota usage"""
    # Implementation in google_keyword_client.py
    pass
```

## Development Environment Setup

### Install Required Packages

```bash
pip install google-ads
pip install python-dotenv
pip install pandas
pip install redis  # for caching
```

### Project Structure

```
Webshoptexte_Generator/
├── config/
│   └── google_ads/
│       ├── google-ads.yaml
│       └── google-ads-credentials.json
├── src/
│   └── integrations/
│       └── google_keyword_planner/
│           ├── __init__.py
│           ├── client.py
│           ├── keyword_research.py
│           ├── data_models.py
│           └── error_handling.py
└── tests/
    └── integration/
        └── test_keyword_planner.py
```

## Configuration Files

### google-ads.yaml

```yaml
# Google Ads API Configuration
developer_token: INSERT_DEVELOPER_TOKEN_HERE
client_id: INSERT_CLIENT_ID_HERE
client_secret: INSERT_CLIENT_SECRET_HERE
refresh_token: INSERT_REFRESH_TOKEN_HERE
login_customer_id: INSERT_LOGIN_CUSTOMER_ID_HERE
use_proto_plus: True
```

### Environment Variables

Create a `.env` file in the project root:

```bash
# Google Ads API Configuration
GOOGLE_ADS_CONFIG_PATH=./config/google_ads/google-ads.yaml
GOOGLE_ADS_CUSTOMER_ID=123-456-7890

# German Market Configuration
GOOGLE_ADS_LANGUAGE_CODE=de
GOOGLE_ADS_LOCATION_ID=2276  # Germany

# Caching Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
KEYWORD_CACHE_TTL=604800  # 7 days in seconds
```

## Testing the Setup

### 1. Verify Authentication

```python
from google.ads.googleads.client import GoogleAdsClient

def test_authentication():
    """Test Google Ads API authentication"""
    try:
        client = GoogleAdsClient.load_from_storage("./config/google_ads/google-ads.yaml")
        print("Authentication successful!")
        return client
    except Exception as e:
        print(f"Authentication failed: {e}")
        return None
```

### 2. Test Keyword Planner Access

```python
def test_keyword_planner_access(client, customer_id):
    """Test access to Keyword Planner service"""
    try:
        keyword_plan_idea_service = client.get_service("KeywordPlanIdeaService")
        print("Keyword Planner service accessible!")
        return True
    except Exception as e:
        print(f"Service access failed: {e}")
        return False
```

### 3. Run Integration Tests

```bash
python -m pytest tests/integration/test_keyword_planner.py -v
```

## Troubleshooting

### Common Issues and Solutions

1. **Authentication Errors**
   - Verify credentials in google-ads.yaml
   - Ensure refresh token is valid
   - Check developer token status

2. **Permission Denied**
   - Verify Google Ads account has API access
   - Check if using correct customer ID
   - Ensure OAuth scope includes adwords access

3. **Rate Limit Exceeded**
   - Implement exponential backoff
   - Reduce request frequency
   - Use batch operations

4. **Invalid Customer ID**
   - Format: XXX-XXX-XXXX (with hyphens)
   - Use login_customer_id for MCC accounts
   - Verify account is active

### Debug Mode

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
logging.getLogger('google.ads.googleads.client').setLevel(logging.INFO)
```

## Next Steps

1. Implement the Python client wrapper
2. Create keyword research functions
3. Set up data persistence layer
4. Implement caching strategy
5. Create monitoring dashboard
6. Document API usage costs

## Additional Resources

- [Google Ads API Documentation](https://developers.google.com/google-ads/api/docs/start)
- [Keyword Planner API Reference](https://developers.google.com/google-ads/api/docs/keyword-planning/overview)
- [OAuth 2.0 for Google APIs](https://developers.google.com/identity/protocols/oauth2)
- [Google Ads API Python Library](https://github.com/googleads/google-ads-python)