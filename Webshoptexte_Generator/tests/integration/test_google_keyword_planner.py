"""
Integration Tests for Google Keyword Planner API

These tests verify the integration with Google Ads API for keyword research.
Note: Some tests require valid API credentials and will be skipped if not available.
"""

import unittest
import os
from unittest.mock import Mock, patch, MagicMock
import json
from datetime import datetime, timedelta

from src.integrations.google_keyword_planner import (
    GoogleKeywordClient,
    KeywordResearcher,
    KeywordIdea,
    KeywordMetrics,
    CompetitionLevel,
    GoogleAdsAPIError,
    AuthenticationError,
    RateLimitError
)
from src.integrations.google_keyword_planner.german_processor import GermanKeywordProcessor
from src.integrations.google_keyword_planner.rate_limiter import RateLimiter, AdaptiveRateLimiter


class TestGoogleKeywordClient(unittest.TestCase):
    """Test Google Keyword Client functionality."""
    
    def setUp(self):
        """Set up test environment."""
        self.test_config_path = "./config/google_ads/test-google-ads.yaml"
        self.test_customer_id = "123-456-7890"
    
    @patch('src.integrations.google_keyword_planner.client.GoogleAdsClient')
    def test_client_initialization(self, mock_google_ads_client):
        """Test client initialization with mocked credentials."""
        # Mock the Google Ads client
        mock_client_instance = MagicMock()
        mock_google_ads_client.load_from_storage.return_value = mock_client_instance
        
        # Initialize our client
        client = GoogleKeywordClient(
            config_path=self.test_config_path,
            customer_id=self.test_customer_id
        )
        
        # Verify initialization
        self.assertIsNotNone(client)
        self.assertEqual(client.customer_id, "1234567890")  # Hyphens removed
        self.assertEqual(client.default_language_id, "1001")  # German
        self.assertEqual(client.default_location_ids, ["2276"])  # Germany
        
        # Verify Google Ads client was loaded
        mock_google_ads_client.load_from_storage.assert_called_once()
    
    def test_test_account_initialization(self):
        """Test initialization with test account."""
        client = GoogleKeywordClient(use_test_account=True)
        
        self.assertIsNotNone(client)
        self.assertTrue(client.use_test_account)
    
    @patch('src.integrations.google_keyword_planner.client.GoogleAdsClient')
    def test_service_caching(self, mock_google_ads_client):
        """Test that services are cached properly."""
        # Mock setup
        mock_client_instance = MagicMock()
        mock_service = MagicMock()
        mock_client_instance.get_service.return_value = mock_service
        mock_google_ads_client.load_from_storage.return_value = mock_client_instance
        
        # Initialize client
        client = GoogleKeywordClient()
        
        # Get same service twice
        service1 = client.get_service("KeywordPlanIdeaService")
        service2 = client.get_service("KeywordPlanIdeaService")
        
        # Verify caching worked
        self.assertIs(service1, service2)
        mock_client_instance.get_service.assert_called_once_with("KeywordPlanIdeaService")
    
    @patch('src.integrations.google_keyword_planner.client.GoogleAdsClient')
    def test_connection_validation(self, mock_google_ads_client):
        """Test connection validation."""
        # Mock setup
        mock_client_instance = MagicMock()
        mock_service = MagicMock()
        
        # Mock search response
        mock_response = [{"customer": {"id": "1234567890", "descriptive_name": "Test Account"}}]
        mock_service.search.return_value = mock_response
        
        mock_client_instance.get_service.return_value = mock_service
        mock_google_ads_client.load_from_storage.return_value = mock_client_instance
        
        # Test validation
        client = GoogleKeywordClient()
        is_valid = client.validate_connection()
        
        self.assertTrue(is_valid)


class TestKeywordResearcher(unittest.TestCase):
    """Test Keyword Researcher functionality."""
    
    def setUp(self):
        """Set up test environment."""
        # Create mock client
        self.mock_client = MagicMock()
        self.mock_client.customer_id = "1234567890"
        self.mock_client.default_location_ids = ["2276"]
        self.mock_client.default_language_id = "1001"
        self.mock_client._client = MagicMock()
        
        # Create researcher
        self.researcher = KeywordResearcher(self.mock_client)
    
    def test_keyword_idea_generation_validation(self):
        """Test input validation for keyword idea generation."""
        # Test with no seeds
        with self.assertRaises(ValueError):
            self.researcher.generate_keyword_ideas()
    
    @patch('src.integrations.google_keyword_planner.keyword_research.KeywordResearcher._process_keyword_idea')
    def test_generate_keyword_ideas(self, mock_process):
        """Test keyword idea generation with mocked API."""
        # Mock the service
        mock_service = MagicMock()
        self.mock_client.get_service.return_value = mock_service
        
        # Mock API response
        mock_idea = MagicMock()
        mock_idea.text.value = "test keyword"
        mock_response = MagicMock()
        mock_response.results = [mock_idea]
        mock_service.generate_keyword_ideas.return_value = mock_response
        
        # Mock processing
        test_keyword_idea = KeywordIdea(
            keyword_text="test keyword",
            metrics=KeywordMetrics(
                avg_monthly_searches=1000,
                competition=CompetitionLevel.MEDIUM
            ),
            relevance_score=75.0
        )
        mock_process.return_value = test_keyword_idea
        
        # Generate ideas
        ideas = self.researcher.generate_keyword_ideas(
            seed_keywords=["test"],
            max_results=10
        )
        
        # Verify results
        self.assertEqual(len(ideas), 1)
        self.assertEqual(ideas[0].keyword_text, "test keyword")
        self.assertEqual(ideas[0].metrics.avg_monthly_searches, 1000)
    
    def test_product_keyword_analysis(self):
        """Test product keyword analysis functionality."""
        # Mock generate_keyword_ideas
        test_ideas = [
            KeywordIdea(
                keyword_text="wälzlager kaufen",
                metrics=KeywordMetrics(
                    avg_monthly_searches=5000,
                    competition=CompetitionLevel.HIGH
                ),
                relevance_score=85.0
            ),
            KeywordIdea(
                keyword_text="wälzlager online shop günstig",
                metrics=KeywordMetrics(
                    avg_monthly_searches=500,
                    competition=CompetitionLevel.MEDIUM
                ),
                relevance_score=70.0
            ),
            KeywordIdea(
                keyword_text="was ist ein wälzlager",
                metrics=KeywordMetrics(
                    avg_monthly_searches=200,
                    competition=CompetitionLevel.LOW
                ),
                relevance_score=50.0
            )
        ]
        
        self.researcher.generate_keyword_ideas = MagicMock(return_value=test_ideas)
        
        # Analyze product
        analysis = self.researcher.analyze_product_keywords(
            product_name="Wälzlager",
            product_category="Industrielager"
        )
        
        # Verify analysis structure
        self.assertIn('product_name', analysis)
        self.assertIn('total_keywords', analysis)
        self.assertIn('categorized_keywords', analysis)
        self.assertIn('summary', analysis)
        
        # Verify categorization
        categories = analysis['categorized_keywords']
        self.assertIn('primary_keywords', categories)
        self.assertIn('commercial_keywords', categories)
        self.assertIn('long_tail_keywords', categories)
        
        # Verify summary stats
        self.assertEqual(analysis['total_keywords'], 3)
        self.assertGreater(analysis['summary']['avg_search_volume'], 0)


class TestGermanKeywordProcessor(unittest.TestCase):
    """Test German keyword processing functionality."""
    
    def setUp(self):
        """Set up test environment."""
        self.processor = GermanKeywordProcessor()
    
    def test_umlaut_variations(self):
        """Test umlaut variation generation."""
        # Test umlaut to alternative
        variations = self.processor.generate_variations("Wälzlager")
        self.assertIn("Waelzlager", variations)
        
        # Test alternative to umlaut
        variations = self.processor.generate_variations("Muenchen")
        self.assertIn("München", variations)
        
        # Test ß variations
        variations = self.processor.generate_variations("Großhandel")
        self.assertIn("Grosshandel", variations)
    
    def test_compound_word_detection(self):
        """Test compound word detection."""
        # Positive cases
        self.assertTrue(self.processor._is_compound_word("Präzisionskugellager"))
        self.assertTrue(self.processor._is_compound_word("Hochleistungslager"))
        
        # Negative cases
        self.assertFalse(self.processor._is_compound_word("Lager"))
        self.assertFalse(self.processor._is_compound_word("Klein"))
    
    def test_ecommerce_modifiers(self):
        """Test e-commerce modifier addition."""
        base_keyword = "Kugellager"
        variations = self.processor.add_ecommerce_modifiers(base_keyword, max_variations=5)
        
        # Check that variations were added
        self.assertGreater(len(variations), 0)
        self.assertLessEqual(len(variations), 5)
        
        # Check for specific patterns
        patterns_found = any("kaufen" in var for var in variations)
        self.assertTrue(patterns_found)
    
    def test_question_generation(self):
        """Test question keyword generation."""
        questions = self.processor.generate_question_keywords("Wälzlager")
        
        # Verify questions were generated
        self.assertGreater(len(questions), 0)
        
        # Check for question words
        question_words = {'was', 'wie', 'wo', 'warum'}
        has_questions = any(
            any(q.startswith(word) for word in question_words)
            for q in questions
        )
        self.assertTrue(has_questions)
    
    def test_keyword_intent_determination(self):
        """Test search intent determination."""
        # Transactional
        intent = self.processor._determine_intent("wälzlager kaufen online")
        self.assertEqual(intent, 'transactional')
        
        # Informational
        intent = self.processor._determine_intent("was ist ein wälzlager")
        self.assertEqual(intent, 'informational')
        
        # Commercial investigation
        intent = self.processor._determine_intent("wälzlager test vergleich")
        self.assertEqual(intent, 'commercial')
    
    def test_keyword_normalization(self):
        """Test keyword normalization."""
        # Test various cases
        test_cases = [
            ("Wälzlager  KAUFEN", "wälzlager kaufen"),
            ("Präzisions-Kugellager", "präzisions kugellager"),
            ("  Großhandel  ", "großhandel"),
        ]
        
        for input_kw, expected in test_cases:
            normalized = self.processor.normalize_keyword(input_kw)
            self.assertEqual(normalized, expected)


class TestRateLimiter(unittest.TestCase):
    """Test rate limiting functionality."""
    
    def test_token_bucket_basic(self):
        """Test basic token bucket functionality."""
        limiter = RateLimiter(
            requests_per_second=10,
            burst_size=20
        )
        
        # Should be able to acquire tokens immediately
        self.assertTrue(limiter.acquire_token())
        
        # Should be able to burst
        for _ in range(19):  # Already used 1
            self.assertTrue(limiter.acquire_token(timeout=0.1))
    
    def test_token_refill(self):
        """Test token refill over time."""
        limiter = RateLimiter(
            requests_per_second=10,
            burst_size=10
        )
        
        # Use all tokens
        for _ in range(10):
            limiter.acquire_token()
        
        # Should fail immediately
        self.assertFalse(limiter.acquire_token(timeout=0.01))
        
        # Wait for refill
        import time
        time.sleep(0.2)  # Should refill ~2 tokens
        
        # Should succeed now
        self.assertTrue(limiter.acquire_token())
    
    def test_quota_tracking(self):
        """Test quota usage tracking."""
        limiter = RateLimiter()
        
        # Make some requests
        for _ in range(5):
            limiter.acquire_token()
        
        # Check quota
        quota = limiter.get_quota_usage()
        self.assertEqual(quota['daily_requests'], 5)
        self.assertLess(quota['daily_percentage'], 1)  # Less than 1% of 15k
    
    def test_adaptive_rate_limiter(self):
        """Test adaptive rate limiting."""
        limiter = AdaptiveRateLimiter(
            requests_per_second=10,
            burst_size=20
        )
        
        # Record some successes
        for _ in range(10):
            limiter.record_response(success=True, response_time=0.1)
        
        # Record some failures
        for _ in range(5):
            limiter.record_response(success=False)
        
        # Get stats
        stats = limiter.get_performance_stats()
        self.assertIn('success_rate', stats)
        self.assertIn('error_rate', stats)
        self.assertEqual(stats['total_requests'], 15)


class TestErrorHandling(unittest.TestCase):
    """Test error handling functionality."""
    
    def test_error_categorization(self):
        """Test error categorization."""
        from src.integrations.google_keyword_planner.error_handling import categorize_error, ErrorCategory
        
        # Test various error codes
        self.assertEqual(categorize_error("AUTHENTICATION_ERROR"), ErrorCategory.AUTHENTICATION)
        self.assertEqual(categorize_error("RATE_EXCEEDED"), ErrorCategory.RATE_LIMIT)
        self.assertEqual(categorize_error("USER_PERMISSION_DENIED"), ErrorCategory.PERMISSION)
        self.assertEqual(categorize_error("INVALID_ARGUMENT"), ErrorCategory.INVALID_REQUEST)
        self.assertEqual(categorize_error("INTERNAL_ERROR"), ErrorCategory.TRANSIENT)
        self.assertEqual(categorize_error("UNKNOWN_ERROR"), ErrorCategory.UNKNOWN)
    
    def test_retry_logic(self):
        """Test retry logic for different error types."""
        from src.integrations.google_keyword_planner.error_handling import should_retry
        
        # Should retry rate limit errors
        rate_limit_error = RateLimitError("Rate exceeded")
        self.assertTrue(should_retry(rate_limit_error))
        
        # Should not retry auth errors
        auth_error = AuthenticationError("Invalid token")
        self.assertFalse(should_retry(auth_error))
    
    def test_backoff_calculation(self):
        """Test exponential backoff calculation."""
        from src.integrations.google_keyword_planner.error_handling import calculate_backoff_time
        
        # Test exponential growth
        delay0 = calculate_backoff_time(0, base_delay=1.0, jitter=False)
        delay1 = calculate_backoff_time(1, base_delay=1.0, jitter=False)
        delay2 = calculate_backoff_time(2, base_delay=1.0, jitter=False)
        
        self.assertEqual(delay0, 1.0)
        self.assertEqual(delay1, 2.0)
        self.assertEqual(delay2, 4.0)
        
        # Test max delay
        delay_max = calculate_backoff_time(10, base_delay=1.0, max_delay=10.0, jitter=False)
        self.assertEqual(delay_max, 10.0)


class TestDataModels(unittest.TestCase):
    """Test data model functionality."""
    
    def test_keyword_metrics(self):
        """Test KeywordMetrics calculations."""
        from src.integrations.google_keyword_planner.data_models import KeywordMetrics
        
        metrics = KeywordMetrics(
            avg_monthly_searches=1000,
            competition=CompetitionLevel.MEDIUM,
            low_top_of_page_bid_micros=500000,  # 0.50 EUR
            high_top_of_page_bid_micros=2000000  # 2.00 EUR
        )
        
        # Test CPC conversions
        self.assertEqual(metrics.low_cpc_euros, 0.50)
        self.assertEqual(metrics.high_cpc_euros, 2.00)
        self.assertEqual(metrics.avg_cpc_euros, 1.25)
    
    def test_keyword_idea_properties(self):
        """Test KeywordIdea properties."""
        from src.integrations.google_keyword_planner.data_models import KeywordIdea, KeywordMetrics
        
        idea = KeywordIdea(
            keyword_text="was ist ein wälzlager und wie funktioniert es",
            metrics=KeywordMetrics(avg_monthly_searches=100)
        )
        
        # Test properties
        self.assertEqual(idea.word_count, 8)
        self.assertTrue(idea.is_long_tail)
        self.assertTrue(idea.is_question)
    
    def test_german_market_config(self):
        """Test German market configuration."""
        from src.integrations.google_keyword_planner.data_models import GermanMarketConfig
        
        config = GermanMarketConfig(
            include_austria=True,
            include_switzerland=False
        )
        
        # Test location IDs
        locations = config.get_location_ids()
        self.assertIn("2276", locations)  # Germany
        self.assertIn("2040", locations)  # Austria
        self.assertNotIn("2756", locations)  # Switzerland
        
        # Test language variations
        languages = config.get_language_variations()
        self.assertIn("de", languages)
        self.assertIn("de-AT", languages)
        self.assertNotIn("de-CH", languages)


if __name__ == '__main__':
    unittest.main()