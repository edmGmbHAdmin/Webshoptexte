"""
Rate Limiter for Google Ads API

This module implements rate limiting and request throttling for the
Google Ads API to prevent exceeding quotas and ensure stable operation.
"""

import time
import threading
from typing import Callable, Any, Optional, Dict
from functools import wraps
from collections import deque
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Token bucket rate limiter for API requests.
    
    Implements:
    - Token bucket algorithm for rate limiting
    - Exponential backoff for retries
    - Request queuing
    - Quota tracking
    """
    
    def __init__(
        self,
        requests_per_second: float = 10.0,
        burst_size: int = 20,
        max_retries: int = 5,
        base_delay: float = 5.0
    ):
        """
        Initialize rate limiter.
        
        Args:
            requests_per_second: Sustained request rate
            burst_size: Maximum burst capacity
            max_retries: Maximum retry attempts
            base_delay: Base delay for exponential backoff
        """
        self.requests_per_second = requests_per_second
        self.burst_size = burst_size
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = 60.0
        
        # Token bucket implementation
        self.tokens = float(burst_size)
        self.max_tokens = float(burst_size)
        self.refill_rate = requests_per_second
        self.last_refill = time.time()
        
        # Thread safety
        self.lock = threading.Lock()
        
        # Request history for monitoring
        self.request_history = deque(maxlen=1000)
        
        # Quota tracking
        self.daily_requests = 0
        self.daily_reset_time = self._next_daily_reset()
    
    def _refill_tokens(self):
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_refill
        
        # Add tokens based on refill rate
        tokens_to_add = elapsed * self.refill_rate
        self.tokens = min(self.tokens + tokens_to_add, self.max_tokens)
        self.last_refill = now
    
    def _next_daily_reset(self) -> datetime:
        """Calculate next daily quota reset time (midnight UTC)."""
        tomorrow = datetime.utcnow().date() + timedelta(days=1)
        return datetime.combine(tomorrow, datetime.min.time())
    
    def acquire_token(self, tokens: int = 1, timeout: float = None) -> bool:
        """
        Acquire tokens for making requests.
        
        Args:
            tokens: Number of tokens to acquire
            timeout: Maximum time to wait for tokens
            
        Returns:
            True if tokens acquired, False if timeout
        """
        start_time = time.time()
        
        while True:
            with self.lock:
                self._refill_tokens()
                
                # Check daily quota reset
                if datetime.utcnow() >= self.daily_reset_time:
                    self.daily_requests = 0
                    self.daily_reset_time = self._next_daily_reset()
                
                if self.tokens >= tokens:
                    self.tokens -= tokens
                    self.daily_requests += tokens
                    
                    # Record request
                    self.request_history.append({
                        'timestamp': time.time(),
                        'tokens': tokens
                    })
                    
                    return True
            
            # Check timeout
            if timeout and (time.time() - start_time) >= timeout:
                return False
            
            # Wait before retry
            time.sleep(0.1)
    
    def with_retry(self, func: Callable) -> Callable:
        """
        Decorator for functions with rate limiting and retry.
        
        Args:
            func: Function to wrap
            
        Returns:
            Wrapped function with rate limiting
        """
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(self.max_retries):
                try:
                    # Acquire token before making request
                    if not self.acquire_token(timeout=30):
                        raise TimeoutError("Failed to acquire rate limit token")
                    
                    # Execute function
                    result = func(*args, **kwargs)
                    
                    # Log successful request
                    logger.debug(f"Request successful for {func.__name__}")
                    
                    return result
                    
                except Exception as e:
                    last_exception = e
                    
                    # Check if it's a rate limit error
                    if self._is_rate_limit_error(e):
                        # Calculate backoff delay
                        delay = min(
                            self.base_delay * (2 ** attempt),
                            self.max_delay
                        )
                        
                        logger.warning(
                            f"Rate limit hit for {func.__name__}, "
                            f"retry {attempt + 1}/{self.max_retries} "
                            f"after {delay:.1f}s"
                        )
                        
                        time.sleep(delay)
                    else:
                        # Non-rate limit error, don't retry
                        raise
            
            # Max retries exceeded
            if last_exception:
                logger.error(f"Max retries exceeded for {func.__name__}")
                raise last_exception
                
        return wrapper
    
    def _is_rate_limit_error(self, exception: Exception) -> bool:
        """Check if exception is rate limit related."""
        rate_limit_indicators = [
            "RATE_EXCEEDED",
            "RESOURCE_EXHAUSTED",
            "QUOTA_ERROR",
            "429",  # HTTP 429 Too Many Requests
            "rate limit",
            "quota exceeded"
        ]
        
        error_str = str(exception).lower()
        return any(indicator.lower() in error_str for indicator in rate_limit_indicators)
    
    def get_current_rate(self) -> float:
        """
        Get current request rate (requests per second).
        
        Returns:
            Current request rate
        """
        now = time.time()
        recent_requests = [
            req for req in self.request_history
            if now - req['timestamp'] < 60  # Last minute
        ]
        
        if not recent_requests:
            return 0.0
        
        total_tokens = sum(req['tokens'] for req in recent_requests)
        duration = now - recent_requests[0]['timestamp']
        
        return total_tokens / duration if duration > 0 else 0.0
    
    def get_quota_usage(self) -> Dict[str, Any]:
        """
        Get current quota usage statistics.
        
        Returns:
            Dictionary with quota information
        """
        with self.lock:
            return {
                'daily_requests': self.daily_requests,
                'daily_limit': 15000,  # Google Ads API daily limit
                'daily_remaining': 15000 - self.daily_requests,
                'daily_percentage': (self.daily_requests / 15000) * 100,
                'current_tokens': self.tokens,
                'max_tokens': self.max_tokens,
                'current_rate': self.get_current_rate(),
                'next_reset': self.daily_reset_time.isoformat()
            }
    
    def is_quota_critical(self, threshold: float = 0.9) -> bool:
        """
        Check if quota usage is critical.
        
        Args:
            threshold: Percentage threshold (0.9 = 90%)
            
        Returns:
            True if quota usage exceeds threshold
        """
        usage = self.get_quota_usage()
        return usage['daily_percentage'] >= (threshold * 100)
    
    def reset_daily_quota(self):
        """Manually reset daily quota (for testing)."""
        with self.lock:
            self.daily_requests = 0
            self.daily_reset_time = self._next_daily_reset()


class AdaptiveRateLimiter(RateLimiter):
    """
    Adaptive rate limiter that adjusts based on API responses.
    
    Automatically adjusts rate based on:
    - Error rates
    - Response times
    - Quota warnings
    """
    
    def __init__(self, *args, **kwargs):
        """Initialize adaptive rate limiter."""
        super().__init__(*args, **kwargs)
        
        # Adaptive parameters
        self.min_rate = 1.0  # Minimum requests per second
        self.max_rate = kwargs.get('requests_per_second', 10.0)
        self.adjustment_factor = 0.1  # Rate adjustment step
        
        # Performance tracking
        self.response_times = deque(maxlen=100)
        self.error_count = 0
        self.success_count = 0
        
        # Start adjustment thread
        self._start_adjustment_thread()
    
    def _start_adjustment_thread(self):
        """Start background thread for rate adjustment."""
        def adjust_rate():
            while True:
                time.sleep(30)  # Adjust every 30 seconds
                self._adjust_rate()
        
        thread = threading.Thread(target=adjust_rate, daemon=True)
        thread.start()
    
    def _adjust_rate(self):
        """Adjust rate based on performance metrics."""
        with self.lock:
            total_requests = self.error_count + self.success_count
            
            if total_requests == 0:
                return
            
            error_rate = self.error_count / total_requests
            
            # Adjust based on error rate
            if error_rate > 0.1:  # More than 10% errors
                # Decrease rate
                self.requests_per_second = max(
                    self.min_rate,
                    self.requests_per_second * (1 - self.adjustment_factor)
                )
                logger.info(f"Decreased rate to {self.requests_per_second:.1f} rps due to errors")
                
            elif error_rate < 0.01 and self.requests_per_second < self.max_rate:
                # Increase rate if low error rate
                self.requests_per_second = min(
                    self.max_rate,
                    self.requests_per_second * (1 + self.adjustment_factor)
                )
                logger.info(f"Increased rate to {self.requests_per_second:.1f} rps")
            
            # Reset counters
            self.error_count = 0
            self.success_count = 0
            
            # Adjust refill rate
            self.refill_rate = self.requests_per_second
    
    def record_response(self, success: bool, response_time: float = None):
        """
        Record API response for adaptive adjustment.
        
        Args:
            success: Whether request was successful
            response_time: Response time in seconds
        """
        with self.lock:
            if success:
                self.success_count += 1
            else:
                self.error_count += 1
            
            if response_time:
                self.response_times.append(response_time)
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        with self.lock:
            total_requests = self.error_count + self.success_count
            
            avg_response_time = (
                sum(self.response_times) / len(self.response_times)
                if self.response_times else 0
            )
            
            return {
                'current_rate': self.requests_per_second,
                'total_requests': total_requests,
                'success_rate': (self.success_count / total_requests * 100) if total_requests > 0 else 0,
                'error_rate': (self.error_count / total_requests * 100) if total_requests > 0 else 0,
                'avg_response_time': avg_response_time,
                'quota_usage': self.get_quota_usage()
            }