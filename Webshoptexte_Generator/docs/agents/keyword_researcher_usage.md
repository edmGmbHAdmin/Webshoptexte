# Keyword Researcher Agent - Usage Guide

## Overview

The Keyword Researcher Agent is responsible for conducting comprehensive keyword research using the Google Keyword Planner API. It provides SEO-optimized keyword suggestions for German e-commerce products.

## Features

- **Google Keyword Planner Integration**: Direct API access for real-time keyword data
- **German Language Support**: Special handling for umlauts, compound words, and regional variations
- **Keyword Clustering**: Groups related keywords for better content organization
- **Search Intent Analysis**: Identifies transactional, informational, and commercial intent
- **Caching**: Reduces API calls and improves performance
- **Batch Processing**: Efficiently handles multiple products

## Basic Usage

### 1. Single Product Keyword Research

```python
import asyncio
from src.agents.keyword_researcher import KeywordResearcherAgent

# Initialize the agent
agent_config = {
    'capabilities': ['keyword_research', 'search_volume_analysis'],
    'settings': {
        'google_ads_customer_id': 'YOUR_CUSTOMER_ID',
        'target_location': '2276',  # Germany
        'language_code': 'de',
        'min_search_volume': 100,
        'keywords_per_product': 5
    }
}

agent = KeywordResearcherAgent(
    agent_id='keyword_001',
    name='Keyword Researcher',
    config=agent_config
)

# Create a task for single product
task = {
    'id': 'task_001',
    'research_type': 'main',
    'product_data': {
        'Art.Nr.': '1065516',
        'Art.Beschreibung': 'Präzisions-Wälzlager 20mm',
        'specifications': {
            'durchmesser': '20mm',
            'material': 'Chromstahl',
            'belastbarkeit': 'hoch'
        }
    },
    'category': 'Industrielager'
}

# Process the task
result = await agent.process_task(task)

# Result structure:
# {
#     'status': 'success',
#     'results': {
#         'main_keyword': {'keyword': 'präzisions wälzlager', 'search_volume': 2000},
#         'keywords': [
#             {'keyword': 'präzisions wälzlager', 'search_volume': 2000, 'competition': 0.5},
#             {'keyword': 'wälzlager 20mm', 'search_volume': 1500, 'competition': 0.4},
#             {'keyword': 'industrielager chromstahl', 'search_volume': 800, 'competition': 0.3}
#         ],
#         'clusters': [
#             {
#                 'cluster_name': 'präzisions wälzlager',
#                 'keywords': [...],
#                 'total_search_volume': 3500
#             }
#         ]
#     }
# }
```

### 2. Related Keywords Research

```python
# Find related keywords based on existing ones
related_task = {
    'id': 'task_002',
    'research_type': 'related',
    'product_data': {
        'Art.Nr.': '1065516',
        'Art.Beschreibung': 'Präzisions-Wälzlager'
    },
    'existing_keywords': ['wälzlager', 'präzisionslager', 'industrielager']
}

related_result = await agent.process_task(related_task)

# Returns expanded keyword variations and related terms
```

### 3. Batch Processing

```python
# Process multiple products at once
batch_task = {
    'id': 'batch_001',
    'research_type': 'batch',
    'products': [
        {
            'Art.Nr.': '1001',
            'Art.Beschreibung': 'Kugellager 6mm',
            'category': 'Kugellager'
        },
        {
            'Art.Nr.': '1002',
            'Art.Beschreibung': 'Rollenlager industrie',
            'category': 'Rollenlager'
        },
        {
            'Art.Nr.': '1003',
            'Art.Beschreibung': 'Nadellager kompakt',
            'category': 'Nadellager'
        }
    ]
}

batch_result = await agent.process_task(batch_task)

# Returns results for each product with summary statistics
```

## Advanced Features

### 1. Keyword Suggestions

```python
# Get quick keyword suggestions without full research
suggestions = await agent.get_keyword_suggestions(
    base_keyword='wälzlager',
    max_suggestions=10
)

# Returns: ['wälzlager kaufen', 'wälzlager online', 'wälzlager test', ...]
```

### 2. Intent Analysis

```python
# Analyze search intent for keywords
intent_info = await agent.analyze_keyword_intent('wälzlager kaufen')

# Returns:
# {
#     'keyword': 'wälzlager kaufen',
#     'intent': 'transactional',
#     'has_brand': False,
#     'has_size': False,
#     'is_compound': True,
#     'word_count': 2
# }
```

### 3. German Language Variations

```python
# The agent automatically handles German variations:
# - Umlauts: ä/ae, ö/oe, ü/ue, ß/ss
# - Compound words: Hochleistungswälzlager -> Hochleistungs + Wälzlager
# - Regional variations: Different terms for AT, CH, DE markets
```

## Integration with Workflow

### Message Bus Communication

```python
# The agent communicates via message bus
# Sending results to Text Writer Agent:

await agent.send_message(
    receiver='text_writer_001',
    message_type='KEYWORDS_READY',
    payload={
        'product_id': '1065516',
        'keywords': result['results']['keywords'],
        'main_keyword': result['results']['main_keyword']
    }
)
```

### Error Handling

```python
# The agent handles various error scenarios:

try:
    result = await agent.process_task(task)
except RateLimitError as e:
    # Wait and retry
    await asyncio.sleep(e.retry_after)
    result = await agent.process_task(task)
except AuthenticationError:
    # Re-initialize API credentials
    await agent.initialize_api_client()
except GoogleAdsAPIError as e:
    # Log and handle API errors
    logger.error(f"API Error: {e}")
```

## Configuration Options

### API Settings

```yaml
settings:
  # API Credentials (from environment variables)
  google_ads_customer_id: "${GOOGLE_ADS_CUSTOMER_ID}"
  google_ads_config_path: "./config/google_ads/google-ads.yaml"
  
  # Research Parameters
  min_search_volume: 100        # Minimum monthly searches
  max_competition_score: 0.7    # Maximum competition (0-1)
  keywords_per_product: 5       # Keywords to return per product
  
  # Performance
  batch_size: 20               # Keywords per API request
  cache_ttl_seconds: 3600      # Cache duration (1 hour)
  max_requests_per_minute: 60  # Rate limiting
```

### Language and Location

```yaml
settings:
  # German market configuration
  target_location: "2276"  # Germany
  language_code: "de"      # German
  
  # Additional locations (optional)
  additional_locations:
    - "2040"  # Austria
    - "2756"  # Switzerland
```

## Performance Considerations

1. **Caching**: The agent caches keyword data for 1 hour to reduce API calls
2. **Batch Processing**: Process multiple products together for efficiency
3. **Rate Limiting**: Automatic handling of API rate limits with retry logic
4. **Concurrent Requests**: Supports async operations for better performance

## Monitoring and Statistics

```python
# Get agent performance statistics
stats = agent.get_agent_statistics()

print(f"Tasks completed: {stats['tasks_completed']}")
print(f"Keywords researched: {stats['keywords_researched']}")
print(f"API calls made: {stats['api_calls_made']}")
print(f"Cache hit rate: {stats['cache_hits'] / stats['api_calls_made']:.2%}")
print(f"Average processing time: {stats['average_processing_time']}s")
```

## Best Practices

1. **Use Caching**: Take advantage of the built-in cache for repeated searches
2. **Batch Products**: Group similar products for batch processing
3. **Monitor Quotas**: Keep track of Google Ads API quotas and limits
4. **Handle Errors**: Implement proper error handling for API failures
5. **Optimize Keywords**: Focus on keywords with good search volume and low competition

## Troubleshooting

### Common Issues

1. **Authentication Errors**
   - Verify Google Ads credentials in config
   - Check if refresh token is valid
   - Ensure customer ID is correct

2. **Rate Limit Errors**
   - Reduce batch size
   - Implement exponential backoff
   - Check API quota usage

3. **No Keywords Found**
   - Lower minimum search volume threshold
   - Broaden search terms
   - Check language and location settings

4. **Low Quality Keywords**
   - Adjust competition threshold
   - Use more specific product descriptions
   - Include category information

## Example Output

```json
{
  "status": "success",
  "task_id": "task_001",
  "results": {
    "main_keyword": {
      "keyword": "präzisions wälzlager",
      "search_volume": 2400,
      "competition": 0.45,
      "cpc_low": 0.80,
      "cpc_high": 2.50
    },
    "keywords": [
      {
        "keyword": "präzisions wälzlager",
        "search_volume": 2400,
        "competition": 0.45,
        "intent": "commercial",
        "relevance_score": 0.95
      },
      {
        "keyword": "wälzlager 20mm kaufen",
        "search_volume": 1200,
        "competition": 0.62,
        "intent": "transactional",
        "relevance_score": 0.88
      },
      {
        "keyword": "industrielager chromstahl",
        "search_volume": 800,
        "competition": 0.38,
        "intent": "commercial",
        "relevance_score": 0.76
      }
    ],
    "clusters": [
      {
        "cluster_name": "präzisions wälzlager",
        "keywords": ["präzisions wälzlager", "präzisionslager"],
        "total_search_volume": 3600
      },
      {
        "cluster_name": "wälzlager kaufen",
        "keywords": ["wälzlager 20mm kaufen", "wälzlager online"],
        "total_search_volume": 2000
      }
    ]
  },
  "statistics": {
    "api_calls": 1,
    "cache_hits": 0,
    "keywords_found": 12,
    "processing_time": 1.34
  }
}
```