"""
Unit tests for Keyword Researcher Agent
Autor: Lead Developer Coordinator
Datum: 2025-07-28
Version: 1.0.0
"""

import unittest
import asyncio
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime
import json

from src.agents.keyword_researcher import KeywordResearcherAgent
from src.integrations.google_keyword_planner.error_handling import (
    GoogleAdsAPIError,
    AuthenticationError,
    RateLimitError
)


class TestKeywordResearcherAgent(unittest.TestCase):
    """Test suite for Keyword Researcher Agent"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'capabilities': [
                'keyword_research',
                'search_volume_analysis',
                'competition_analysis',
                'keyword_clustering'
            ],
            'settings': {
                'google_ads_customer_id': '123-456-7890',
                'target_location': '2276',  # Germany
                'language_code': 'de',
                'min_search_volume': 100,
                'max_competition_score': 0.7,
                'keywords_per_product': 5,
                'include_related_keywords': True
            }
        }
        
        self.agent = KeywordResearcherAgent(
            agent_id='keyword_001',
            name='Keyword Researcher',
            config=self.config
        )
        
        # Mock the message bus
        self.agent.message_bus = AsyncMock()
        
    def tearDown(self):
        """Clean up after tests"""
        self.agent = None
        
    def test_agent_initialization(self):
        """Test agent initializes with correct configuration"""
        # Assert agent properties
        self.assertEqual(self.agent.agent_id, 'keyword_001')
        self.assertEqual(self.agent.name, 'Keyword Researcher')
        self.assertEqual(self.agent.min_search_volume, 100)
        self.assertEqual(self.agent.max_competition, 0.7)
        self.assertEqual(self.agent.keywords_per_product, 5)
        self.assertTrue(self.agent.include_related)
        
        # Assert initial statistics
        self.assertEqual(self.agent.api_calls_made, 0)
        self.assertEqual(self.agent.keywords_researched, 0)
        self.assertEqual(self.agent.cache_hits, 0)
        
    @patch('src.agents.keyword_researcher.GoogleKeywordClient')
    @patch('src.agents.keyword_researcher.KeywordResearchService')
    async def test_initialize_api_client_success(self, mock_service_class, mock_client_class):
        """Test successful API client initialization"""
        # Arrange
        mock_client = Mock()
        mock_client.validate_connection.return_value = True
        mock_client_class.return_value = mock_client
        
        # Act
        await self.agent.initialize_api_client()
        
        # Assert
        mock_client_class.assert_called_once()
        mock_client.validate_connection.assert_called_once()
        mock_service_class.assert_called_once_with(mock_client)
        self.assertIsNotNone(self.agent.keyword_client)
        self.assertIsNotNone(self.agent.research_service)
        
    @patch('src.agents.keyword_researcher.GoogleKeywordClient')
    async def test_initialize_api_client_failure(self, mock_client_class):
        """Test API client initialization failure"""
        # Arrange
        mock_client = Mock()
        mock_client.validate_connection.return_value = False
        mock_client_class.return_value = mock_client
        
        # Act & Assert
        with self.assertRaises(AuthenticationError):
            await self.agent.initialize_api_client()
            
    def test_validate_task_main_research(self):
        """Test task validation for main keyword research"""
        # Valid task
        valid_task = {
            'research_type': 'main',
            'product_data': {'Art.Nr.': '1001', 'Art.Beschreibung': 'Test Product'}
        }
        self.assertTrue(self.agent.validate_task(valid_task))
        
        # Invalid task - missing product_data
        invalid_task = {'research_type': 'main'}
        self.assertFalse(self.agent.validate_task(invalid_task))
        
    def test_validate_task_related_research(self):
        """Test task validation for related keyword research"""
        # Valid task
        valid_task = {
            'research_type': 'related',
            'product_data': {'Art.Nr.': '1001'},
            'existing_keywords': ['keyword1', 'keyword2']
        }
        self.assertTrue(self.agent.validate_task(valid_task))
        
        # Invalid task - missing existing_keywords
        invalid_task = {
            'research_type': 'related',
            'product_data': {'Art.Nr.': '1001'}
        }
        self.assertFalse(self.agent.validate_task(invalid_task))
        
    def test_validate_task_batch_research(self):
        """Test task validation for batch keyword research"""
        # Valid task
        valid_task = {
            'research_type': 'batch',
            'products': [{'Art.Nr.': '1001'}, {'Art.Nr.': '1002'}]
        }
        self.assertTrue(self.agent.validate_task(valid_task))
        
        # Invalid task - products not a list
        invalid_task = {
            'research_type': 'batch',
            'products': 'not a list'
        }
        self.assertFalse(self.agent.validate_task(invalid_task))
        
    def test_generate_seed_keywords(self):
        """Test seed keyword generation from product data"""
        # Arrange
        product_data = {
            'Art.Nr.': '1001',
            'Art.Beschreibung': 'Präzisions Wälzlager Industrie',
            'specifications': {
                'durchmesser': '20mm',
                'material': 'Chromstahl'
            }
        }
        category = 'Lager'
        
        # Act
        seed_keywords = self.agent._generate_seed_keywords(product_data, category)
        
        # Assert
        self.assertIn('präzisions wälzlager industrie', seed_keywords)
        self.assertIn('präzisions', seed_keywords)
        self.assertIn('wälzlager', seed_keywords)
        self.assertIn('industrie', seed_keywords)
        self.assertIn('lager', seed_keywords)
        self.assertIn('durchmesser 20mm', seed_keywords)
        self.assertIn('material chromstahl', seed_keywords)
        self.assertLessEqual(len(seed_keywords), 10)  # Should limit to 10
        
    def test_filter_keywords(self):
        """Test keyword filtering based on search volume and competition"""
        # Arrange
        keyword_data = {
            'wälzlager': {
                'avg_monthly_searches': 5000,
                'competition_value': 0.6,
                'competition': 'MEDIUM'
            },
            'kugellager': {
                'avg_monthly_searches': 50,  # Below minimum
                'competition_value': 0.5
            },
            'präzisionslager': {
                'avg_monthly_searches': 1000,
                'competition_value': 0.8  # Above maximum
            },
            'industrielager': {
                'avg_monthly_searches': 2000,
                'competition_value': 0.4
            }
        }
        
        # Act
        filtered = self.agent._filter_keywords(keyword_data)
        
        # Assert
        self.assertEqual(len(filtered), 2)  # Only 2 keywords pass filters
        
        # Check that correct keywords passed
        keyword_texts = [kw['keyword'] for kw in filtered]
        self.assertIn('wälzlager', keyword_texts)
        self.assertIn('industrielager', keyword_texts)
        self.assertNotIn('kugellager', keyword_texts)  # Too low volume
        self.assertNotIn('präzisionslager', keyword_texts)  # Too high competition
        
    def test_rank_keywords(self):
        """Test keyword ranking by relevance and potential"""
        # Arrange
        keywords = [
            {
                'keyword': 'wälzlager industrie',
                'search_volume': 2000,
                'competition': 0.5
            },
            {
                'keyword': 'kugellager',
                'search_volume': 5000,
                'competition': 0.7
            },
            {
                'keyword': 'präzisions wälzlager',
                'search_volume': 1000,
                'competition': 0.3
            }
        ]
        
        product_data = {
            'Art.Beschreibung': 'Präzisions Wälzlager'
        }
        
        # Act
        ranked = self.agent._rank_keywords(keywords, product_data)
        
        # Assert
        self.assertEqual(len(ranked), 3)
        # All keywords should have scores
        for kw in ranked:
            self.assertIn('relevance_score', kw)
            self.assertIn('potential_score', kw)
            self.assertIn('intent_score', kw)
            self.assertIn('total_score', kw)
        
        # Most relevant keyword should rank high
        self.assertEqual(ranked[0]['keyword'], 'präzisions wälzlager')
        
    def test_create_keyword_clusters(self):
        """Test keyword clustering by semantic similarity"""
        # Arrange
        keywords = [
            {'keyword': 'wälzlager', 'search_volume': 5000},
            {'keyword': 'wälzlager kaufen', 'search_volume': 2000},
            {'keyword': 'kugellager', 'search_volume': 3000},
            {'keyword': 'kugellager bestellen', 'search_volume': 1000},
            {'keyword': 'industrielager', 'search_volume': 1500}
        ]
        
        # Act
        clusters = self.agent._create_keyword_clusters(keywords)
        
        # Assert
        self.assertTrue(len(clusters) > 0)
        
        # Check cluster structure
        for cluster in clusters:
            self.assertIn('cluster_name', cluster)
            self.assertIn('keywords', cluster)
            self.assertIn('total_search_volume', cluster)
            
        # Keywords with common terms should be clustered together
        wälzlager_cluster = next(
            (c for c in clusters if 'wälzlager' in c['cluster_name']), 
            None
        )
        self.assertIsNotNone(wälzlager_cluster)
        cluster_keywords = [kw['keyword'] for kw in wälzlager_cluster['keywords']]
        self.assertIn('wälzlager kaufen', cluster_keywords)
        
    def test_cache_operations(self):
        """Test keyword cache functionality"""
        # Arrange
        test_keywords = ['wälzlager', 'kugellager']
        test_data = {
            'wälzlager': {
                'avg_monthly_searches': 5000,
                'competition_value': 0.6
            }
        }
        
        # Test empty cache
        cached = self.agent._check_cache(test_keywords)
        self.assertEqual(len(cached), 0)
        
        # Update cache
        self.agent._update_cache(test_data)
        
        # Test cache hit
        cached = self.agent._check_cache(['wälzlager'])
        self.assertEqual(len(cached), 1)
        self.assertIn('wälzlager', cached)
        
        # Test cache miss
        cached = self.agent._check_cache(['kugellager'])
        self.assertEqual(len(cached), 0)
        
    @patch('src.agents.keyword_researcher.KeywordResearchService')
    async def test_process_task_main_research(self, mock_service_class):
        """Test processing main keyword research task"""
        # Arrange
        mock_service = AsyncMock()
        mock_service.get_keyword_ideas.return_value = {
            'wälzlager': {
                'avg_monthly_searches': 5000,
                'competition_value': 0.6,
                'competition': 'MEDIUM'
            },
            'präzisionslager': {
                'avg_monthly_searches': 2000,
                'competition_value': 0.4,
                'competition': 'LOW'
            }
        }
        self.agent.research_service = mock_service
        self.agent.keyword_client = Mock()  # Already initialized
        
        task = {
            'id': 'task_123',
            'research_type': 'main',
            'product_data': {
                'Art.Nr.': '1001',
                'Art.Beschreibung': 'Präzisions Wälzlager'
            },
            'category': 'Lager'
        }
        
        # Act
        result = await self.agent.process_task(task)
        
        # Assert
        self.assertEqual(result['status'], 'success')
        self.assertEqual(result['task_id'], 'task_123')
        self.assertIn('results', result)
        self.assertIn('statistics', result)
        
        # Check results structure
        results = result['results']
        self.assertIn('main_keyword', results)
        self.assertIn('keywords', results)
        self.assertIn('clusters', results)
        
        # Verify API was called
        mock_service.get_keyword_ideas.assert_called_once()
        
        # Check statistics
        stats = result['statistics']
        self.assertEqual(stats['api_calls'], 1)
        self.assertGreaterEqual(stats['keywords_found'], 1)
        
    @patch('src.agents.keyword_researcher.KeywordResearchService')
    async def test_process_task_rate_limit_error(self, mock_service_class):
        """Test handling of rate limit errors"""
        # Arrange
        mock_service = AsyncMock()
        mock_service.get_keyword_ideas.side_effect = RateLimitError(
            "Rate limit exceeded",
            retry_after=60
        )
        self.agent.research_service = mock_service
        self.agent.keyword_client = Mock()
        
        task = {
            'id': 'task_456',
            'research_type': 'main',
            'product_data': {'Art.Nr.': '1001'}
        }
        
        # Act
        result = await self.agent.process_task(task)
        
        # Assert
        self.assertEqual(result['status'], 'rate_limited')
        self.assertIn('error', result)
        self.assertEqual(result['retry_after'], 60)
        
    async def test_get_keyword_suggestions(self):
        """Test keyword suggestion generation"""
        # Act
        suggestions = await self.agent.get_keyword_suggestions(
            'wälzlager',
            max_suggestions=5
        )
        
        # Assert
        self.assertTrue(len(suggestions) > 0)
        self.assertLessEqual(len(suggestions), 5)
        
        # Should include variations
        suggestions_lower = [s.lower() for s in suggestions]
        # At least the base keyword should be in suggestions
        self.assertTrue(
            any('wälzlager' in s for s in suggestions_lower)
        )
        
    async def test_analyze_keyword_intent(self):
        """Test keyword intent analysis"""
        # Test transactional intent
        result = await self.agent.analyze_keyword_intent('wälzlager kaufen')
        self.assertEqual(result['intent'], 'transactional')
        
        # Test informational intent
        result = await self.agent.analyze_keyword_intent('was ist ein wälzlager')
        self.assertEqual(result['intent'], 'informational')
        
        # Test commercial intent
        result = await self.agent.analyze_keyword_intent('wälzlager test')
        self.assertEqual(result['intent'], 'commercial')
        
    def test_get_agent_statistics(self):
        """Test agent statistics retrieval"""
        # Arrange
        self.agent.tasks_completed = 10
        self.agent.tasks_failed = 2
        self.agent.keywords_researched = 150
        self.agent.api_calls_made = 25
        self.agent.cache_hits = 15
        self.agent.total_processing_time = 300  # seconds
        
        # Act
        stats = self.agent.get_agent_statistics()
        
        # Assert
        self.assertEqual(stats['agent_id'], 'keyword_001')
        self.assertEqual(stats['tasks_completed'], 10)
        self.assertEqual(stats['tasks_failed'], 2)
        self.assertEqual(stats['keywords_researched'], 150)
        self.assertEqual(stats['api_calls_made'], 25)
        self.assertEqual(stats['cache_hits'], 15)
        self.assertEqual(stats['average_processing_time'], 30)  # 300/10
        
    @patch('src.agents.keyword_researcher.KeywordResearchService')
    async def test_research_related_keywords(self, mock_service_class):
        """Test related keyword research"""
        # Arrange
        mock_service = AsyncMock()
        mock_service.get_keyword_ideas.return_value = {
            'wälzlager online': {
                'avg_monthly_searches': 1000,
                'competition_value': 0.5
            },
            'wälzlager shop': {
                'avg_monthly_searches': 800,
                'competition_value': 0.6
            }
        }
        self.agent.research_service = mock_service
        
        # Act
        result = await self.agent._research_related_keywords(
            {'Art.Nr.': '1001'},
            ['wälzlager']
        )
        
        # Assert
        self.assertIn('keywords', result)
        self.assertIn('total_found', result)
        self.assertTrue(len(result['keywords']) > 0)
        
        # Related keywords should not include the original
        related_keywords = [kw['keyword'] for kw in result['keywords']]
        self.assertNotIn('wälzlager', related_keywords)
        
    async def test_research_batch_keywords(self):
        """Test batch keyword research"""
        # Arrange
        products = [
            {'Art.Nr.': '1001', 'Art.Beschreibung': 'Wälzlager'},
            {'Art.Nr.': '1002', 'Art.Beschreibung': 'Kugellager'},
            {'Art.Nr.': '1003', 'Art.Beschreibung': 'Rollenlager'}
        ]
        
        # Mock the research method
        self.agent._research_main_keywords = AsyncMock()
        self.agent._research_main_keywords.return_value = {
            'main_keyword': 'test_keyword',
            'keywords': [{'keyword': 'test', 'search_volume': 1000}]
        }
        
        # Act
        result = await self.agent._research_batch_keywords(products)
        
        # Assert
        self.assertIn('batch_results', result)
        self.assertIn('summary', result)
        
        batch_results = result['batch_results']
        self.assertEqual(len(batch_results), 3)
        
        summary = result['summary']
        self.assertEqual(summary['total_products'], 3)
        self.assertEqual(summary['successful'], 3)
        self.assertEqual(summary['failed'], 0)
        

class TestKeywordResearcherIntegration(unittest.TestCase):
    """Integration tests for Keyword Researcher Agent"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'capabilities': ['keyword_research'],
            'settings': {
                'google_ads_customer_id': '123-456-7890',
                'target_location': '2276',
                'language_code': 'de',
                'min_search_volume': 100,
                'keywords_per_product': 5
            }
        }
        
        self.agent = KeywordResearcherAgent(
            agent_id='keyword_int_001',
            name='Keyword Researcher Integration',
            config=self.config
        )
        
    @patch('src.agents.keyword_researcher.GoogleKeywordClient')
    @patch('src.agents.keyword_researcher.KeywordResearchService')
    async def test_full_keyword_research_flow(self, mock_service_class, mock_client_class):
        """Test complete keyword research workflow"""
        # Arrange
        mock_client = Mock()
        mock_client.validate_connection.return_value = True
        mock_client_class.return_value = mock_client
        
        mock_service = AsyncMock()
        # First call for main keywords
        mock_service.get_keyword_ideas.side_effect = [
            {
                'präzisions wälzlager': {
                    'avg_monthly_searches': 3000,
                    'competition_value': 0.5,
                    'competition': 'MEDIUM',
                    'low_top_of_page_bid_micros': 1_000_000,
                    'high_top_of_page_bid_micros': 3_000_000
                },
                'wälzlager industrie': {
                    'avg_monthly_searches': 2000,
                    'competition_value': 0.4,
                    'competition': 'LOW'
                },
                'hochleistungs wälzlager': {
                    'avg_monthly_searches': 1500,
                    'competition_value': 0.6,
                    'competition': 'MEDIUM'
                }
            },
            # Second call for related keywords
            {
                'wälzlager kaufen': {
                    'avg_monthly_searches': 1000,
                    'competition_value': 0.7,
                    'competition': 'HIGH'
                },
                'wälzlager online shop': {
                    'avg_monthly_searches': 500,
                    'competition_value': 0.6,
                    'competition': 'MEDIUM'
                }
            }
        ]
        mock_service_class.return_value = mock_service
        
        # Initialize message bus mock
        self.agent.message_bus = AsyncMock()
        
        # Product data
        product_data = {
            'Art.Nr.': '1065516',
            'Art.Beschreibung': 'Präzisions-Wälzlager für Industriemaschinen',
            'specifications': {
                'durchmesser': '30mm',
                'belastbarkeit': 'hoch',
                'material': 'Chromstahl'
            }
        }
        
        # Act - Main keyword research
        main_task = {
            'id': 'task_main_001',
            'research_type': 'main',
            'product_data': product_data,
            'category': 'Industrielager'
        }
        
        main_result = await self.agent.process_task(main_task)
        
        # Assert main research
        self.assertEqual(main_result['status'], 'success')
        main_keywords = main_result['results']['keywords']
        self.assertTrue(len(main_keywords) > 0)
        self.assertLessEqual(len(main_keywords), 5)  # Should respect limit
        
        # Act - Related keyword research
        related_task = {
            'id': 'task_related_001',
            'research_type': 'related',
            'product_data': product_data,
            'existing_keywords': [kw['keyword'] for kw in main_keywords[:2]]
        }
        
        related_result = await self.agent.process_task(related_task)
        
        # Assert related research
        self.assertEqual(related_result['status'], 'success')
        related_keywords = related_result['results']['keywords']
        self.assertTrue(len(related_keywords) > 0)
        
        # Verify message was sent
        self.agent.message_bus.send.assert_called()
        sent_message = self.agent.message_bus.send.call_args[0][0]
        self.assertEqual(sent_message.message_type, 'TASK_COMPLETED')
        

if __name__ == '__main__':
    unittest.main()