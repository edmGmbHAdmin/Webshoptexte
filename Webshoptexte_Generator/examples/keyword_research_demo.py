"""
Keyword Research Agent Demo
Demonstrates the capabilities of the Keyword Researcher Agent

Autor: Lead Developer Coordinator
Datum: 2025-07-28
Version: 1.0.0
"""

import asyncio
import logging
import os
from datetime import datetime
import json
import pandas as pd

# Add parent directory to path for imports
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents.keyword_researcher import KeywordResearcherAgent
from src.integrations.google_keyword_planner.error_handling import (
    RateLimitError,
    AuthenticationError
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class KeywordResearchDemo:
    """Demo class for Keyword Research Agent functionality"""
    
    def __init__(self):
        """Initialize demo with agent configuration"""
        self.agent_config = {
            'capabilities': [
                'keyword_research',
                'search_volume_analysis',
                'competition_analysis',
                'keyword_clustering',
                'german_keyword_variations'
            ],
            'settings': {
                # Use environment variables or test credentials
                'google_ads_customer_id': os.getenv('GOOGLE_ADS_CUSTOMER_ID', '123-456-7890'),
                'google_ads_config_path': './config/google_ads/google-ads.yaml',
                'target_location': '2276',  # Germany
                'language_code': 'de',
                'min_search_volume': 100,
                'max_competition_score': 0.7,
                'keywords_per_product': 5,
                'include_related_keywords': True
            }
        }
        
        self.agent = None
        
    async def initialize_agent(self):
        """Initialize the Keyword Researcher Agent"""
        logger.info("Initializing Keyword Researcher Agent...")
        
        self.agent = KeywordResearcherAgent(
            agent_id='demo_keyword_001',
            name='Demo Keyword Researcher',
            config=self.agent_config
        )
        
        # Initialize API client (in demo mode, this might use test credentials)
        try:
            await self.agent.initialize_api_client()
            logger.info("Agent initialized successfully")
        except AuthenticationError:
            logger.warning("Using demo mode without real API connection")
            # Continue in demo mode
            
    async def demo_single_product_research(self):
        """Demonstrate keyword research for a single product"""
        print("\n" + "="*60)
        print("DEMO 1: Single Product Keyword Research")
        print("="*60)
        
        # Sample product data
        product = {
            'Art.Nr.': '1065516',
            'Art.Beschreibung': 'Präzisions-Wälzlager für Industriemaschinen 30mm',
            'specifications': {
                'durchmesser': '30mm',
                'material': 'Chromstahl',
                'belastbarkeit': 'Hochbelastbar bis 5000 U/min',
                'temperaturbereich': '-30°C bis +120°C'
            }
        }
        
        # Create task
        task = {
            'id': 'demo_task_001',
            'research_type': 'main',
            'product_data': product,
            'category': 'Industrielager'
        }
        
        # Process task
        logger.info(f"Researching keywords for product: {product['Art.Nr.']}")
        result = await self.agent.process_task(task)
        
        # Display results
        if result['status'] == 'success':
            self._display_keyword_results(result['results'])
        else:
            print(f"Error: {result.get('error', 'Unknown error')}")
            
    async def demo_batch_processing(self):
        """Demonstrate batch keyword research"""
        print("\n" + "="*60)
        print("DEMO 2: Batch Product Keyword Research")
        print("="*60)
        
        # Sample batch of products
        products = [
            {
                'Art.Nr.': '2001',
                'Art.Beschreibung': 'Kugellager 6204 für Elektromotoren',
                'category': 'Kugellager'
            },
            {
                'Art.Nr.': '2002',
                'Art.Beschreibung': 'Rollenlager zylindrisch NJ2306',
                'category': 'Rollenlager'
            },
            {
                'Art.Nr.': '2003',
                'Art.Beschreibung': 'Nadellager kompakt HK1012',
                'category': 'Nadellager'
            },
            {
                'Art.Nr.': '2004',
                'Art.Beschreibung': 'Axiallager Rillenkugel 51108',
                'category': 'Axiallager'
            }
        ]
        
        # Create batch task
        task = {
            'id': 'demo_batch_001',
            'research_type': 'batch',
            'products': products
        }
        
        # Process batch
        logger.info(f"Processing batch of {len(products)} products...")
        result = await self.agent.process_task(task)
        
        # Display batch results
        if result['status'] == 'success':
            self._display_batch_results(result['results'])
        else:
            print(f"Error: {result.get('error', 'Unknown error')}")
            
    async def demo_keyword_variations(self):
        """Demonstrate German keyword variations"""
        print("\n" + "="*60)
        print("DEMO 3: German Keyword Variations")
        print("="*60)
        
        # Test keywords with German characteristics
        test_keywords = [
            'Wälzlager',
            'Präzisionskugellager',
            'Hochleistungsrollenlager',
            'Große Industrielager'
        ]
        
        print("\nGenerating variations for German keywords:")
        for keyword in test_keywords:
            suggestions = await self.agent.get_keyword_suggestions(keyword, max_suggestions=5)
            print(f"\n'{keyword}' variations:")
            for i, suggestion in enumerate(suggestions, 1):
                print(f"  {i}. {suggestion}")
                
    async def demo_intent_analysis(self):
        """Demonstrate keyword intent analysis"""
        print("\n" + "="*60)
        print("DEMO 4: Keyword Intent Analysis")
        print("="*60)
        
        # Test keywords with different intents
        test_keywords = [
            'wälzlager kaufen',
            'was ist ein wälzlager',
            'wälzlager test vergleich',
            'SKF wälzlager',
            'wälzlager montage anleitung'
        ]
        
        print("\nAnalyzing search intent for keywords:")
        print(f"{'Keyword':<30} {'Intent':<15} {'Has Brand':<10} {'Word Count':<10}")
        print("-" * 65)
        
        for keyword in test_keywords:
            analysis = await self.agent.analyze_keyword_intent(keyword)
            print(f"{keyword:<30} {analysis['intent']:<15} "
                  f"{str(analysis['has_brand']):<10} {analysis['word_count']:<10}")
                  
    async def demo_related_keywords(self):
        """Demonstrate related keyword research"""
        print("\n" + "="*60)
        print("DEMO 5: Related Keywords Research")
        print("="*60)
        
        # Base keywords
        existing_keywords = ['präzisionslager', 'industrielager', 'wälzlager']
        
        # Create task
        task = {
            'id': 'demo_related_001',
            'research_type': 'related',
            'product_data': {
                'Art.Nr.': '3001',
                'Art.Beschreibung': 'Hochpräzisionslager für CNC-Maschinen'
            },
            'existing_keywords': existing_keywords
        }
        
        # Process task
        logger.info(f"Finding related keywords for: {existing_keywords}")
        result = await self.agent.process_task(task)
        
        # Display results
        if result['status'] == 'success':
            related = result['results']['keywords']
            print(f"\nFound {len(related)} related keywords:")
            for i, kw in enumerate(related[:10], 1):  # Show top 10
                print(f"{i:2d}. {kw['keyword']}")
                
    async def demo_export_results(self):
        """Demonstrate exporting results to Excel"""
        print("\n" + "="*60)
        print("DEMO 6: Exporting Results")
        print("="*60)
        
        # Collect some sample results
        results_data = []
        
        # Sample products for export demo
        products = [
            {'Art.Nr.': '4001', 'Art.Beschreibung': 'Kegelrollenlager 30205'},
            {'Art.Nr.': '4002', 'Art.Beschreibung': 'Schrägkugellager 7205B'},
            {'Art.Nr.': '4003', 'Art.Beschreibung': 'Pendelrollenlager 22205'}
        ]
        
        for product in products:
            # Simulate keyword research
            keywords = await self.agent.get_keyword_suggestions(
                product['Art.Beschreibung'].lower(),
                max_suggestions=3
            )
            
            results_data.append({
                'Art.Nr.': product['Art.Nr.'],
                'Produktname': product['Art.Beschreibung'],
                'Hauptkeyword': keywords[0] if keywords else '',
                'Weitere_Keywords': ', '.join(keywords[1:3]) if len(keywords) > 1 else '',
                'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            
        # Create DataFrame and save to Excel
        df = pd.DataFrame(results_data)
        output_file = 'keyword_research_results_demo.xlsx'
        df.to_excel(output_file, index=False)
        
        print(f"\nResults exported to: {output_file}")
        print("\nSample data:")
        print(df.to_string())
        
    def _display_keyword_results(self, results):
        """Helper to display keyword research results"""
        print("\nMain Keyword:")
        if results.get('main_keyword'):
            main = results['main_keyword']
            print(f"  '{main['keyword']}' - Volume: {main.get('search_volume', 'N/A')}")
            
        print("\nTop Keywords:")
        for i, kw in enumerate(results.get('keywords', [])[:5], 1):
            print(f"  {i}. {kw['keyword']}")
            print(f"     Search Volume: {kw.get('search_volume', 'N/A')}")
            print(f"     Competition: {kw.get('competition', 'N/A')}")
            print(f"     Intent: {kw.get('intent', 'N/A')}")
            
        print("\nKeyword Clusters:")
        for cluster in results.get('clusters', [])[:3]:
            print(f"  Cluster: {cluster['cluster_name']}")
            print(f"  Total Volume: {cluster.get('total_search_volume', 'N/A')}")
            print(f"  Keywords: {len(cluster.get('keywords', []))}")
            
    def _display_batch_results(self, results):
        """Helper to display batch processing results"""
        summary = results.get('summary', {})
        print(f"\nBatch Processing Summary:")
        print(f"  Total Products: {summary.get('total_products', 0)}")
        print(f"  Successful: {summary.get('successful', 0)}")
        print(f"  Failed: {summary.get('failed', 0)}")
        print(f"  API Calls: {summary.get('api_calls', 0)}")
        print(f"  Cache Hits: {summary.get('cache_hits', 0)}")
        
        print("\nResults per Product:")
        for item in results.get('batch_results', [])[:5]:  # Show first 5
            if item['status'] == 'success':
                keywords = item['results'].get('keywords', [])
                print(f"  Product {item['product_index']}: "
                      f"{len(keywords)} keywords found")
            else:
                print(f"  Product {item['product_index']}: "
                      f"Failed - {item.get('error', 'Unknown error')}")
                      
    async def demo_performance_stats(self):
        """Display agent performance statistics"""
        print("\n" + "="*60)
        print("DEMO 7: Performance Statistics")
        print("="*60)
        
        stats = self.agent.get_agent_statistics()
        
        print("\nAgent Performance Metrics:")
        print(f"  Agent ID: {stats['agent_id']}")
        print(f"  Status: {stats['status']}")
        print(f"  Tasks Completed: {stats['tasks_completed']}")
        print(f"  Tasks Failed: {stats['tasks_failed']}")
        print(f"  Keywords Researched: {stats['keywords_researched']}")
        print(f"  API Calls Made: {stats['api_calls_made']}")
        print(f"  Cache Hits: {stats['cache_hits']}")
        print(f"  Cache Size: {stats['cache_size']} entries")
        
        if stats['api_calls_made'] > 0:
            cache_hit_rate = (stats['cache_hits'] / 
                            (stats['api_calls_made'] + stats['cache_hits'])) * 100
            print(f"  Cache Hit Rate: {cache_hit_rate:.1f}%")
            
        if stats['tasks_completed'] > 0:
            print(f"  Avg Processing Time: {stats['average_processing_time']:.2f}s")
            

async def main():
    """Main demo function"""
    print("\n" + "#"*60)
    print("# Keyword Researcher Agent Demo")
    print("# " + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    print("#"*60)
    
    # Initialize demo
    demo = KeywordResearchDemo()
    await demo.initialize_agent()
    
    # Run demos
    demos = [
        demo.demo_single_product_research(),
        demo.demo_batch_processing(),
        demo.demo_keyword_variations(),
        demo.demo_intent_analysis(),
        demo.demo_related_keywords(),
        demo.demo_export_results(),
        demo.demo_performance_stats()
    ]
    
    for demo_func in demos:
        try:
            await demo_func
        except Exception as e:
            logger.error(f"Demo failed: {str(e)}")
            print(f"\nDemo skipped due to error: {str(e)}")
            
    print("\n" + "#"*60)
    print("# Demo Complete")
    print("#"*60)
    

if __name__ == '__main__':
    # Run the demo
    asyncio.run(main())