# Keyword Researcher Agent

## Overview

The Keyword Researcher Agent is a specialized component of the Webshoptexte Generator system that conducts comprehensive keyword research for German e-commerce products using the Google Keyword Planner API.

## Key Features

- **Google Keyword Planner Integration**: Direct API access for real-time keyword data
- **German Language Optimization**: Special handling for umlauts, compound words, and regional variations
- **Intelligent Keyword Clustering**: Groups semantically related keywords
- **Search Intent Analysis**: Identifies transactional, informational, and commercial intent
- **Performance Optimization**: Built-in caching and batch processing
- **Error Resilience**: Comprehensive error handling with retry logic

## Architecture

```
KeywordResearcherAgent
├── BaseAgent (inheritance)
├── GoogleKeywordClient (composition)
├── KeywordResearchService (composition)
└── GermanKeywordProcessor (composition)
```

## Dependencies

- `google-ads`: Google Ads API Python client
- `asyncio`: Asynchronous task processing
- `pandas`: Data manipulation (for batch processing)
- Custom modules:
  - `src.core.agent_base`: Base agent functionality
  - `src.integrations.google_keyword_planner`: API integration

## Configuration

The agent requires the following configuration in `agents_config.yaml`:

```yaml
keyword_researcher:
  class: "KeywordResearcherAgent"
  module: "src.agents.keyword_researcher"
  capabilities:
    - keyword_research
    - search_volume_analysis
    - competition_analysis
    - keyword_clustering
    - german_keyword_variations
  settings:
    google_ads_customer_id: "${GOOGLE_ADS_CUSTOMER_ID}"
    google_ads_config_path: "./config/google_ads/google-ads.yaml"
    target_location: "2276"  # Germany
    language_code: "de"
    min_search_volume: 100
    max_competition_score: 0.7
    keywords_per_product: 5
```

## API Methods

### Core Methods

#### `process_task(task: Dict[str, Any]) -> Dict[str, Any]`
Main entry point for processing keyword research tasks.

**Task Types:**
- `main`: Research keywords for a single product
- `related`: Find related keywords based on existing ones
- `competitor`: Analyze competitor keywords (future)
- `batch`: Process multiple products

#### `get_keyword_suggestions(base_keyword: str, max_suggestions: int) -> List[str]`
Generates quick keyword suggestions without full API research.

#### `analyze_keyword_intent(keyword: str) -> Dict[str, Any]`
Analyzes the search intent of a keyword.

### Internal Methods

- `_research_main_keywords()`: Core keyword research logic
- `_filter_keywords()`: Applies volume and competition filters
- `_rank_keywords()`: Ranks keywords by relevance and potential
- `_create_keyword_clusters()`: Groups keywords semantically

## Message Bus Integration

The agent communicates with other agents via the message bus:

### Incoming Messages
- `TASK_ASSIGNED`: New keyword research task
- `STATUS_REQUEST`: Request for current status

### Outgoing Messages
- `TASK_COMPLETED`: Research completed successfully
- `TASK_FAILED`: Research failed
- `KEYWORDS_READY`: Keywords ready for text generation

## Performance Characteristics

- **Processing Time**: ~1-3 seconds per product (with caching)
- **API Calls**: 1 call per 20 keywords
- **Cache Duration**: 1 hour
- **Memory Usage**: ~50MB base + ~1MB per 1000 cached keywords

## Error Handling

The agent handles:
- **Authentication Errors**: Re-initializes API client
- **Rate Limit Errors**: Implements exponential backoff
- **API Errors**: Logs and returns partial results from cache
- **Network Errors**: Retries with configurable attempts

## Testing

Comprehensive test coverage in `tests/unit/test_keyword_researcher.py`:
- Unit tests for all public methods
- Integration tests for API communication
- Mock tests for external dependencies
- Performance benchmarks

## Usage Example

```python
# Initialize agent
agent = KeywordResearcherAgent(
    agent_id='keyword_001',
    name='Keyword Researcher',
    config=agent_config
)

# Research keywords for a product
task = {
    'research_type': 'main',
    'product_data': {
        'Art.Nr.': '1001',
        'Art.Beschreibung': 'Präzisions-Wälzlager 20mm'
    },
    'category': 'Industrielager'
}

result = await agent.process_task(task)
```

## Monitoring

Key metrics to monitor:
- API call volume and rate
- Cache hit rate
- Average processing time
- Error rate by type
- Keywords found per product

## Future Enhancements

1. **Competitor Analysis**: Implement competitor keyword extraction
2. **Trend Analysis**: Add seasonal trend detection
3. **Multi-language Support**: Extend beyond German market
4. **AI-powered Suggestions**: Use ML for better keyword predictions
5. **Real-time Updates**: WebSocket support for live keyword data

## Troubleshooting

### Common Issues

1. **No Keywords Found**
   - Check product description quality
   - Lower minimum search volume
   - Verify API credentials

2. **High API Usage**
   - Increase cache TTL
   - Use batch processing
   - Check for cache misses

3. **Slow Performance**
   - Enable caching
   - Reduce keywords per product
   - Check network latency

## Support

For issues or questions:
1. Check logs in `logs/agents.log`
2. Review error messages in task results
3. Consult API documentation
4. Contact Lead Developer Coordinator