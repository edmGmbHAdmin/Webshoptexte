"""
Keyword Research Module

This module provides high-level keyword research functionality using the
Google Keyword Planner API, with specific optimizations for the German market
and e-commerce applications.
"""

import logging
from typing import List, Dict, Any, Optional, Set, Tuple
from datetime import datetime, date
from dataclasses import dataclass
import re

from .client import GoogleKeywordClient
from .data_models import (
    KeywordIdea,
    KeywordMetrics,
    SearchVolumeData,
    CompetitionLevel
)
from .german_processor import GermanKeywordProcessor
from .error_handling import GoogleAdsAPIError, retry_with_backoff

logger = logging.getLogger(__name__)


class KeywordResearcher:
    """
    High-level keyword research interface for Google Keyword Planner.
    
    Provides methods for:
    - Keyword idea generation
    - Search volume analysis
    - Competition metrics
    - German market optimization
    - E-commerce specific features
    """
    
    def __init__(
        self,
        client: GoogleKeywordClient,
        include_adult_keywords: bool = False,
        keyword_plan_network: str = "GOOGLE_SEARCH_AND_PARTNERS"
    ):
        """
        Initialize Keyword Researcher.
        
        Args:
            client: GoogleKeywordClient instance
            include_adult_keywords: Whether to include adult keywords
            keyword_plan_network: Network for keyword data (GOOGLE_SEARCH or GOOGLE_SEARCH_AND_PARTNERS)
        """
        self.client = client
        self.include_adult_keywords = include_adult_keywords
        self.keyword_plan_network = keyword_plan_network
        self.german_processor = GermanKeywordProcessor()
        
        # Get service references
        self.keyword_idea_service = client.get_service("KeywordPlanIdeaService")
        self.keyword_plan_service = client.get_service("KeywordPlanService")
    
    @retry_with_backoff(max_retries=3)
    def generate_keyword_ideas(
        self,
        seed_keywords: List[str] = None,
        seed_urls: List[str] = None,
        location_ids: List[str] = None,
        language_id: str = None,
        max_results: int = 100,
        include_variations: bool = True
    ) -> List[KeywordIdea]:
        """
        Generate keyword ideas from seed keywords or URLs.
        
        Args:
            seed_keywords: List of seed keywords (at least one of seed_keywords or seed_urls required)
            seed_urls: List of seed URLs for keyword extraction
            location_ids: List of geo target IDs (default: Germany)
            language_id: Language constant ID (default: German)
            max_results: Maximum number of results to return
            include_variations: Include German-specific variations
            
        Returns:
            List of KeywordIdea objects with metrics
        """
        if not seed_keywords and not seed_urls:
            raise ValueError("At least one seed keyword or URL is required")
        
        # Use defaults if not provided
        location_ids = location_ids or self.client.default_location_ids
        language_id = language_id or self.client.default_language_id
        
        # Generate German variations if requested
        if include_variations and seed_keywords:
            expanded_keywords = []
            for keyword in seed_keywords:
                expanded_keywords.extend(
                    self.german_processor.generate_variations(keyword)
                )
            seed_keywords = list(set(expanded_keywords))
        
        try:
            # Build the request
            request = self._build_keyword_ideas_request(
                seed_keywords=seed_keywords,
                seed_urls=seed_urls,
                location_ids=location_ids,
                language_id=language_id
            )
            
            # Execute the request
            response = self.keyword_idea_service.generate_keyword_ideas(
                request=request
            )
            
            # Process results
            keyword_ideas = []
            for idea in response.results[:max_results]:
                keyword_idea = self._process_keyword_idea(idea)
                if keyword_idea:
                    keyword_ideas.append(keyword_idea)
            
            logger.info(f"Generated {len(keyword_ideas)} keyword ideas")
            return keyword_ideas
            
        except Exception as e:
            logger.error(f"Failed to generate keyword ideas: {str(e)}")
            raise GoogleAdsAPIError(f"Keyword generation failed: {str(e)}")
    
    def get_search_volume_data(
        self,
        keywords: List[str],
        location_ids: List[str] = None,
        language_id: str = None
    ) -> Dict[str, SearchVolumeData]:
        """
        Get detailed search volume data for specific keywords.
        
        Args:
            keywords: List of keywords to analyze
            location_ids: List of geo target IDs
            language_id: Language constant ID
            
        Returns:
            Dictionary mapping keywords to SearchVolumeData
        """
        if not keywords:
            return {}
        
        # Limit to 10,000 keywords per request
        if len(keywords) > 10000:
            logger.warning(f"Truncating keyword list from {len(keywords)} to 10,000")
            keywords = keywords[:10000]
        
        location_ids = location_ids or self.client.default_location_ids
        language_id = language_id or self.client.default_language_id
        
        try:
            # Generate keyword ideas with these specific keywords
            ideas = self.generate_keyword_ideas(
                seed_keywords=keywords,
                location_ids=location_ids,
                language_id=language_id,
                max_results=len(keywords),
                include_variations=False  # Don't expand for volume data
            )
            
            # Map results
            volume_data = {}
            for idea in ideas:
                volume_data[idea.keyword_text] = SearchVolumeData(
                    avg_monthly_searches=idea.metrics.avg_monthly_searches,
                    monthly_search_volumes=idea.metrics.monthly_search_volumes,
                    competition=idea.metrics.competition,
                    competition_index=idea.metrics.competition_index,
                    low_top_of_page_bid_micros=idea.metrics.low_top_of_page_bid_micros,
                    high_top_of_page_bid_micros=idea.metrics.high_top_of_page_bid_micros
                )
            
            return volume_data
            
        except Exception as e:
            logger.error(f"Failed to get search volume data: {str(e)}")
            raise GoogleAdsAPIError(f"Search volume retrieval failed: {str(e)}")
    
    def analyze_product_keywords(
        self,
        product_name: str,
        product_category: str = None,
        product_url: str = None,
        max_results: int = 50
    ) -> Dict[str, Any]:
        """
        Analyze keywords for a specific product (e-commerce focused).
        
        Args:
            product_name: Name of the product
            product_category: Product category for context
            product_url: Product page URL for analysis
            max_results: Maximum keywords to return
            
        Returns:
            Dictionary with categorized keyword suggestions
        """
        # Build seed keywords
        seed_keywords = [product_name]
        
        # Add category-based seeds
        if product_category:
            seed_keywords.extend([
                f"{product_name} {product_category}",
                f"{product_category} {product_name}",
                product_category
            ])
        
        # Add German e-commerce specific terms
        ecommerce_modifiers = [
            "kaufen", "online", "shop", "günstig", "bestellen",
            "preisvergleich", "test", "erfahrungen", "bewertung"
        ]
        
        for modifier in ecommerce_modifiers:
            seed_keywords.append(f"{product_name} {modifier}")
        
        # Generate ideas
        seed_urls = [product_url] if product_url else []
        ideas = self.generate_keyword_ideas(
            seed_keywords=seed_keywords,
            seed_urls=seed_urls,
            max_results=max_results * 2  # Get more to filter
        )
        
        # Categorize results
        categorized = {
            "primary_keywords": [],
            "long_tail_keywords": [],
            "commercial_keywords": [],
            "informational_keywords": [],
            "brand_keywords": [],
            "competitor_keywords": []
        }
        
        # Commercial intent indicators
        commercial_terms = {
            "kaufen", "bestellen", "shop", "online", "günstig",
            "preis", "kosten", "angebot", "rabatt", "versand"
        }
        
        # Informational intent indicators
        info_terms = {
            "was ist", "wie", "warum", "test", "vergleich",
            "erfahrung", "bewertung", "anleitung", "ratgeber"
        }
        
        for idea in ideas[:max_results]:
            keyword = idea.keyword_text.lower()
            
            # Categorize by length
            word_count = len(keyword.split())
            if word_count <= 2:
                categorized["primary_keywords"].append(idea)
            elif word_count >= 4:
                categorized["long_tail_keywords"].append(idea)
            
            # Categorize by intent
            if any(term in keyword for term in commercial_terms):
                categorized["commercial_keywords"].append(idea)
            elif any(term in keyword for term in info_terms):
                categorized["informational_keywords"].append(idea)
            
            # Check for brand mentions (simplified)
            if product_name.lower() in keyword:
                categorized["brand_keywords"].append(idea)
        
        # Calculate summary statistics
        all_ideas = ideas[:max_results]
        avg_search_volume = sum(
            idea.metrics.avg_monthly_searches for idea in all_ideas
        ) / len(all_ideas) if all_ideas else 0
        
        high_competition_count = sum(
            1 for idea in all_ideas 
            if idea.metrics.competition == CompetitionLevel.HIGH
        )
        
        return {
            "product_name": product_name,
            "total_keywords": len(all_ideas),
            "categorized_keywords": categorized,
            "summary": {
                "avg_search_volume": avg_search_volume,
                "high_competition_percentage": (high_competition_count / len(all_ideas) * 100) if all_ideas else 0,
                "top_keywords": all_ideas[:10]  # Top 10 by relevance
            }
        }
    
    def find_keyword_gaps(
        self,
        competitor_urls: List[str],
        your_keywords: List[str],
        max_results: int = 50
    ) -> List[KeywordIdea]:
        """
        Find keyword opportunities by analyzing competitor URLs.
        
        Args:
            competitor_urls: List of competitor URLs to analyze
            your_keywords: Your current keyword list
            max_results: Maximum gap keywords to return
            
        Returns:
            List of keyword opportunities not in your list
        """
        if not competitor_urls:
            raise ValueError("At least one competitor URL is required")
        
        # Get competitor keywords
        competitor_ideas = self.generate_keyword_ideas(
            seed_urls=competitor_urls,
            max_results=max_results * 3
        )
        
        # Normalize your keywords for comparison
        your_keywords_normalized = {
            self._normalize_keyword(kw) for kw in your_keywords
        }
        
        # Find gaps
        keyword_gaps = []
        for idea in competitor_ideas:
            normalized = self._normalize_keyword(idea.keyword_text)
            if normalized not in your_keywords_normalized:
                keyword_gaps.append(idea)
        
        # Sort by search volume and return top results
        keyword_gaps.sort(
            key=lambda x: x.metrics.avg_monthly_searches,
            reverse=True
        )
        
        return keyword_gaps[:max_results]
    
    def get_seasonal_trends(
        self,
        keywords: List[str],
        location_ids: List[str] = None
    ) -> Dict[str, List[Tuple[str, int]]]:
        """
        Get seasonal search trends for keywords.
        
        Args:
            keywords: List of keywords to analyze
            location_ids: Geo targets for analysis
            
        Returns:
            Dictionary mapping keywords to monthly search volumes
        """
        volume_data = self.get_search_volume_data(keywords, location_ids)
        
        seasonal_trends = {}
        for keyword, data in volume_data.items():
            if data.monthly_search_volumes:
                # Extract month and volume pairs
                monthly_data = []
                for month_data in data.monthly_search_volumes:
                    month = f"{month_data.year}-{month_data.month:02d}"
                    volume = month_data.monthly_searches
                    monthly_data.append((month, volume))
                
                seasonal_trends[keyword] = monthly_data
        
        return seasonal_trends
    
    def _build_keyword_ideas_request(
        self,
        seed_keywords: List[str] = None,
        seed_urls: List[str] = None,
        location_ids: List[str] = None,
        language_id: str = None
    ):
        """Build the keyword ideas request object."""
        request = self.client._client.get_type("GenerateKeywordIdeasRequest")
        request.customer_id = self.client.customer_id
        
        # Set targeting
        request.language = f"languageConstants/{language_id}"
        for location_id in location_ids:
            request.geo_target_constants.append(f"geoTargetConstants/{location_id}")
        
        # Set network
        request.keyword_plan_network = getattr(
            self.client._client.enums.KeywordPlanNetworkEnum,
            self.keyword_plan_network
        )
        
        # Set adult keyword filter
        request.include_adult_keywords = self.include_adult_keywords
        
        # Add seed keywords
        if seed_keywords:
            request.keyword_seed.keywords.extend(seed_keywords)
        
        # Add seed URLs
        if seed_urls:
            request.url_seed.url = seed_urls[0]  # API accepts one URL at a time
        
        return request
    
    def _process_keyword_idea(self, idea) -> Optional[KeywordIdea]:
        """Process a raw keyword idea from the API response."""
        try:
            # Extract keyword text
            keyword_text = idea.text.value if hasattr(idea.text, 'value') else str(idea.text)
            
            # Extract metrics
            metrics = idea.keyword_idea_metrics
            
            # Build monthly search volume data
            monthly_volumes = []
            if hasattr(metrics, 'monthly_search_volumes'):
                for month_data in metrics.monthly_search_volumes:
                    monthly_volumes.append({
                        'year': month_data.year,
                        'month': month_data.month,
                        'monthly_searches': month_data.monthly_searches
                    })
            
            # Create KeywordMetrics object
            keyword_metrics = KeywordMetrics(
                avg_monthly_searches=metrics.avg_monthly_searches or 0,
                monthly_search_volumes=monthly_volumes,
                competition=self._parse_competition_level(metrics.competition),
                competition_index=metrics.competition_index or 0,
                low_top_of_page_bid_micros=metrics.low_top_of_page_bid_micros or 0,
                high_top_of_page_bid_micros=metrics.high_top_of_page_bid_micros or 0
            )
            
            # Create KeywordIdea object
            return KeywordIdea(
                keyword_text=keyword_text,
                metrics=keyword_metrics,
                relevance_score=self._calculate_relevance_score(keyword_metrics)
            )
            
        except Exception as e:
            logger.warning(f"Failed to process keyword idea: {str(e)}")
            return None
    
    def _parse_competition_level(self, competition) -> CompetitionLevel:
        """Parse competition level from API response."""
        if hasattr(competition, 'name'):
            competition_name = competition.name
        else:
            competition_name = str(competition)
        
        competition_map = {
            'LOW': CompetitionLevel.LOW,
            'MEDIUM': CompetitionLevel.MEDIUM,
            'HIGH': CompetitionLevel.HIGH,
            'UNSPECIFIED': CompetitionLevel.UNSPECIFIED
        }
        
        return competition_map.get(competition_name, CompetitionLevel.UNSPECIFIED)
    
    def _calculate_relevance_score(self, metrics: KeywordMetrics) -> float:
        """
        Calculate a relevance score based on multiple factors.
        
        Score considers:
        - Search volume (higher is better)
        - Competition (lower is better for organic)
        - CPC (higher indicates commercial value)
        
        Returns:
            Float between 0 and 100
        """
        score = 0.0
        
        # Search volume component (0-40 points)
        if metrics.avg_monthly_searches > 0:
            volume_score = min(40, (metrics.avg_monthly_searches / 1000) * 10)
            score += volume_score
        
        # Competition component (0-30 points)
        competition_scores = {
            CompetitionLevel.LOW: 30,
            CompetitionLevel.MEDIUM: 20,
            CompetitionLevel.HIGH: 10,
            CompetitionLevel.UNSPECIFIED: 15
        }
        score += competition_scores.get(metrics.competition, 15)
        
        # CPC component (0-30 points)
        if metrics.high_top_of_page_bid_micros > 0:
            # Convert micros to currency
            high_cpc = metrics.high_top_of_page_bid_micros / 1_000_000
            cpc_score = min(30, high_cpc * 10)
            score += cpc_score
        
        return round(score, 2)
    
    def _normalize_keyword(self, keyword: str) -> str:
        """Normalize keyword for comparison."""
        # Convert to lowercase
        normalized = keyword.lower()
        
        # Remove extra spaces
        normalized = ' '.join(normalized.split())
        
        # Remove special characters but keep German umlauts
        normalized = re.sub(r'[^\w\säöüßÄÖÜ]', ' ', normalized)
        
        return normalized.strip()