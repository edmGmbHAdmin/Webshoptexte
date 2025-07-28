"""
Error Handling Module for Google Keyword Planner API

This module provides comprehensive error handling, retry logic, and
exception management for Google Ads API operations.
"""

import logging
import time
from typing import Callable, Any, Optional, Dict, Type
from functools import wraps
from enum import Enum
import random

from google.ads.googleads.errors import GoogleAdsException

logger = logging.getLogger(__name__)


class ErrorCategory(Enum):
    """Categories of errors for handling strategies."""
    AUTHENTICATION = "authentication"
    RATE_LIMIT = "rate_limit"
    PERMISSION = "permission"
    INVALID_REQUEST = "invalid_request"
    TRANSIENT = "transient"
    UNKNOWN = "unknown"


class GoogleAdsAPIError(Exception):
    """Base exception for Google Ads API errors."""
    
    def __init__(self, message: str, error_code: Optional[str] = None, details: Optional[Dict] = None):
        super().__init__(message)
        self.error_code = error_code
        self.details = details or {}
        self.timestamp = time.time()


class AuthenticationError(GoogleAdsAPIError):
    """Raised when authentication fails."""
    pass


class RateLimitError(GoogleAdsAPIError):
    """Raised when API rate limits are exceeded."""
    
    def __init__(self, message: str, retry_after: Optional[int] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class PermissionError(GoogleAdsAPIError):
    """Raised when the user lacks necessary permissions."""
    pass


class InvalidRequestError(GoogleAdsAPIError):
    """Raised when the API request is invalid."""
    pass


class QuotaExceededError(GoogleAdsAPIError):
    """Raised when API quota is exceeded."""
    pass


# Error code mappings
ERROR_CODE_MAPPING = {
    # Authentication errors
    "AUTHENTICATION_ERROR": AuthenticationError,
    "OAUTH_TOKEN_INVALID": AuthenticationError,
    "OAUTH_TOKEN_EXPIRED": AuthenticationError,
    "OAUTH_TOKEN_DISABLED": AuthenticationError,
    "OAUTH_TOKEN_REVOKED": AuthenticationError,
    
    # Rate limit errors
    "RATE_EXCEEDED": RateLimitError,
    "RESOURCE_EXHAUSTED": RateLimitError,
    "RESOURCE_TEMPORARILY_EXHAUSTED": RateLimitError,
    
    # Permission errors
    "AUTHORIZATION_ERROR": PermissionError,
    "USER_PERMISSION_DENIED": PermissionError,
    "CUSTOMER_NOT_ENABLED": PermissionError,
    "DEVELOPER_TOKEN_NOT_APPROVED": PermissionError,
    
    # Quota errors
    "QUOTA_ERROR": QuotaExceededError,
    "QUOTA_EXCEEDED": QuotaExceededError,
    
    # Invalid request errors
    "INVALID_ARGUMENT": InvalidRequestError,
    "INVALID_CUSTOMER_ID": InvalidRequestError,
    "REQUEST_ERROR": InvalidRequestError,
}


def categorize_error(error_code: str) -> ErrorCategory:
    """
    Categorize an error code for appropriate handling.
    
    Args:
        error_code: Google Ads API error code
        
    Returns:
        ErrorCategory enum value
    """
    error_categories = {
        ErrorCategory.AUTHENTICATION: [
            "AUTHENTICATION_ERROR", "OAUTH_TOKEN_INVALID", 
            "OAUTH_TOKEN_EXPIRED", "OAUTH_TOKEN_DISABLED"
        ],
        ErrorCategory.RATE_LIMIT: [
            "RATE_EXCEEDED", "RESOURCE_EXHAUSTED",
            "RESOURCE_TEMPORARILY_EXHAUSTED"
        ],
        ErrorCategory.PERMISSION: [
            "AUTHORIZATION_ERROR", "USER_PERMISSION_DENIED",
            "CUSTOMER_NOT_ENABLED", "DEVELOPER_TOKEN_NOT_APPROVED"
        ],
        ErrorCategory.INVALID_REQUEST: [
            "INVALID_ARGUMENT", "INVALID_CUSTOMER_ID",
            "REQUEST_ERROR", "INVALID_ENUM_VALUE"
        ],
        ErrorCategory.TRANSIENT: [
            "INTERNAL_ERROR", "TRANSIENT_ERROR",
            "CONCURRENT_MODIFICATION", "DATABASE_ERROR"
        ]
    }
    
    for category, codes in error_categories.items():
        if error_code in codes:
            return category
    
    return ErrorCategory.UNKNOWN


def should_retry(error: Exception) -> bool:
    """
    Determine if an error should trigger a retry.
    
    Args:
        error: The exception that occurred
        
    Returns:
        Boolean indicating if retry is appropriate
    """
    if isinstance(error, GoogleAdsException):
        # Extract error codes from the exception
        for failure_error in error.failure.errors:
            error_code = failure_error.error_code.name
            category = categorize_error(error_code)
            
            # Retry for transient and rate limit errors
            if category in [ErrorCategory.TRANSIENT, ErrorCategory.RATE_LIMIT]:
                return True
    
    # Retry for specific custom errors
    if isinstance(error, (RateLimitError, QuotaExceededError)):
        return True
    
    # Don't retry for authentication, permission, or invalid request errors
    if isinstance(error, (AuthenticationError, PermissionError, InvalidRequestError)):
        return False
    
    return False


def calculate_backoff_time(
    attempt: int,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    jitter: bool = True
) -> float:
    """
    Calculate exponential backoff time with optional jitter.
    
    Args:
        attempt: Current retry attempt number (0-based)
        base_delay: Base delay in seconds
        max_delay: Maximum delay in seconds
        jitter: Whether to add random jitter
        
    Returns:
        Delay time in seconds
    """
    # Exponential backoff: base_delay * 2^attempt
    delay = min(base_delay * (2 ** attempt), max_delay)
    
    if jitter:
        # Add random jitter (±25% of delay)
        jitter_range = delay * 0.25
        delay = delay + random.uniform(-jitter_range, jitter_range)
    
    return max(0, delay)


def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exceptions: tuple = (Exception,),
    on_retry: Optional[Callable] = None
):
    """
    Decorator for retrying functions with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay between retries
        max_delay: Maximum delay between retries
        exceptions: Tuple of exceptions to catch
        on_retry: Optional callback function called on each retry
        
    Returns:
        Decorated function with retry logic
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                    
                except exceptions as e:
                    last_exception = e
                    
                    # Check if we should retry
                    if not should_retry(e) or attempt == max_retries:
                        raise
                    
                    # Calculate backoff time
                    delay = calculate_backoff_time(attempt, base_delay, max_delay)
                    
                    # Log retry attempt
                    logger.warning(
                        f"Retry attempt {attempt + 1}/{max_retries} for {func.__name__} "
                        f"after {delay:.2f}s delay. Error: {str(e)}"
                    )
                    
                    # Call retry callback if provided
                    if on_retry:
                        on_retry(attempt, e, delay)
                    
                    # Wait before retry
                    time.sleep(delay)
            
            # This should not be reached, but just in case
            if last_exception:
                raise last_exception
                
        return wrapper
    return decorator


def handle_google_ads_exception(exception: GoogleAdsException) -> None:
    """
    Handle Google Ads API exceptions with detailed error information.
    
    Args:
        exception: GoogleAdsException instance
        
    Raises:
        Appropriate custom exception based on error type
    """
    error_details = []
    error_codes = []
    
    # Extract all error details
    for error in exception.failure.errors:
        error_code = error.error_code.name if hasattr(error.error_code, 'name') else 'UNKNOWN'
        error_codes.append(error_code)
        
        error_detail = {
            'error_code': error_code,
            'message': error.message,
            'trigger': getattr(error, 'trigger', None),
            'location': []
        }
        
        # Extract field path information
        if hasattr(error, 'location'):
            for field_path_element in error.location.field_path_elements:
                error_detail['location'].append(field_path_element.field_name)
        
        error_details.append(error_detail)
    
    # Log detailed error information
    logger.error(f"Google Ads API error: {error_details}")
    
    # Determine the primary error type
    primary_error_code = error_codes[0] if error_codes else 'UNKNOWN'
    exception_class = ERROR_CODE_MAPPING.get(primary_error_code, GoogleAdsAPIError)
    
    # Create error message
    error_message = f"Google Ads API error: {', '.join(error_codes)}"
    if error_details:
        error_message += f" - {error_details[0]['message']}"
    
    # Raise appropriate exception
    raise exception_class(
        message=error_message,
        error_code=primary_error_code,
        details={'errors': error_details, 'request_id': exception.request_id}
    )


class ErrorHandler:
    """
    Centralized error handler for Google Ads API operations.
    
    Provides methods for:
    - Error logging and reporting
    - Error recovery strategies
    - Metric collection for errors
    """
    
    def __init__(self, enable_metrics: bool = True):
        """
        Initialize error handler.
        
        Args:
            enable_metrics: Whether to collect error metrics
        """
        self.enable_metrics = enable_metrics
        self.error_counts: Dict[str, int] = {}
        self.last_errors: Dict[str, float] = {}
    
    def handle_error(self, error: Exception, context: Dict[str, Any] = None) -> None:
        """
        Handle an error with logging and metrics.
        
        Args:
            error: The exception that occurred
            context: Additional context information
        """
        error_type = type(error).__name__
        error_code = getattr(error, 'error_code', 'UNKNOWN')
        
        # Update metrics
        if self.enable_metrics:
            self.error_counts[error_code] = self.error_counts.get(error_code, 0) + 1
            self.last_errors[error_code] = time.time()
        
        # Log error with context
        log_message = f"Error occurred: {error_type} - {str(error)}"
        if context:
            log_message += f" | Context: {context}"
        
        logger.error(log_message, exc_info=True)
    
    def get_error_rate(self, error_code: str, window_seconds: int = 300) -> float:
        """
        Get error rate for a specific error code.
        
        Args:
            error_code: Error code to check
            window_seconds: Time window in seconds
            
        Returns:
            Errors per minute in the time window
        """
        if error_code not in self.error_counts:
            return 0.0
        
        last_error_time = self.last_errors.get(error_code, 0)
        if time.time() - last_error_time > window_seconds:
            return 0.0
        
        # Simple rate calculation (could be enhanced with time-series data)
        return self.error_counts[error_code] / (window_seconds / 60)
    
    def should_circuit_break(self, error_code: str, threshold: float = 10.0) -> bool:
        """
        Determine if circuit breaker should activate.
        
        Args:
            error_code: Error code to check
            threshold: Error rate threshold (errors per minute)
            
        Returns:
            Boolean indicating if circuit should break
        """
        return self.get_error_rate(error_code) > threshold
    
    def reset_metrics(self) -> None:
        """Reset error metrics."""
        self.error_counts.clear()
        self.last_errors.clear()


# Global error handler instance
error_handler = ErrorHandler()


def with_error_handling(
    fallback_value: Any = None,
    log_errors: bool = True,
    raise_on_error: bool = True
):
    """
    Decorator for adding error handling to functions.
    
    Args:
        fallback_value: Value to return on error (if not raising)
        log_errors: Whether to log errors
        raise_on_error: Whether to re-raise exceptions
        
    Returns:
        Decorated function with error handling
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if log_errors:
                    error_handler.handle_error(e, {'function': func.__name__})
                
                if raise_on_error:
                    raise
                
                return fallback_value
                
        return wrapper
    return decorator