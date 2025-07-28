# Google Keyword Planner API Configuration Requirements

## Overview

This document outlines the detailed configuration requirements for integrating the Google Keyword Planner API into the Webshoptexte Generator system. It covers authentication, permissions, rate limits, and German market-specific configurations.

## Google Ads API Credentials Setup

### Required Credentials

1. **Developer Token**
   - Production token from Google Ads API Center
   - Test token for development: `TEST_DEVELOPER_TOKEN`
   - Must be approved for production use

2. **OAuth 2.0 Credentials**
   - Client ID
   - Client Secret
   - Refresh Token
   - Access Token (generated from refresh token)

3. **Account Identifiers**
   - Customer ID (Google Ads account ID)
   - Login Customer ID (for MCC accounts)

### Credential Storage

```yaml
# config/google_ads/google-ads.yaml
developer_token: ${GOOGLE_ADS_DEVELOPER_TOKEN}
client_id: ${GOOGLE_ADS_CLIENT_ID}
client_secret: ${GOOGLE_ADS_CLIENT_SECRET}
refresh_token: ${GOOGLE_ADS_REFRESH_TOKEN}
login_customer_id: ${GOOGLE_ADS_LOGIN_CUSTOMER_ID}

# Optional settings
use_proto_plus: True
http_proxy: null
logging:
  version: 1
  disable_existing_loggers: False
  formatters:
    default:
      format: '[%(asctime)s - %(levelname)s] %(message)s'
  handlers:
    default:
      class: logging.StreamHandler
      formatter: default
  loggers:
    google.ads.googleads.client:
      handlers: [default]
      level: INFO
```

## Authentication Flow (OAuth2)

### Initial Setup Flow

1. **Generate Authorization URL**
```python
from google_auth_oauthlib.flow import Flow

flow = Flow.from_client_config(
    client_config={
        "installed": {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    },
    scopes=["https://www.googleapis.com/auth/adwords"]
)

flow.redirect_uri = "urn:ietf:wg:oauth:2.0:oob"
auth_url, _ = flow.authorization_url(prompt="consent")
```

2. **Exchange Authorization Code for Tokens**
```python
flow.fetch_token(code=authorization_code)
credentials = flow.credentials
refresh_token = credentials.refresh_token
```

### Token Management

```python
# src/integrations/google_keyword_planner/auth_manager.py
class AuthManager:
    """Manages OAuth2 authentication for Google Ads API"""
    
    def __init__(self, config_path: str):
        self.config_path = config_path
        self._client = None
        self._token_expiry = None
    
    def get_authenticated_client(self):
        """Returns authenticated Google Ads client with automatic token refresh"""
        if self._client and not self._is_token_expired():
            return self._client
        
        self._client = GoogleAdsClient.load_from_storage(self.config_path)
        self._update_token_expiry()
        return self._client
    
    def _is_token_expired(self):
        """Check if current token is expired"""
        if not self._token_expiry:
            return True
        return datetime.now() >= self._token_expiry - timedelta(minutes=5)
```

## Required Permissions and Scopes

### OAuth 2.0 Scopes

| Scope | Purpose | Required |
|-------|---------|----------|
| `https://www.googleapis.com/auth/adwords` | Full Google Ads API access | Yes |

### API Service Permissions

| Service | Operations | Purpose |
|---------|------------|---------|
| `KeywordPlanIdeaService` | GenerateKeywordIdeas | Get keyword suggestions |
| `KeywordPlanService` | Create, Get, Mutate | Manage keyword plans |
| `GeoTargetConstantService` | Get | Location targeting |
| `LanguageConstantService` | Get | Language targeting |
| `ReachPlanService` | ListPlannableLocations | Audience reach data |

### Account Level Permissions

- **Minimum Required**: Standard Access (Read-only)
- **Recommended**: Standard Access (Read/Write) for saving keyword plans
- **Not Required**: Admin access or billing permissions

## API Quotas and Rate Limits

### Operation Limits

| Quota Type | Limit | Reset Period | Notes |
|------------|-------|--------------|-------|
| Daily Operations | 15,000 | 24 hours | Includes all API calls |
| Operations per Second | 1,000 | Per second | Burst capacity available |
| Mutate Operations | 5,000 | 24 hours | Create/Update/Delete |
| Keyword Ideas per Request | 10,000 | Per request | Recommended: 1,000 |

### Rate Limiting Strategy

```python
# src/integrations/google_keyword_planner/rate_limiter.py
import time
from functools import wraps
from typing import Callable

class RateLimiter:
    """Implements exponential backoff and rate limiting"""
    
    def __init__(self, max_retries: int = 5, base_delay: float = 5.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = 60.0
    
    def with_retry(self, func: Callable) -> Callable:
        """Decorator for API calls with automatic retry"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(self.max_retries):
                try:
                    return func(*args, **kwargs)
                except GoogleAdsException as e:
                    last_exception = e
                    
                    if self._is_rate_limit_error(e):
                        delay = min(
                            self.base_delay * (2 ** attempt),
                            self.max_delay
                        )
                        time.sleep(delay)
                    else:
                        raise
            
            raise last_exception
        
        return wrapper
    
    def _is_rate_limit_error(self, exception: GoogleAdsException) -> bool:
        """Check if error is rate limit related"""
        rate_limit_errors = [
            "RATE_EXCEEDED",
            "RESOURCE_EXHAUSTED",
            "QUOTA_ERROR"
        ]
        
        for error in exception.failure.errors:
            if any(err in error.error_code.name for err in rate_limit_errors):
                return True
        return False
```

### Quota Monitoring

```python
# src/integrations/google_keyword_planner/quota_monitor.py
class QuotaMonitor:
    """Monitors and tracks API quota usage"""
    
    def __init__(self, redis_client):
        self.redis = redis_client
        self.quota_key_prefix = "google_ads_quota:"
    
    def track_operation(self, operation_type: str, count: int = 1):
        """Track API operation for quota monitoring"""
        daily_key = f"{self.quota_key_prefix}daily:{date.today()}"
        hourly_key = f"{self.quota_key_prefix}hourly:{datetime.now().hour}"
        
        # Increment counters
        self.redis.hincrby(daily_key, operation_type, count)
        self.redis.hincrby(hourly_key, operation_type, count)
        
        # Set expiration
        self.redis.expire(daily_key, 86400)  # 24 hours
        self.redis.expire(hourly_key, 3600)   # 1 hour
    
    def get_usage_stats(self) -> dict:
        """Get current quota usage statistics"""
        daily_key = f"{self.quota_key_prefix}daily:{date.today()}"
        stats = self.redis.hgetall(daily_key)
        
        return {
            "daily_operations": sum(int(v) for v in stats.values()),
            "remaining_quota": 15000 - sum(int(v) for v in stats.values()),
            "operations_by_type": stats
        }
```

## German Market-Specific Configuration

### Language and Location Settings

```python
# config/markets/germany.yaml
market_config:
  language:
    code: "de"
    name: "German"
    id: 1001  # Google Ads language constant
  
  locations:
    - name: "Germany"
      id: 2276
      type: "COUNTRY"
    - name: "Austria"
      id: 2040
      type: "COUNTRY"
    - name: "Switzerland"
      id: 2756
      type: "COUNTRY"
  
  currency: "EUR"
  
  keyword_settings:
    include_adult_keywords: false
    keyword_plan_network: "GOOGLE_SEARCH_AND_PARTNERS"
    
  targeting:
    # Major German cities for regional targeting
    cities:
      - {name: "Berlin", id: 1003854}
      - {name: "Hamburg", id: 1003857}
      - {name: "Munich", id: 1003858}
      - {name: "Cologne", id: 1003862}
      - {name: "Frankfurt", id: 1003856}
```

### German-Specific Keyword Processing

```python
# src/integrations/google_keyword_planner/german_processor.py
class GermanKeywordProcessor:
    """Handles German-specific keyword processing"""
    
    def __init__(self):
        self.umlaut_mappings = {
            'ä': 'ae',
            'ö': 'oe',
            'ü': 'ue',
            'Ä': 'Ae',
            'Ö': 'Oe',
            'Ü': 'Ue',
            'ß': 'ss'
        }
    
    def generate_variations(self, keyword: str) -> List[str]:
        """Generate German keyword variations"""
        variations = [keyword]
        
        # Add umlaut variations
        umlaut_variant = self._replace_umlauts(keyword)
        if umlaut_variant != keyword:
            variations.append(umlaut_variant)
        
        # Add compound word variations
        if self._is_compound_word(keyword):
            variations.extend(self._split_compound_word(keyword))
        
        # Add common German keyword patterns
        variations.extend(self._add_german_patterns(keyword))
        
        return list(set(variations))
```

## Error Handling Configuration

### Error Types and Handling

```python
# src/integrations/google_keyword_planner/error_config.py
ERROR_HANDLING_CONFIG = {
    "retry_errors": [
        "INTERNAL_ERROR",
        "TRANSIENT_ERROR",
        "RATE_EXCEEDED",
        "RESOURCE_EXHAUSTED"
    ],
    
    "fatal_errors": [
        "AUTHENTICATION_ERROR",
        "AUTHORIZATION_ERROR",
        "DEVELOPER_TOKEN_NOT_APPROVED",
        "CUSTOMER_NOT_FOUND"
    ],
    
    "error_messages": {
        "AUTHENTICATION_ERROR": "Invalid credentials. Please check your google-ads.yaml configuration.",
        "RATE_EXCEEDED": "API rate limit exceeded. Implementing exponential backoff.",
        "INVALID_CUSTOMER_ID": "Customer ID format should be XXX-XXX-XXXX",
        "KEYWORD_PLAN_ERROR": "Error accessing Keyword Planner. Ensure account has proper access."
    }
}
```

## Security Configuration

### Credential Security

1. **Environment Variables**
   - Never commit credentials to version control
   - Use `.env` files for local development
   - Use secure vaults for production

2. **Encryption**
   ```python
   # src/integrations/google_keyword_planner/security.py
   from cryptography.fernet import Fernet
   
   class CredentialManager:
       """Manages encrypted credential storage"""
       
       def __init__(self, key: bytes):
           self.cipher = Fernet(key)
       
       def encrypt_credentials(self, credentials: dict) -> bytes:
           """Encrypt sensitive credentials"""
           json_creds = json.dumps(credentials)
           return self.cipher.encrypt(json_creds.encode())
       
       def decrypt_credentials(self, encrypted: bytes) -> dict:
           """Decrypt credentials for use"""
           decrypted = self.cipher.decrypt(encrypted)
           return json.loads(decrypted.decode())
   ```

3. **Access Control**
   - Implement role-based access
   - Log all API access
   - Monitor for unusual activity

## Monitoring and Logging Configuration

### Logging Setup

```python
# config/logging/google_ads_logging.yaml
version: 1
disable_existing_loggers: false

formatters:
  detailed:
    format: '[%(asctime)s] %(name)s - %(levelname)s - %(message)s'
    datefmt: '%Y-%m-%d %H:%M:%S'
  
  json:
    class: pythonjsonlogger.jsonlogger.JsonFormatter
    format: '%(asctime)s %(name)s %(levelname)s %(message)s'

handlers:
  console:
    class: logging.StreamHandler
    level: INFO
    formatter: detailed
    stream: ext://sys.stdout
  
  file:
    class: logging.handlers.RotatingFileHandler
    level: DEBUG
    formatter: json
    filename: logs/google_ads_api.log
    maxBytes: 10485760  # 10MB
    backupCount: 5
  
  error_file:
    class: logging.handlers.RotatingFileHandler
    level: ERROR
    formatter: detailed
    filename: logs/google_ads_errors.log
    maxBytes: 10485760
    backupCount: 5

loggers:
  google.ads.googleads.client:
    level: INFO
    handlers: [console, file]
    propagate: false
  
  webshoptexte.keyword_planner:
    level: DEBUG
    handlers: [console, file, error_file]
    propagate: false

root:
  level: INFO
  handlers: [console]
```

## Performance Configuration

### Caching Configuration

```python
# config/cache/redis_config.yaml
redis:
  host: ${REDIS_HOST:localhost}
  port: ${REDIS_PORT:6379}
  db: ${REDIS_DB:0}
  password: ${REDIS_PASSWORD:}
  
  pools:
    keyword_cache:
      max_connections: 50
      socket_timeout: 5
      socket_connect_timeout: 5
      
  ttl:
    keyword_data: 604800  # 7 days
    search_volume: 2592000  # 30 days
    api_responses: 3600  # 1 hour
```

### Connection Pooling

```python
# src/integrations/google_keyword_planner/connection_pool.py
class GoogleAdsConnectionPool:
    """Manages connection pooling for Google Ads API clients"""
    
    def __init__(self, config_path: str, pool_size: int = 10):
        self.config_path = config_path
        self.pool_size = pool_size
        self._pool = Queue(maxsize=pool_size)
        self._initialize_pool()
    
    def _initialize_pool(self):
        """Initialize connection pool with clients"""
        for _ in range(self.pool_size):
            client = GoogleAdsClient.load_from_storage(self.config_path)
            self._pool.put(client)
    
    @contextmanager
    def get_client(self):
        """Get client from pool with automatic return"""
        client = self._pool.get()
        try:
            yield client
        finally:
            self._pool.put(client)
```

## Cost Management Configuration

### Budget Tracking

```python
# config/budget/api_budget.yaml
budget_config:
  monthly_limit_usd: 500
  daily_limit_usd: 20
  
  cost_per_operation:
    keyword_ideas: 0.01
    keyword_plan_create: 0.02
    keyword_plan_get: 0.005
  
  alerts:
    - threshold: 0.5  # 50% of budget
      action: "email_notification"
    - threshold: 0.8  # 80% of budget
      action: "email_warning"
    - threshold: 0.95  # 95% of budget
      action: "throttle_requests"
    - threshold: 1.0  # 100% of budget
      action: "block_requests"
```

## Next Steps

1. Generate OAuth2 refresh token
2. Configure google-ads.yaml with credentials
3. Set up monitoring dashboards
4. Implement caching layer
5. Create integration tests
6. Document cost tracking procedures