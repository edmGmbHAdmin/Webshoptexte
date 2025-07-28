"""
Modul: Keyword Researcher Agent
Beschreibung: Agent für die Keyword-Recherche und SEO-Optimierung mit Google Keyword Planner API
Autor: Lead Developer Coordinator
Datum: 2025-07-28
Version: 1.0.0
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import json
from collections import defaultdict

from src.core.agent_base import BaseAgent, AgentStatus
from src.integrations.google_keyword_planner.client import GoogleKeywordClient
from src.integrations.google_keyword_planner.keyword_research import KeywordResearchService
from src.integrations.google_keyword_planner.german_processor import GermanKeywordProcessor
from src.integrations.google_keyword_planner.error_handling import (
    GoogleAdsAPIError,
    AuthenticationError,
    RateLimitError
)

logger = logging.getLogger(__name__)


class KeywordResearcherAgent(BaseAgent):
    """
    Agent für die Keyword-Recherche und SEO-Optimierung.
    
    Dieser Agent:
    - Führt Keyword-Recherchen über Google Keyword Planner durch
    - Analysiert Suchvolumen und Wettbewerb
    - Generiert Keyword-Variationen für deutsche Märkte
    - Erstellt Keyword-Cluster für Produktgruppen
    - Identifiziert Long-Tail Keywords
    """
    
    def __init__(self, agent_id: str, name: str, config: Dict[str, Any]):
        """
        Initialize Keyword Researcher Agent.
        
        Args:
            agent_id: Unique agent identifier
            name: Human-readable agent name
            config: Agent configuration including API credentials
        """
        super().__init__(agent_id, name, config)
        
        # Initialize components
        self.keyword_client = None
        self.research_service = None
        self.german_processor = GermanKeywordProcessor()
        
        # Configuration
        self.settings = self.get_settings()
        self.min_search_volume = self.settings.get('min_search_volume', 100)
        self.max_competition = self.settings.get('max_competition_score', 0.7)
        self.keywords_per_product = self.settings.get('keywords_per_product', 5)
        self.include_related = self.settings.get('include_related_keywords', True)
        
        # Cache for API results
        self.keyword_cache = {}
        self.cache_ttl = 3600  # 1 hour
        
        # Statistics
        self.api_calls_made = 0
        self.keywords_researched = 0
        self.cache_hits = 0
        
    async def initialize_api_client(self) -> None:
        """
        Initialize Google Keyword Planner API client.
        
        Raises:
            AuthenticationError: If API authentication fails
        """
        try:
            # Get API credentials from config
            customer_id = self.settings.get('google_ads_customer_id')
            config_path = self.settings.get('google_ads_config_path')
            
            # Initialize client
            self.keyword_client = GoogleKeywordClient(
                config_path=config_path,
                customer_id=customer_id
            )
            
            # Validate connection
            if not self.keyword_client.validate_connection():
                raise AuthenticationError("Failed to validate API connection")
            
            # Initialize research service
            self.research_service = KeywordResearchService(self.keyword_client)
            
            logger.info(f"Successfully initialized Google Keyword Planner API for {self.agent_id}")
            
        except Exception as e:
            logger.error(f"Failed to initialize API client: {str(e)}")
            raise AuthenticationError(f"API initialization failed: {str(e)}")
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process keyword research task.
        
        Args:
            task: Task dictionary containing:
                - product_data: Product information
                - category: Product category
                - existing_keywords: Any existing keywords
                - research_type: Type of research (main, related, competitor)
                
        Returns:
            Dictionary with keyword research results
        """
        logger.info(f"Processing keyword research task: {task.get('id', 'unknown')}")
        
        try:
            # Ensure API client is initialized
            if not self.keyword_client:
                await self.initialize_api_client()
            
            # Extract task data
            product_data = task.get('product_data', {})
            category = task.get('category', '')
            existing_keywords = task.get('existing_keywords', [])
            research_type = task.get('research_type', 'main')
            
            # Perform keyword research based on type
            if research_type == 'main':
                results = await self._research_main_keywords(product_data, category)
            elif research_type == 'related':
                results = await self._research_related_keywords(product_data, existing_keywords)
            elif research_type == 'competitor':
                results = await self._research_competitor_keywords(product_data)
            elif research_type == 'batch':
                results = await self._research_batch_keywords(task.get('products', []))
            else:
                raise ValueError(f"Unknown research type: {research_type}")
            
            # Update statistics
            self.keywords_researched += len(results.get('keywords', []))
            
            return {
                'status': 'success',
                'task_id': task.get('id'),
                'results': results,
                'statistics': {
                    'api_calls': self.api_calls_made,
                    'cache_hits': self.cache_hits,
                    'keywords_found': len(results.get('keywords', []))
                }
            }
            
        except RateLimitError as e:
            logger.warning(f"Rate limit reached: {str(e)}")
            return {
                'status': 'rate_limited',
                'error': str(e),
                'retry_after': e.retry_after if hasattr(e, 'retry_after') else 60
            }
            
        except Exception as e:
            logger.error(f"Error processing keyword research task: {str(e)}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    async def _research_main_keywords(self, product_data: Dict[str, Any], category: str) -> Dict[str, Any]:
        """
        Research main keywords for a product.
        
        Args:
            product_data: Product information
            category: Product category
            
        Returns:
            Dictionary with main keyword research results
        """
        logger.debug(f"Researching main keywords for product: {product_data.get('Art.Nr.', 'unknown')}")
        
        # Generate seed keywords from product data
        seed_keywords = self._generate_seed_keywords(product_data, category)
        
        # Add German variations
        all_keywords = []
        for seed in seed_keywords:
            variations = self.german_processor.generate_variations(seed)
            all_keywords.extend(variations)
        
        # Remove duplicates
        all_keywords = list(set(all_keywords))
        
        # Check cache first
        cached_results = self._check_cache(all_keywords)
        keywords_to_research = [kw for kw in all_keywords if kw not in cached_results]
        
        # Research new keywords if needed
        if keywords_to_research:
            try:
                api_results = await self.research_service.get_keyword_ideas(
                    keywords=keywords_to_research[:20],  # Limit to 20 keywords per request
                    language_id=self.settings.get('language_code', '1001'),
                    location_ids=[self.settings.get('target_location', '2276')]
                )
                self.api_calls_made += 1
                
                # Update cache
                self._update_cache(api_results)
                
                # Merge with cached results
                all_results = {**cached_results, **api_results}
            except Exception as e:
                logger.error(f"API call failed: {str(e)}")
                all_results = cached_results
        else:
            all_results = cached_results
            self.cache_hits += 1
        
        # Filter and rank keywords
        filtered_keywords = self._filter_keywords(all_results)
        ranked_keywords = self._rank_keywords(filtered_keywords, product_data)
        
        # Select top keywords
        selected_keywords = ranked_keywords[:self.keywords_per_product]
        
        # Generate keyword clusters
        clusters = self._create_keyword_clusters(selected_keywords)
        
        return {
            'main_keyword': selected_keywords[0] if selected_keywords else None,
            'keywords': selected_keywords,
            'clusters': clusters,
            'total_researched': len(all_keywords),
            'api_results': len(keywords_to_research)
        }
    
    async def _research_related_keywords(self, product_data: Dict[str, Any], existing_keywords: List[str]) -> Dict[str, Any]:
        """
        Research related keywords based on existing ones.
        
        Args:
            product_data: Product information
            existing_keywords: List of existing keywords
            
        Returns:
            Dictionary with related keyword research results
        """
        logger.debug(f"Researching related keywords for: {existing_keywords}")
        
        if not existing_keywords:
            return {'keywords': [], 'message': 'No existing keywords provided'}
        
        # Get related keywords for each existing keyword
        all_related = []
        
        for keyword in existing_keywords[:5]:  # Limit to top 5 keywords
            try:
                # Add e-commerce modifiers
                with_modifiers = self.german_processor.add_ecommerce_modifiers(keyword, max_variations=5)
                
                # Research variations
                api_results = await self.research_service.get_keyword_ideas(
                    keywords=with_modifiers,
                    language_id=self.settings.get('language_code', '1001'),
                    location_ids=[self.settings.get('target_location', '2276')],
                    include_seed_keywords=False
                )
                self.api_calls_made += 1
                
                # Filter results
                filtered = self._filter_keywords(api_results)
                all_related.extend(filtered)
                
            except Exception as e:
                logger.warning(f"Failed to get related keywords for '{keyword}': {str(e)}")
                continue
        
        # Remove duplicates and existing keywords
        unique_related = []
        seen = set(existing_keywords)
        
        for kw in all_related:
            if kw['keyword'] not in seen:
                unique_related.append(kw)
                seen.add(kw['keyword'])
        
        # Rank by relevance and search volume
        ranked_related = sorted(
            unique_related,
            key=lambda x: (x.get('search_volume', 0) * (1 - x.get('competition', 1))),
            reverse=True
        )
        
        return {
            'keywords': ranked_related[:self.keywords_per_product * 2],  # Return double the usual amount
            'total_found': len(unique_related)
        }
    
    async def _research_competitor_keywords(self, product_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Research competitor keywords (placeholder for future implementation).
        
        Args:
            product_data: Product information
            
        Returns:
            Dictionary with competitor keyword research results
        """
        logger.info("Competitor keyword research not yet implemented")
        
        # For now, return general competitive keywords based on category
        category = product_data.get('category', '')
        product_name = product_data.get('Art.Beschreibung', '')
        
        # Generate competitive search terms
        competitive_terms = [
            f"{product_name} test",
            f"{product_name} vergleich",
            f"beste {category}",
            f"{category} testsieger",
            f"{product_name} erfahrungen"
        ]
        
        # Generate questions
        question_keywords = self.german_processor.generate_question_keywords(product_name)
        competitive_terms.extend(question_keywords[:5])
        
        return {
            'keywords': [
                {'keyword': term, 'intent': 'commercial', 'competition': 'medium'}
                for term in competitive_terms
            ],
            'note': 'Competitor analysis based on common patterns'
        }
    
    async def _research_batch_keywords(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Research keywords for multiple products in batch.
        
        Args:
            products: List of product data dictionaries
            
        Returns:
            Dictionary with batch keyword research results
        """
        logger.info(f"Processing batch keyword research for {len(products)} products")
        
        batch_results = []
        
        # Process in chunks to avoid overwhelming the API
        chunk_size = 10
        for i in range(0, len(products), chunk_size):
            chunk = products[i:i + chunk_size]
            
            # Process each product in the chunk
            chunk_tasks = [
                self._research_main_keywords(product, product.get('category', ''))
                for product in chunk
            ]
            
            # Run concurrently with rate limiting
            results = await asyncio.gather(*chunk_tasks, return_exceptions=True)
            
            # Collect results
            for j, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Failed to research keywords for product {i+j}: {str(result)}")
                    batch_results.append({
                        'product_index': i + j,
                        'status': 'error',
                        'error': str(result)
                    })
                else:
                    batch_results.append({
                        'product_index': i + j,
                        'status': 'success',
                        'results': result
                    })
            
            # Rate limiting pause between chunks
            if i + chunk_size < len(products):
                await asyncio.sleep(2)  # 2 second pause between chunks
        
        # Summary statistics
        successful = sum(1 for r in batch_results if r['status'] == 'success')
        failed = len(batch_results) - successful
        
        return {
            'batch_results': batch_results,
            'summary': {
                'total_products': len(products),
                'successful': successful,
                'failed': failed,
                'api_calls': self.api_calls_made,
                'cache_hits': self.cache_hits
            }
        }
    
    def _generate_seed_keywords(self, product_data: Dict[str, Any], category: str) -> List[str]:
        """
        Generate seed keywords from product data.
        
        Args:
            product_data: Product information
            category: Product category
            
        Returns:
            List of seed keywords
        """
        seed_keywords = []
        
        # Extract from product name/description
        product_name = product_data.get('Art.Beschreibung', '')
        if product_name:
            # Clean and tokenize
            words = product_name.lower().split()
            # Filter out common words
            meaningful_words = [w for w in words if len(w) > 3]
            seed_keywords.extend(meaningful_words)
            
            # Add full product name
            seed_keywords.append(product_name.lower())
        
        # Add category
        if category:
            seed_keywords.append(category.lower())
        
        # Extract from specifications
        specs = product_data.get('specifications', {})
        for key, value in specs.items():
            if isinstance(value, str) and len(value) > 2:
                seed_keywords.append(f"{key} {value}".lower())
        
        # Extract product attributes
        attributes = self.german_processor.extract_product_attributes(' '.join(seed_keywords))
        
        # Add color, size, material if found
        if attributes.get('has_color'):
            seed_keywords.append(attributes['has_color'])
        
        # Remove duplicates while preserving order
        seen = set()
        unique_seeds = []
        for seed in seed_keywords:
            if seed not in seen and seed.strip():
                seen.add(seed)
                unique_seeds.append(seed)
        
        return unique_seeds[:10]  # Limit to 10 seed keywords
    
    def _filter_keywords(self, keyword_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Filter keywords based on search volume and competition.
        
        Args:
            keyword_data: Raw keyword data from API
            
        Returns:
            List of filtered keyword dictionaries
        """
        filtered = []
        
        for keyword, data in keyword_data.items():
            # Skip if no data
            if not isinstance(data, dict):
                continue
            
            search_volume = data.get('avg_monthly_searches', 0)
            competition = data.get('competition_value', 1.0)
            
            # Apply filters
            if search_volume >= self.min_search_volume and competition <= self.max_competition:
                filtered.append({
                    'keyword': keyword,
                    'search_volume': search_volume,
                    'competition': competition,
                    'competition_level': data.get('competition', 'UNSPECIFIED'),
                    'cpc_low': data.get('low_top_of_page_bid_micros', 0) / 1_000_000,
                    'cpc_high': data.get('high_top_of_page_bid_micros', 0) / 1_000_000
                })
        
        return filtered
    
    def _rank_keywords(self, keywords: List[Dict[str, Any]], product_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Rank keywords by relevance and potential.
        
        Args:
            keywords: List of keyword dictionaries
            product_data: Product information for relevance scoring
            
        Returns:
            List of ranked keywords
        """
        product_name = product_data.get('Art.Beschreibung', '').lower()
        product_words = set(product_name.split())
        
        # Score each keyword
        for keyword in keywords:
            kw_text = keyword['keyword'].lower()
            kw_words = set(kw_text.split())
            
            # Relevance score (word overlap)
            relevance = len(product_words & kw_words) / max(len(product_words), 1)
            
            # Search potential score
            search_volume = keyword.get('search_volume', 0)
            competition = keyword.get('competition', 1.0)
            potential = search_volume * (1 - competition) if competition < 1 else search_volume * 0.1
            
            # Intent score
            attributes = self.german_processor.extract_product_attributes(kw_text)
            intent = attributes.get('intent', 'informational')
            intent_score = {
                'transactional': 1.0,
                'commercial': 0.8,
                'navigational': 0.5,
                'informational': 0.3
            }.get(intent, 0.5)
            
            # Combined score
            keyword['relevance_score'] = relevance
            keyword['potential_score'] = potential
            keyword['intent_score'] = intent_score
            keyword['total_score'] = (relevance * 0.4) + (potential * 0.4) + (intent_score * 0.2)
        
        # Sort by total score
        return sorted(keywords, key=lambda x: x['total_score'], reverse=True)
    
    def _create_keyword_clusters(self, keywords: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Create keyword clusters based on semantic similarity.
        
        Args:
            keywords: List of keyword dictionaries
            
        Returns:
            List of keyword clusters
        """
        if not keywords:
            return []
        
        clusters = defaultdict(list)
        
        # Simple clustering based on common words
        for keyword in keywords:
            kw_text = keyword['keyword'].lower()
            words = set(kw_text.split())
            
            # Find best matching cluster
            best_cluster = None
            best_overlap = 0
            
            for cluster_key, cluster_keywords in clusters.items():
                cluster_words = set(cluster_key.split())
                overlap = len(words & cluster_words)
                
                if overlap > best_overlap and overlap >= len(words) * 0.5:
                    best_cluster = cluster_key
                    best_overlap = overlap
            
            # Add to existing cluster or create new one
            if best_cluster:
                clusters[best_cluster].append(keyword)
            else:
                # Use the keyword with highest search volume as cluster key
                clusters[kw_text].append(keyword)
        
        # Convert to list format
        cluster_list = []
        for cluster_key, cluster_keywords in clusters.items():
            # Sort keywords in cluster by search volume
            sorted_keywords = sorted(
                cluster_keywords,
                key=lambda x: x.get('search_volume', 0),
                reverse=True
            )
            
            cluster_list.append({
                'cluster_name': cluster_key,
                'keywords': sorted_keywords,
                'total_search_volume': sum(kw.get('search_volume', 0) for kw in sorted_keywords)
            })
        
        # Sort clusters by total search volume
        return sorted(cluster_list, key=lambda x: x['total_search_volume'], reverse=True)
    
    def _check_cache(self, keywords: List[str]) -> Dict[str, Any]:
        """
        Check cache for keyword data.
        
        Args:
            keywords: List of keywords to check
            
        Returns:
            Dictionary of cached keyword data
        """
        cached_results = {}
        current_time = datetime.now().timestamp()
        
        for keyword in keywords:
            if keyword in self.keyword_cache:
                cache_entry = self.keyword_cache[keyword]
                # Check if cache is still valid
                if current_time - cache_entry['timestamp'] < self.cache_ttl:
                    cached_results[keyword] = cache_entry['data']
        
        return cached_results
    
    def _update_cache(self, keyword_data: Dict[str, Any]) -> None:
        """
        Update keyword cache with new data.
        
        Args:
            keyword_data: Keyword data to cache
        """
        current_time = datetime.now().timestamp()
        
        for keyword, data in keyword_data.items():
            self.keyword_cache[keyword] = {
                'data': data,
                'timestamp': current_time
            }
    
    def validate_task(self, task: Dict[str, Any]) -> bool:
        """
        Validate keyword research task.
        
        Args:
            task: Task to validate
            
        Returns:
            True if task is valid, False otherwise
        """
        # Check required fields based on research type
        research_type = task.get('research_type', 'main')
        
        if research_type == 'main':
            return 'product_data' in task
        elif research_type == 'related':
            return 'product_data' in task and 'existing_keywords' in task
        elif research_type == 'competitor':
            return 'product_data' in task
        elif research_type == 'batch':
            return 'products' in task and isinstance(task['products'], list)
        else:
            return False
    
    async def get_keyword_suggestions(self, base_keyword: str, max_suggestions: int = 10) -> List[str]:
        """
        Get keyword suggestions for a base keyword.
        
        Args:
            base_keyword: Base keyword to expand
            max_suggestions: Maximum number of suggestions
            
        Returns:
            List of keyword suggestions
        """
        # Generate variations
        variations = self.german_processor.generate_variations(base_keyword)
        
        # Add e-commerce modifiers
        with_modifiers = self.german_processor.add_ecommerce_modifiers(
            base_keyword,
            max_variations=max_suggestions
        )
        
        # Combine and remove duplicates
        all_suggestions = list(set(variations + with_modifiers))
        
        return all_suggestions[:max_suggestions]
    
    async def analyze_keyword_intent(self, keyword: str) -> Dict[str, Any]:
        """
        Analyze the search intent of a keyword.
        
        Args:
            keyword: Keyword to analyze
            
        Returns:
            Dictionary with intent analysis
        """
        attributes = self.german_processor.extract_product_attributes(keyword)
        
        return {
            'keyword': keyword,
            'intent': attributes.get('intent', 'unknown'),
            'has_brand': attributes.get('has_brand', False),
            'has_size': attributes.get('has_size', False),
            'has_color': attributes.get('has_color', False),
            'is_compound': attributes.get('is_compound', False),
            'word_count': attributes.get('word_count', 0)
        }
    
    def get_agent_statistics(self) -> Dict[str, Any]:
        """
        Get agent performance statistics.
        
        Returns:
            Dictionary with agent statistics
        """
        return {
            'agent_id': self.agent_id,
            'status': self.status.value,
            'tasks_completed': self.tasks_completed,
            'tasks_failed': self.tasks_failed,
            'keywords_researched': self.keywords_researched,
            'api_calls_made': self.api_calls_made,
            'cache_hits': self.cache_hits,
            'cache_size': len(self.keyword_cache),
            'average_processing_time': (
                self.total_processing_time / self.tasks_completed
                if self.tasks_completed > 0 else 0
            )
        }