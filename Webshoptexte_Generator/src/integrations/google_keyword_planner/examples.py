"""
Example Usage of Google Keyword Planner Integration

This module provides example code and test scenarios for using the
Google Keyword Planner API integration.
"""

import os
import json
from typing import List, Dict, Any
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s - %(name)s - %(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)


def example_basic_keyword_research():
    """
    Example: Basic keyword research for a product.
    """
    from .client import GoogleKeywordClient
    from .keyword_research import KeywordResearcher
    
    # Initialize client
    client = GoogleKeywordClient(
        config_path="./config/google_ads/google-ads.yaml",
        customer_id="123-456-7890"  # Replace with your customer ID
    )
    
    # Create researcher
    researcher = KeywordResearcher(client)
    
    # Generate keyword ideas
    seed_keywords = ["Wälzlager", "Kugellager kaufen", "Industrielager"]
    
    try:
        keyword_ideas = researcher.generate_keyword_ideas(
            seed_keywords=seed_keywords,
            max_results=50
        )
        
        # Display results
        print(f"\nGenerated {len(keyword_ideas)} keyword ideas:")
        print("-" * 80)
        
        for idea in keyword_ideas[:10]:  # Show top 10
            print(f"Keyword: {idea.keyword_text}")
            print(f"  Avg Monthly Searches: {idea.metrics.avg_monthly_searches:,}")
            print(f"  Competition: {idea.metrics.competition.value}")
            print(f"  CPC Range: €{idea.metrics.low_cpc_euros:.2f} - €{idea.metrics.high_cpc_euros:.2f}")
            print(f"  Relevance Score: {idea.relevance_score}")
            print()
            
    except Exception as e:
        logger.error(f"Keyword research failed: {str(e)}")


def example_product_analysis():
    """
    Example: Comprehensive product keyword analysis.
    """
    from .client import GoogleKeywordClient
    from .keyword_research import KeywordResearcher
    
    # Initialize
    client = GoogleKeywordClient(use_test_account=True)  # Using test account
    researcher = KeywordResearcher(client)
    
    # Analyze product keywords
    product_name = "Rillenkugellager"
    product_category = "Wälzlager"
    
    try:
        analysis = researcher.analyze_product_keywords(
            product_name=product_name,
            product_category=product_category,
            max_results=100
        )
        
        # Display analysis
        print(f"\nProduct Keyword Analysis for: {product_name}")
        print("=" * 80)
        
        print(f"\nTotal Keywords Found: {analysis['total_keywords']}")
        print(f"Average Search Volume: {analysis['summary']['avg_search_volume']:,.0f}")
        print(f"High Competition: {analysis['summary']['high_competition_percentage']:.1f}%")
        
        # Show categorized keywords
        categories = analysis['categorized_keywords']
        
        print("\nPrimary Keywords:")
        for kw in categories['primary_keywords'][:5]:
            print(f"  - {kw.keyword_text} ({kw.metrics.avg_monthly_searches:,} searches)")
        
        print("\nCommercial Keywords:")
        for kw in categories['commercial_keywords'][:5]:
            print(f"  - {kw.keyword_text} ({kw.metrics.avg_monthly_searches:,} searches)")
        
        print("\nLong-tail Keywords:")
        for kw in categories['long_tail_keywords'][:5]:
            print(f"  - {kw.keyword_text} ({kw.metrics.avg_monthly_searches:,} searches)")
            
    except Exception as e:
        logger.error(f"Product analysis failed: {str(e)}")


def example_competitor_analysis():
    """
    Example: Find keyword gaps from competitor analysis.
    """
    from .client import GoogleKeywordClient
    from .keyword_research import KeywordResearcher
    
    client = GoogleKeywordClient()
    researcher = KeywordResearcher(client)
    
    # Your current keywords
    your_keywords = [
        "wälzlager kaufen",
        "kugellager online",
        "industrielager shop"
    ]
    
    # Competitor URLs
    competitor_urls = [
        "https://www.competitor1.de/waelzlager",
        "https://www.competitor2.de/kugellager-shop"
    ]
    
    try:
        # Find keyword gaps
        gaps = researcher.find_keyword_gaps(
            competitor_urls=competitor_urls,
            your_keywords=your_keywords,
            max_results=30
        )
        
        print("\nKeyword Gap Analysis")
        print("=" * 80)
        print(f"Found {len(gaps)} keyword opportunities:\n")
        
        for gap in gaps[:10]:
            print(f"Opportunity: {gap.keyword_text}")
            print(f"  Search Volume: {gap.metrics.avg_monthly_searches:,}")
            print(f"  Competition: {gap.metrics.competition.value}")
            print()
            
    except Exception as e:
        logger.error(f"Competitor analysis failed: {str(e)}")


def example_seasonal_analysis():
    """
    Example: Analyze seasonal trends for keywords.
    """
    from .client import GoogleKeywordClient
    from .keyword_research import KeywordResearcher
    
    client = GoogleKeywordClient()
    researcher = KeywordResearcher(client)
    
    # Keywords to analyze
    keywords = [
        "wälzlager",
        "kugellager ersatzteile",
        "lager wartung"
    ]
    
    try:
        # Get seasonal trends
        trends = researcher.get_seasonal_trends(keywords)
        
        print("\nSeasonal Trend Analysis")
        print("=" * 80)
        
        for keyword, monthly_data in trends.items():
            print(f"\nKeyword: {keyword}")
            print("Monthly Search Volumes:")
            
            for month, volume in monthly_data[-12:]:  # Last 12 months
                print(f"  {month}: {volume:,}")
            
            # Simple trend analysis
            if monthly_data:
                first_half = sum(v for _, v in monthly_data[:6])
                second_half = sum(v for _, v in monthly_data[-6:])
                
                if second_half > first_half * 1.1:
                    trend = "📈 Increasing"
                elif second_half < first_half * 0.9:
                    trend = "📉 Decreasing"
                else:
                    trend = "➡️ Stable"
                
                print(f"  Trend: {trend}")
                
    except Exception as e:
        logger.error(f"Seasonal analysis failed: {str(e)}")


def example_german_variations():
    """
    Example: Generate German-specific keyword variations.
    """
    from .german_processor import GermanKeywordProcessor
    
    processor = GermanKeywordProcessor()
    
    # Test keywords
    test_keywords = [
        "Wälzlager",
        "Präzisionskugellager",
        "Großhandel",
        "Qualitätsprüfung"
    ]
    
    print("\nGerman Keyword Variations")
    print("=" * 80)
    
    for keyword in test_keywords:
        variations = processor.generate_variations(keyword)
        
        print(f"\nOriginal: {keyword}")
        print("Variations:")
        for var in variations:
            if var != keyword:
                print(f"  - {var}")
        
        # Add e-commerce modifiers
        ecommerce_vars = processor.add_ecommerce_modifiers(keyword, max_variations=5)
        print("E-commerce variations:")
        for var in ecommerce_vars:
            print(f"  - {var}")


def example_batch_processing():
    """
    Example: Process multiple products in batch.
    """
    from .client import GoogleKeywordClient
    from .keyword_research import KeywordResearcher
    import pandas as pd
    
    client = GoogleKeywordClient()
    researcher = KeywordResearcher(client)
    
    # Products to analyze
    products = [
        {"name": "Rillenkugellager", "category": "Wälzlager"},
        {"name": "Zylinderrollenlager", "category": "Wälzlager"},
        {"name": "Nadellager", "category": "Wälzlager"},
    ]
    
    results = []
    
    for product in products:
        try:
            logger.info(f"Processing: {product['name']}")
            
            # Get keyword ideas
            ideas = researcher.generate_keyword_ideas(
                seed_keywords=[product['name'], f"{product['name']} {product['category']}"],
                max_results=20
            )
            
            # Collect data
            for idea in ideas:
                results.append({
                    'product': product['name'],
                    'category': product['category'],
                    'keyword': idea.keyword_text,
                    'avg_searches': idea.metrics.avg_monthly_searches,
                    'competition': idea.metrics.competition.value,
                    'low_cpc': idea.metrics.low_cpc_euros,
                    'high_cpc': idea.metrics.high_cpc_euros,
                    'relevance_score': idea.relevance_score
                })
                
        except Exception as e:
            logger.error(f"Failed to process {product['name']}: {str(e)}")
    
    # Create DataFrame and save
    if results:
        df = pd.DataFrame(results)
        output_file = "keyword_research_results.csv"
        df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\nResults saved to: {output_file}")
        
        # Display summary
        print("\nSummary by Product:")
        summary = df.groupby('product').agg({
            'keyword': 'count',
            'avg_searches': 'sum',
            'low_cpc': 'mean'
        }).round(2)
        print(summary)


def example_error_handling():
    """
    Example: Proper error handling and retry logic.
    """
    from .client import GoogleKeywordClient
    from .keyword_research import KeywordResearcher
    from .error_handling import (
        GoogleAdsAPIError,
        AuthenticationError,
        RateLimitError,
        retry_with_backoff
    )
    
    # Example with error handling
    try:
        client = GoogleKeywordClient()
        
        # Validate connection
        if not client.validate_connection():
            raise AuthenticationError("Failed to validate API connection")
        
        researcher = KeywordResearcher(client)
        
        # Use retry decorator
        @retry_with_backoff(max_retries=3)
        def get_keywords_with_retry():
            return researcher.generate_keyword_ideas(
                seed_keywords=["test keyword"],
                max_results=10
            )
        
        keywords = get_keywords_with_retry()
        
    except AuthenticationError as e:
        logger.error(f"Authentication failed: {e}")
        print("\nPlease check your credentials in google-ads.yaml")
        
    except RateLimitError as e:
        logger.error(f"Rate limit exceeded: {e}")
        if hasattr(e, 'retry_after'):
            print(f"\nPlease wait {e.retry_after} seconds before retrying")
            
    except GoogleAdsAPIError as e:
        logger.error(f"API error: {e}")
        if hasattr(e, 'details'):
            print(f"\nError details: {json.dumps(e.details, indent=2)}")
            
    except Exception as e:
        logger.error(f"Unexpected error: {e}")


def example_quota_monitoring():
    """
    Example: Monitor API quota usage.
    """
    from .client import GoogleKeywordClient
    from .rate_limiter import AdaptiveRateLimiter
    
    # Initialize with adaptive rate limiting
    rate_limiter = AdaptiveRateLimiter(
        requests_per_second=10,
        burst_size=20
    )
    
    # Get quota usage
    quota = rate_limiter.get_quota_usage()
    
    print("\nAPI Quota Status")
    print("=" * 80)
    print(f"Daily Requests: {quota['daily_requests']:,} / {quota['daily_limit']:,}")
    print(f"Daily Usage: {quota['daily_percentage']:.1f}%")
    print(f"Remaining: {quota['daily_remaining']:,}")
    print(f"Next Reset: {quota['next_reset']}")
    
    # Check if critical
    if rate_limiter.is_quota_critical(threshold=0.8):
        print("\n⚠️ WARNING: Quota usage is critical!")
        print("Consider reducing request frequency or waiting for reset.")
    
    # Get performance stats
    stats = rate_limiter.get_performance_stats()
    print(f"\nCurrent Rate: {stats['current_rate']:.1f} requests/second")
    print(f"Success Rate: {stats['success_rate']:.1f}%")
    print(f"Avg Response Time: {stats['avg_response_time']:.2f}s")


def example_caching_setup():
    """
    Example: Set up caching for keyword data.
    """
    import redis
    import json
    from datetime import datetime, timedelta
    
    # Initialize Redis connection
    redis_client = redis.Redis(
        host='localhost',
        port=6379,
        db=0,
        decode_responses=True
    )
    
    class KeywordCache:
        """Simple keyword data cache."""
        
        def __init__(self, redis_client, ttl_days=7):
            self.redis = redis_client
            self.ttl_seconds = ttl_days * 24 * 60 * 60
            self.prefix = "keyword_cache:"
        
        def get(self, keyword: str) -> Dict[str, Any]:
            """Get cached keyword data."""
            key = f"{self.prefix}{keyword.lower()}"
            data = self.redis.get(key)
            
            if data:
                return json.loads(data)
            return None
        
        def set(self, keyword: str, data: Dict[str, Any]):
            """Cache keyword data."""
            key = f"{self.prefix}{keyword.lower()}"
            data['cached_at'] = datetime.now().isoformat()
            
            self.redis.setex(
                key,
                self.ttl_seconds,
                json.dumps(data)
            )
        
        def is_stale(self, keyword: str, max_age_days: int = 7) -> bool:
            """Check if cached data is stale."""
            data = self.get(keyword)
            
            if not data or 'cached_at' not in data:
                return True
            
            cached_at = datetime.fromisoformat(data['cached_at'])
            age = datetime.now() - cached_at
            
            return age.days > max_age_days
    
    # Usage example
    cache = KeywordCache(redis_client)
    
    # Check cache before API call
    keyword = "wälzlager kaufen"
    
    cached_data = cache.get(keyword)
    if cached_data and not cache.is_stale(keyword):
        print(f"Using cached data for: {keyword}")
        print(f"Cached at: {cached_data['cached_at']}")
    else:
        print(f"Cache miss or stale for: {keyword}")
        # Make API call and cache result
        # cache.set(keyword, keyword_data)


if __name__ == "__main__":
    # Run examples
    print("Google Keyword Planner Integration Examples")
    print("=" * 80)
    
    # Note: Comment out examples that require actual API credentials
    
    # example_basic_keyword_research()
    # example_product_analysis()
    # example_competitor_analysis()
    # example_seasonal_analysis()
    
    # These examples work without API credentials
    example_german_variations()
    # example_error_handling()
    example_quota_monitoring()
    # example_caching_setup()