"""
Google Keyword Planner API Client

This module provides the main client for interacting with the Google Ads API
Keyword Planner service, including authentication, connection management,
and base API operations.
"""

import os
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from contextlib import contextmanager

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
from google.api_core import retry
import yaml

from .error_handling import (
    GoogleAdsAPIError,
    AuthenticationError,
    handle_google_ads_exception
)
from .rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class GoogleKeywordClient:
    """
    Main client for Google Keyword Planner API operations.
    
    This client handles:
    - Authentication and credential management
    - Connection pooling
    - Rate limiting
    - Error handling
    - German market configuration
    """
    
    def __init__(
        self,
        config_path: Optional[str] = None,
        customer_id: Optional[str] = None,
        use_test_account: bool = False
    ):
        """
        Initialize Google Keyword Client.
        
        Args:
            config_path: Path to google-ads.yaml configuration file
            customer_id: Google Ads customer ID (format: XXX-XXX-XXXX)
            use_test_account: Whether to use test account credentials
        """
        self.config_path = config_path or os.getenv(
            "GOOGLE_ADS_CONFIG_PATH",
            "./config/google_ads/google-ads.yaml"
        )
        
        # Remove hyphens from customer ID for API calls
        self.customer_id = (customer_id or os.getenv("GOOGLE_ADS_CUSTOMER_ID", "")).replace("-", "")
        self.use_test_account = use_test_account
        
        # Initialize components
        self._client = None
        self._services = {}
        self.rate_limiter = RateLimiter()
        
        # German market defaults
        self.default_language_id = "1001"  # German
        self.default_location_ids = ["2276"]  # Germany
        
        # Initialize client
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Google Ads API client."""
        try:
            if self.use_test_account:
                self._setup_test_client()
            else:
                self._client = GoogleAdsClient.load_from_storage(self.config_path)
                
            logger.info("Google Ads client initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Google Ads client: {str(e)}")
            raise AuthenticationError(f"Authentication failed: {str(e)}")
    
    def _setup_test_client(self):
        """Set up client with test account credentials."""
        test_config = {
            "developer_token": "TEST_DEVELOPER_TOKEN",
            "use_proto_plus": True,
            "client_id": "test-client-id",
            "client_secret": "test-client-secret",
            "refresh_token": "test-refresh-token",
            "login_customer_id": "1234567890"
        }
        
        # Create temporary config file for test
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(test_config, f)
            temp_config_path = f.name
        
        try:
            self._client = GoogleAdsClient.load_from_storage(temp_config_path)
        finally:
            os.unlink(temp_config_path)
    
    def get_service(self, service_name: str):
        """
        Get a Google Ads API service with caching.
        
        Args:
            service_name: Name of the service (e.g., 'KeywordPlanIdeaService')
            
        Returns:
            Google Ads API service instance
        """
        if service_name not in self._services:
            self._services[service_name] = self._client.get_service(service_name)
        
        return self._services[service_name]
    
    @contextmanager
    def get_client_context(self):
        """
        Context manager for Google Ads client operations.
        
        Yields:
            GoogleAdsClient instance
        """
        try:
            yield self._client
        except GoogleAdsException as e:
            handle_google_ads_exception(e)
        except Exception as e:
            logger.error(f"Unexpected error in client context: {str(e)}")
            raise GoogleAdsAPIError(f"API operation failed: {str(e)}")
    
    def validate_connection(self) -> bool:
        """
        Validate the API connection and credentials.
        
        Returns:
            bool: True if connection is valid, False otherwise
        """
        try:
            # Try to access a basic service
            customer_service = self.get_service("CustomerService")
            
            # Make a simple API call
            query = f"""
                SELECT customer.id, customer.descriptive_name
                FROM customer
                WHERE customer.id = {self.customer_id}
                LIMIT 1
            """
            
            ga_service = self.get_service("GoogleAdsService")
            response = ga_service.search(customer_id=self.customer_id, query=query)
            
            # Check if we got a response
            for _ in response:
                logger.info("API connection validated successfully")
                return True
                
            return False
            
        except Exception as e:
            logger.error(f"Connection validation failed: {str(e)}")
            return False
    
    def get_language_constants(self) -> List[Dict[str, Any]]:
        """
        Get available language constants for targeting.
        
        Returns:
            List of language dictionaries with id, code, and name
        """
        try:
            language_service = self.get_service("LanguageConstantService")
            
            query = """
                SELECT
                    language_constant.id,
                    language_constant.code,
                    language_constant.name
                FROM language_constant
                WHERE language_constant.targetable = true
                ORDER BY language_constant.name
            """
            
            ga_service = self.get_service("GoogleAdsService")
            response = ga_service.search(customer_id=self.customer_id, query=query)
            
            languages = []
            for row in response:
                lang = row.language_constant
                languages.append({
                    "id": lang.id,
                    "code": lang.code,
                    "name": lang.name
                })
            
            return languages
            
        except Exception as e:
            logger.error(f"Failed to fetch language constants: {str(e)}")
            raise GoogleAdsAPIError(f"Could not fetch languages: {str(e)}")
    
    def get_geo_targets(self, country_code: str = "DE") -> List[Dict[str, Any]]:
        """
        Get geo targeting constants for a specific country.
        
        Args:
            country_code: ISO country code (default: DE for Germany)
            
        Returns:
            List of geo target dictionaries
        """
        try:
            query = f"""
                SELECT
                    geo_target_constant.id,
                    geo_target_constant.name,
                    geo_target_constant.canonical_name,
                    geo_target_constant.country_code,
                    geo_target_constant.target_type
                FROM geo_target_constant
                WHERE geo_target_constant.country_code = '{country_code}'
                    AND geo_target_constant.status = 'ENABLED'
                ORDER BY geo_target_constant.name
            """
            
            ga_service = self.get_service("GoogleAdsService")
            response = ga_service.search(customer_id=self.customer_id, query=query)
            
            geo_targets = []
            for row in response:
                geo = row.geo_target_constant
                geo_targets.append({
                    "id": geo.id,
                    "name": geo.name,
                    "canonical_name": geo.canonical_name,
                    "country_code": geo.country_code,
                    "target_type": geo.target_type.name
                })
            
            return geo_targets
            
        except Exception as e:
            logger.error(f"Failed to fetch geo targets: {str(e)}")
            raise GoogleAdsAPIError(f"Could not fetch geo targets: {str(e)}")
    
    def execute_query(self, query: str, page_size: int = 1000) -> List[Any]:
        """
        Execute a custom Google Ads Query Language (GAQL) query.
        
        Args:
            query: GAQL query string
            page_size: Number of results per page
            
        Returns:
            List of query results
        """
        try:
            ga_service = self.get_service("GoogleAdsService")
            
            # Create search request
            search_request = self._client.get_type("SearchGoogleAdsRequest")
            search_request.customer_id = self.customer_id
            search_request.query = query
            search_request.page_size = page_size
            
            # Execute with retry
            results = []
            response = self.rate_limiter.with_retry(
                lambda: ga_service.search(request=search_request)
            )
            
            for row in response:
                results.append(row)
            
            return results
            
        except GoogleAdsException as e:
            handle_google_ads_exception(e)
        except Exception as e:
            logger.error(f"Query execution failed: {str(e)}")
            raise GoogleAdsAPIError(f"Query failed: {str(e)}")
    
    def get_account_info(self) -> Dict[str, Any]:
        """
        Get current Google Ads account information.
        
        Returns:
            Dictionary with account details
        """
        try:
            query = f"""
                SELECT
                    customer.id,
                    customer.descriptive_name,
                    customer.currency_code,
                    customer.time_zone,
                    customer.test_account
                FROM customer
                WHERE customer.id = {self.customer_id}
            """
            
            results = self.execute_query(query)
            
            if results:
                customer = results[0].customer
                return {
                    "id": customer.id,
                    "name": customer.descriptive_name,
                    "currency": customer.currency_code,
                    "timezone": customer.time_zone,
                    "is_test": customer.test_account
                }
            
            return {}
            
        except Exception as e:
            logger.error(f"Failed to fetch account info: {str(e)}")
            raise GoogleAdsAPIError(f"Could not fetch account info: {str(e)}")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        # Clean up resources if needed
        pass
    
    def __repr__(self):
        """String representation of the client."""
        return (
            f"GoogleKeywordClient(customer_id={self.customer_id}, "
            f"test_mode={self.use_test_account})"
        )