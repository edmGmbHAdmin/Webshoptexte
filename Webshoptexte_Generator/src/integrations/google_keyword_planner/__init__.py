"""
Google Keyword Planner API Integration Package

This package provides a comprehensive integration with the Google Ads API
for accessing Keyword Planner functionality, specifically optimized for
the German market and e-commerce keyword research.
"""

from .client import GoogleKeywordClient
from .keyword_research import KeywordResearcher
from .data_models import (
    KeywordIdea,
    KeywordMetrics,
    KeywordPlan,
    SearchVolumeData
)
from .error_handling import (
    GoogleAdsAPIError,
    RateLimitError,
    AuthenticationError,
    retry_with_backoff
)

__version__ = "1.0.0"
__author__ = "Webshoptexte Generator Team"

__all__ = [
    "GoogleKeywordClient",
    "KeywordResearcher",
    "KeywordIdea",
    "KeywordMetrics",
    "KeywordPlan",
    "SearchVolumeData",
    "GoogleAdsAPIError",
    "RateLimitError",
    "AuthenticationError",
    "retry_with_backoff"
]