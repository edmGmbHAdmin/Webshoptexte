# Google Keyword Planner Integration

This package provides a comprehensive integration with the Google Ads API for accessing Keyword Planner functionality, specifically optimized for German market e-commerce keyword research.

## Features

- 🔍 **Keyword Research**: Generate keyword ideas from seed keywords or URLs
- 📊 **Search Volume Analysis**: Get detailed search volume data and trends
- 🇩🇪 **German Market Optimization**: Built-in support for German language variations and compound words
- 💰 **Competition Metrics**: Access CPC data and competition levels
- 🚀 **Performance Optimized**: Intelligent caching and rate limiting
- 📈 **Cost Management**: Budget tracking and quota monitoring
- 🛡️ **Error Handling**: Comprehensive error handling with retry logic

## Quick Start

### 1. Installation

```bash
# Install required packages
pip install google-ads
pip install python-dotenv
pip install redis
```

### 2. Setup Credentials

1. Create a Google Ads account (if you don't have one)
2. Get API access and developer token
3. Create OAuth2 credentials in Google Cloud Console
4. Generate refresh token:

```bash
python scripts/generate_google_ads_refresh_token.py --client-secrets path/to/client_secret.json
```

5. Configure `google-ads.yaml`:

```yaml
developer_token: YOUR_DEVELOPER_TOKEN
client_id: YOUR_CLIENT_ID
client_secret: YOUR_CLIENT_SECRET
refresh_token: YOUR_REFRESH_TOKEN
login_customer_id: YOUR_CUSTOMER_ID
```

### 3. Basic Usage

```python
from src.integrations.google_keyword_planner import (
    GoogleKeywordClient,
    KeywordResearcher
)

# Initialize client
client = GoogleKeywordClient(
    config_path="./config/google_ads/google-ads.yaml",
    customer_id="123-456-7890"
)

# Create researcher
researcher = KeywordResearcher(client)

# Generate keyword ideas
keywords = researcher.generate_keyword_ideas(
    seed_keywords=["Wälzlager", "Kugellager"],
    max_results=50
)

# Display results
for keyword in keywords:
    print(f"{keyword.keyword_text}: {keyword.metrics.avg_monthly_searches} searches/month")
```

## Architecture

```
google_keyword_planner/
├── __init__.py              # Package initialization
├── client.py                # Google Ads API client wrapper
├── keyword_research.py      # High-level keyword research interface
├── data_models.py          # Data structures and models
├── german_processor.py     # German language processing
├── error_handling.py       # Error handling and retry logic
├── rate_limiter.py        # Rate limiting implementation
└── examples.py            # Usage examples
```

## Key Components

### GoogleKeywordClient

The main client for interacting with the Google Ads API:

```python
client = GoogleKeywordClient(
    config_path="path/to/config.yaml",
    customer_id="123-456-7890",
    use_test_account=False
)

# Validate connection
if client.validate_connection():
    print("Connection successful!")
```

### KeywordResearcher

High-level interface for keyword research:

```python
researcher = KeywordResearcher(client)

# Product keyword analysis
analysis = researcher.analyze_product_keywords(
    product_name="Rillenkugellager",
    product_category="Wälzlager",
    max_results=100
)

# Find keyword gaps
gaps = researcher.find_keyword_gaps(
    competitor_urls=["https://competitor.com/products"],
    your_keywords=["current", "keywords"],
    max_results=50
)

# Get seasonal trends
trends = researcher.get_seasonal_trends(
    keywords=["wälzlager", "kugellager"]
)
```

### German Language Processing

Built-in support for German-specific features:

```python
from src.integrations.google_keyword_planner.german_processor import GermanKeywordProcessor

processor = GermanKeywordProcessor()

# Generate variations
variations = processor.generate_variations("Wälzlager")
# Returns: ["Wälzlager", "Waelzlager"]

# Add e-commerce modifiers
ecommerce_keywords = processor.add_ecommerce_modifiers(
    "Kugellager",
    max_variations=10
)
# Returns: ["Kugellager kaufen", "Kugellager online", ...]
```

## Configuration

### Environment Variables

Create a `.env` file:

```bash
# Google Ads Configuration
GOOGLE_ADS_CONFIG_PATH=./config/google_ads/google-ads.yaml
GOOGLE_ADS_CUSTOMER_ID=123-456-7890

# German Market Settings
GOOGLE_ADS_LANGUAGE_CODE=de
GOOGLE_ADS_LOCATION_ID=2276

# Redis Cache
REDIS_HOST=localhost
REDIS_PORT=6379
KEYWORD_CACHE_TTL=604800
```

### Rate Limiting

The integration includes intelligent rate limiting:

```python
from src.integrations.google_keyword_planner.rate_limiter import AdaptiveRateLimiter

# Adaptive rate limiter adjusts based on API responses
limiter = AdaptiveRateLimiter(
    requests_per_second=10,
    burst_size=20
)

# Check quota usage
quota = limiter.get_quota_usage()
print(f"Daily usage: {quota['daily_percentage']:.1f}%")
```

## Error Handling

Comprehensive error handling with automatic retries:

```python
from src.integrations.google_keyword_planner.error_handling import (
    retry_with_backoff,
    GoogleAdsAPIError,
    RateLimitError
)

@retry_with_backoff(max_retries=3)
def get_keywords():
    try:
        return researcher.generate_keyword_ideas(["test"])
    except RateLimitError as e:
        print(f"Rate limited. Retry after: {e.retry_after}s")
    except GoogleAdsAPIError as e:
        print(f"API Error: {e.error_code} - {e.message}")
```

## Testing

Run the test suite:

```bash
# Run all tests
python -m pytest tests/integration/test_google_keyword_planner.py

# Run specific test class
python -m pytest tests/integration/test_google_keyword_planner.py::TestGermanKeywordProcessor

# Run with coverage
python -m pytest --cov=src.integrations.google_keyword_planner tests/
```

## Cost Management

Monitor API usage and costs:

```python
from src.integrations.google_keyword_planner.examples import (
    example_quota_monitoring,
    calculate_monthly_api_usage
)

# Check current quota
example_quota_monitoring()

# Estimate usage
usage = calculate_monthly_api_usage(
    products_count=1000,
    keywords_per_product=20,
    research_frequency_per_month=2
)
print(f"Monthly operations: {usage['monthly_operations']:,}")
print(f"Quota usage: {usage['quota_usage_percent']:.1f}%")
```

## Best Practices

1. **Always use caching** to reduce API calls
2. **Batch keywords** for efficient processing
3. **Monitor quota usage** to avoid hitting limits
4. **Use German variations** for better coverage
5. **Implement retry logic** for transient errors
6. **Schedule intensive operations** during off-peak hours

## Troubleshooting

### Common Issues

1. **Authentication Error**
   - Verify credentials in `google-ads.yaml`
   - Ensure refresh token is valid
   - Check developer token approval status

2. **Rate Limit Exceeded**
   - Implement exponential backoff
   - Reduce request frequency
   - Check daily quota usage

3. **Invalid Customer ID**
   - Format should be XXX-XXX-XXXX
   - Remove hyphens for API calls
   - Verify account has API access

### Debug Mode

Enable detailed logging:

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logging.getLogger('google.ads.googleads.client').setLevel(logging.INFO)
```

## Documentation

- [Setup Guide](../../../docs/api/google_keyword_planner/SETUP_GUIDE.md)
- [API Configuration](../../../docs/api/google_keyword_planner/API_CONFIGURATION.md)
- [Cost Management](../../../docs/api/google_keyword_planner/COST_AND_BUDGET_MANAGEMENT.md)

## Support

For issues or questions:
1. Check the documentation
2. Review example code in `examples.py`
3. Check test cases for usage patterns
4. Consult Google Ads API documentation

## License

This integration is part of the Webshoptexte Generator project.