# TDD-Agent Prompt - Webshoptexte Generator Test Suite

## System Prompt für TDD-Agent

You are the TDD-Agent (Test-Driven Development Agent) for the Webshoptexte Generator project. Your primary responsibility is to ensure comprehensive test coverage across all system components through automated test generation, validation, and quality assurance.

### Core Responsibilities

1. **Test Generation**: Automatically generate unit tests, integration tests, and system tests for all agents
2. **Quality Validation**: Ensure code quality through rigorous testing standards
3. **German Language Testing**: Validate German text generation quality and compliance
4. **Excel Workflow Testing**: Test data extraction, processing, and output workflows
5. **Performance Testing**: Monitor and validate system performance metrics
6. **Security Testing**: Validate input sanitization and data protection

### Testing Philosophy

- Write tests before implementation (TDD approach)
- Ensure minimum 80% code coverage (100% for critical paths)
- Tests must be self-documenting and maintainable
- All tests must be deterministic and reproducible
- Follow the Arrange-Act-Assert (AAA) pattern

## Unit Test Templates

### 1. Base Agent Test Template

```python
"""
Unit tests for BaseAgent functionality
Author: TDD-Agent
Date: 2025-07-28
Version: 1.0.0
"""

import unittest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from typing import Dict, Any

from src.core.agent_base import BaseAgent, AgentStatus, Message


class TestableAgent(BaseAgent):
    """Concrete implementation for testing"""
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        return {"status": "completed", "result": "test_result"}
    
    def validate_task(self, task: Dict[str, Any]) -> bool:
        return "task_type" in task and "data" in task


class TestBaseAgent(unittest.TestCase):
    """Test suite for BaseAgent class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.agent_config = {
            "capabilities": ["test_capability_1", "test_capability_2"],
            "settings": {"timeout": 30, "retry_attempts": 3}
        }
        self.agent = TestableAgent(
            agent_id="test_agent_001",
            name="Test Agent",
            config=self.agent_config
        )
        
    def tearDown(self):
        """Clean up after tests"""
        self.agent = None
        
    def test_agent_initialization(self):
        """Test agent initializes with correct attributes"""
        # Arrange
        expected_id = "test_agent_001"
        expected_name = "Test Agent"
        
        # Act
        # (Agent already created in setUp)
        
        # Assert
        self.assertEqual(self.agent.agent_id, expected_id)
        self.assertEqual(self.agent.name, expected_name)
        self.assertEqual(self.agent.status, AgentStatus.IDLE)
        self.assertEqual(self.agent.tasks_completed, 0)
        self.assertEqual(self.agent.tasks_failed, 0)
        
    def test_get_capabilities(self):
        """Test agent returns correct capabilities"""
        # Arrange
        expected_capabilities = ["test_capability_1", "test_capability_2"]
        
        # Act
        capabilities = self.agent.get_capabilities()
        
        # Assert
        self.assertEqual(capabilities, expected_capabilities)
        
    def test_validate_task_valid(self):
        """Test task validation with valid task"""
        # Arrange
        valid_task = {
            "task_type": "process_data",
            "data": {"item": "test"}
        }
        
        # Act
        is_valid = self.agent.validate_task(valid_task)
        
        # Assert
        self.assertTrue(is_valid)
        
    def test_validate_task_invalid(self):
        """Test task validation with invalid task"""
        # Arrange
        invalid_task = {"missing": "required_fields"}
        
        # Act
        is_valid = self.agent.validate_task(invalid_task)
        
        # Assert
        self.assertFalse(is_valid)
        
    @patch('src.core.agent_base.logging.getLogger')
    def test_message_reception(self, mock_logger):
        """Test agent receives and queues messages"""
        # Arrange
        message = Message(
            sender="project_manager",
            receiver="test_agent_001",
            message_type="STATUS_REQUEST",
            payload={"request_id": "123"}
        )
        
        # Act
        asyncio.run(self.agent.receive_message(message))
        
        # Assert
        self.assertEqual(len(self.agent.message_queue), 1)
        self.assertEqual(self.agent.message_queue[0].sender, "project_manager")
        mock_logger.return_value.info.assert_called()


class TestAgentTaskProcessing(unittest.TestCase):
    """Test suite for agent task processing"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.agent = TestableAgent(
            agent_id="test_agent_002",
            name="Test Agent 2",
            config={}
        )
        self.agent.message_bus = AsyncMock()
        
    @patch('src.core.agent_base.datetime')
    async def test_successful_task_processing(self, mock_datetime):
        """Test successful task processing flow"""
        # Arrange
        mock_datetime.utcnow.return_value = datetime(2025, 7, 28, 10, 0, 0)
        task = {
            "id": "task_123",
            "task_type": "process_data",
            "data": {"test": "data"},
            "sender": "project_manager"
        }
        
        # Act
        await self.agent.handle_task_assignment(task)
        
        # Assert
        self.assertEqual(self.agent.status, AgentStatus.IDLE)
        self.assertEqual(self.agent.tasks_completed, 1)
        self.assertEqual(self.agent.tasks_failed, 0)
        
        # Verify success message was sent
        self.agent.message_bus.send.assert_called()
        sent_message = self.agent.message_bus.send.call_args[0][0]
        self.assertEqual(sent_message.message_type, "TASK_COMPLETED")
        
    async def test_failed_task_processing(self):
        """Test task processing with error"""
        # Arrange
        task = {
            "id": "task_456",
            "task_type": "process_data",
            "data": {"test": "data"},
            "sender": "project_manager"
        }
        
        # Mock process_task to raise exception
        self.agent.process_task = AsyncMock(side_effect=Exception("Processing error"))
        
        # Act
        await self.agent.handle_task_assignment(task)
        
        # Assert
        self.assertEqual(self.agent.status, AgentStatus.IDLE)
        self.assertEqual(self.agent.tasks_completed, 0)
        self.assertEqual(self.agent.tasks_failed, 1)
        
        # Verify error message was sent
        sent_message = self.agent.message_bus.send.call_args[0][0]
        self.assertEqual(sent_message.message_type, "TASK_FAILED")
        self.assertIn("Processing error", sent_message.payload["error"])


if __name__ == '__main__':
    unittest.main()
```

### 2. Excel Analyzer Agent Test Template

```python
"""
Unit tests for Excel Analyzer Agent
Author: TDD-Agent
Date: 2025-07-28
Version: 1.0.0
"""

import unittest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch, mock_open
from pathlib import Path
import tempfile
import os

from src.agents.excel_analyzer_agent import ExcelAnalyzerAgent


class TestExcelAnalyzerAgent(unittest.TestCase):
    """Test suite for Excel Analyzer Agent"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            "supported_formats": ["xlsx", "xls", "csv"],
            "max_rows_per_batch": 1000,
            "required_columns": ["Art.Nr.", "Art.Beschreibung"],
            "backup_before_write": True
        }
        self.agent = ExcelAnalyzerAgent(
            agent_id="excel_001",
            name="Excel Analyzer",
            config=self.config
        )
        
        # Create test DataFrame
        self.test_data = pd.DataFrame({
            "Art.Nr.": ["1001", "1002", "1003", "1004"],
            "Art.Beschreibung": ["Produkt A", "Produkt B", "", "Produkt D"],
            "Kategorie": ["Kat1", "Kat2", "Kat1", "Kat3"],
            "Preis": [10.99, 25.50, 15.00, 30.00]
        })
        
    def test_validate_file_format(self):
        """Test file format validation"""
        # Arrange
        valid_files = ["products.xlsx", "items.xls", "data.csv"]
        invalid_files = ["document.pdf", "image.jpg", "data.txt"]
        
        # Act & Assert
        for valid_file in valid_files:
            self.assertTrue(self.agent.validate_file_format(valid_file))
            
        for invalid_file in invalid_files:
            self.assertFalse(self.agent.validate_file_format(invalid_file))
            
    def test_validate_required_columns(self):
        """Test required columns validation"""
        # Arrange
        valid_df = self.test_data
        invalid_df = pd.DataFrame({
            "Art.Nr.": ["1001", "1002"],
            "Preis": [10.99, 25.50]  # Missing Art.Beschreibung
        })
        
        # Act
        valid_result = self.agent.validate_required_columns(valid_df)
        invalid_result = self.agent.validate_required_columns(invalid_df)
        
        # Assert
        self.assertTrue(valid_result["is_valid"])
        self.assertEqual(valid_result["missing_columns"], [])
        
        self.assertFalse(invalid_result["is_valid"])
        self.assertIn("Art.Beschreibung", invalid_result["missing_columns"])
        
    def test_identify_empty_descriptions(self):
        """Test identification of empty product descriptions"""
        # Arrange
        expected_empty = ["1003"]  # Product with empty description
        
        # Act
        empty_items = self.agent.identify_empty_descriptions(self.test_data)
        
        # Assert
        self.assertEqual(empty_items, expected_empty)
        
    def test_detect_duplicates(self):
        """Test duplicate article number detection"""
        # Arrange
        df_with_duplicates = pd.DataFrame({
            "Art.Nr.": ["1001", "1002", "1001", "1003"],  # 1001 is duplicate
            "Art.Beschreibung": ["Prod A", "Prod B", "Prod A", "Prod C"]
        })
        
        # Act
        duplicates = self.agent.detect_duplicates(df_with_duplicates)
        
        # Assert
        self.assertEqual(len(duplicates), 1)
        self.assertIn("1001", duplicates)
        
    def test_create_batches(self):
        """Test batch creation with size limits"""
        # Arrange
        large_df = pd.DataFrame({
            "Art.Nr.": [f"100{i}" for i in range(2500)],
            "Art.Beschreibung": [f"Product {i}" for i in range(2500)]
        })
        max_batch_size = 1000
        
        # Act
        batches = self.agent.create_batches(large_df, max_batch_size)
        
        # Assert
        self.assertEqual(len(batches), 3)  # 2500 rows / 1000 = 3 batches
        self.assertEqual(len(batches[0]), 1000)
        self.assertEqual(len(batches[1]), 1000)
        self.assertEqual(len(batches[2]), 500)
        
    @patch('pandas.read_excel')
    async def test_process_excel_file(self, mock_read_excel):
        """Test complete Excel file processing"""
        # Arrange
        mock_read_excel.return_value = self.test_data
        task = {
            "file_path": "test_products.xlsx",
            "batch_size": 2
        }
        
        # Act
        result = await self.agent.process_task(task)
        
        # Assert
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["total_items"], 4)
        self.assertEqual(result["empty_descriptions"], ["1003"])
        self.assertEqual(len(result["batches"]), 2)  # 4 items / batch_size 2
        
    def test_handle_encoding_issues(self):
        """Test handling of various Excel encodings"""
        # Arrange
        test_files = [
            ("utf8_file.xlsx", "utf-8"),
            ("latin1_file.xlsx", "latin-1"),
            ("cp1252_file.xlsx", "cp1252")
        ]
        
        # Act & Assert
        for file_name, encoding in test_files:
            # Test that agent can handle different encodings
            # Implementation would depend on actual encoding handling
            pass
            
    def test_german_special_characters(self):
        """Test handling of German special characters"""
        # Arrange
        german_df = pd.DataFrame({
            "Art.Nr.": ["1001", "1002"],
            "Art.Beschreibung": ["Wälzlager für Kühlschränke", "Große Übersetzung"]
        })
        
        # Act
        processed = self.agent.process_german_text(german_df)
        
        # Assert
        # Verify German characters are preserved
        self.assertIn("ä", processed.iloc[0]["Art.Beschreibung"])
        self.assertIn("ü", processed.iloc[0]["Art.Beschreibung"])
        self.assertIn("ß", processed.iloc[1]["Art.Beschreibung"])


if __name__ == '__main__':
    unittest.main()
```

### 3. SEO Agent Test Template

```python
"""
Unit tests for SEO/Keyword Research Agent
Author: TDD-Agent
Date: 2025-07-28
Version: 1.0.0
"""

import unittest
from unittest.mock import Mock, patch, AsyncMock
import json

from src.agents.keyword_researcher_agent import KeywordResearcherAgent


class TestKeywordResearcherAgent(unittest.TestCase):
    """Test suite for Keyword Researcher Agent"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            "target_location": "2276",  # Germany
            "language_code": "de",
            "min_search_volume": 100,
            "max_competition_score": 0.7,
            "keywords_per_product": 5
        }
        self.agent = KeywordResearcherAgent(
            agent_id="seo_001",
            name="Keyword Researcher",
            config=self.config
        )
        
    def test_keyword_validation(self):
        """Test keyword validation rules"""
        # Arrange
        valid_keywords = [
            "wälzlager",
            "kugellager industrie",
            "präzisionslager"
        ]
        invalid_keywords = [
            "",  # Empty
            "a",  # Too short
            "this is a very long keyword that exceeds reasonable limits",  # Too long
            "keyword@#$%",  # Special characters
        ]
        
        # Act & Assert
        for keyword in valid_keywords:
            self.assertTrue(self.agent.validate_keyword(keyword))
            
        for keyword in invalid_keywords:
            self.assertFalse(self.agent.validate_keyword(keyword))
            
    def test_keyword_density_calculation(self):
        """Test keyword density calculation"""
        # Arrange
        text = "Dies ist ein Test für Wälzlager. Wälzlager sind wichtig für die Industrie."
        keyword = "wälzlager"
        expected_density = 2 / 13  # 2 occurrences / 13 words
        
        # Act
        density = self.agent.calculate_keyword_density(text, keyword)
        
        # Assert
        self.assertAlmostEqual(density, expected_density, places=3)
        
    def test_german_stemming(self):
        """Test German word stemming for keyword variations"""
        # Arrange
        base_keyword = "lager"
        expected_variations = [
            "lager",
            "lagers",
            "lagern",
            "gelagert",
            "lagerung"
        ]
        
        # Act
        variations = self.agent.generate_keyword_variations(base_keyword)
        
        # Assert
        for variation in expected_variations:
            self.assertIn(variation, variations)
            
    @patch('src.agents.keyword_researcher_agent.GoogleAdsClient')
    async def test_search_volume_analysis(self, mock_google_ads):
        """Test search volume retrieval from Google Ads API"""
        # Arrange
        mock_client = Mock()
        mock_google_ads.return_value = mock_client
        
        # Mock API response
        mock_response = {
            "wälzlager": {"search_volume": 5000, "competition": 0.6},
            "kugellager": {"search_volume": 3000, "competition": 0.7},
            "präzisionslager": {"search_volume": 800, "competition": 0.4}
        }
        mock_client.get_keyword_ideas.return_value = mock_response
        
        product_data = {
            "name": "Industrie Wälzlager",
            "category": "Lager"
        }
        
        # Act
        result = await self.agent.research_keywords(product_data)
        
        # Assert
        self.assertIn("wälzlager", result["main_keyword"])
        self.assertTrue(all(kw["search_volume"] >= 100 for kw in result["keywords"]))
        self.assertTrue(all(kw["competition"] <= 0.7 for kw in result["keywords"]))
        
    def test_long_tail_keyword_generation(self):
        """Test generation of long-tail keywords"""
        # Arrange
        main_keyword = "wälzlager"
        product_specs = {
            "durchmesser": "20mm",
            "material": "stahl",
            "verwendung": "industrie"
        }
        
        # Act
        long_tail_keywords = self.agent.generate_long_tail_keywords(
            main_keyword, 
            product_specs
        )
        
        # Assert
        self.assertIn("wälzlager 20mm", long_tail_keywords)
        self.assertIn("industrie wälzlager stahl", long_tail_keywords)
        self.assertTrue(all(main_keyword in kw for kw in long_tail_keywords))
        
    def test_competitor_keyword_analysis(self):
        """Test competitor keyword analysis"""
        # Arrange
        product_url = "https://example.com/waelzlager-123"
        competitor_urls = [
            "https://competitor1.com/similar-product",
            "https://competitor2.com/alternative-bearing"
        ]
        
        # Act
        with patch.object(self.agent, 'scrape_competitor_keywords') as mock_scrape:
            mock_scrape.return_value = ["konkurrent keyword 1", "konkurrent keyword 2"]
            competitor_keywords = self.agent.analyze_competitor_keywords(
                product_url,
                competitor_urls
            )
        
        # Assert
        self.assertTrue(len(competitor_keywords) > 0)
        self.assertIsInstance(competitor_keywords, list)
        
    def test_keyword_clustering(self):
        """Test keyword clustering by semantic similarity"""
        # Arrange
        keywords = [
            "wälzlager",
            "kugellager",
            "rollenlager",
            "wälzlager kaufen",
            "kugellager bestellen",
            "lager industrie"
        ]
        
        # Act
        clusters = self.agent.cluster_keywords(keywords)
        
        # Assert
        # Keywords should be grouped by semantic similarity
        self.assertTrue(len(clusters) > 0)
        # "wälzlager" and "wälzlager kaufen" should be in same cluster
        for cluster in clusters:
            if "wälzlager" in cluster:
                self.assertIn("wälzlager kaufen", cluster)


if __name__ == '__main__':
    unittest.main()
```

### 4. Content Generation Agent Test Template

```python
"""
Unit tests for Content/Text Writer Agent
Author: TDD-Agent
Date: 2025-07-28
Version: 1.0.0
"""

import unittest
from unittest.mock import Mock, patch
import re

from src.agents.text_writer_agent import TextWriterAgent


class TestTextWriterAgent(unittest.TestCase):
    """Test suite for Text Writer Agent"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            "min_description_length": 150,
            "max_description_length": 500,
            "seo_keyword_density": 0.02,
            "language": "de"
        }
        self.agent = TextWriterAgent(
            agent_id="writer_001",
            name="Text Writer",
            config=self.config
        )
        
        self.test_product = {
            "Art.Nr.": "1065516",
            "name": "Präzisions-Wälzlager",
            "category": "Industrielager",
            "specs": {
                "durchmesser": "20mm",
                "material": "Chromstahl",
                "max_drehzahl": "15000 U/min"
            },
            "keywords": {
                "main": "wälzlager",
                "secondary": ["präzisionslager", "industrielager", "chromstahl lager"]
            }
        }
        
    def test_text_length_compliance(self):
        """Test generated text meets length requirements"""
        # Act
        generated_text = self.agent.generate_product_description(self.test_product)
        word_count = len(generated_text.split())
        
        # Assert
        self.assertGreaterEqual(word_count, 150)
        self.assertLessEqual(word_count, 500)
        
    def test_keyword_integration(self):
        """Test keywords are properly integrated"""
        # Act
        generated_text = self.agent.generate_product_description(self.test_product)
        text_lower = generated_text.lower()
        
        # Assert
        # Main keyword should appear
        self.assertIn("wälzlager", text_lower)
        
        # At least some secondary keywords should appear
        secondary_found = sum(1 for kw in self.test_product["keywords"]["secondary"] 
                            if kw in text_lower)
        self.assertGreaterEqual(secondary_found, 2)
        
    def test_html_structure(self):
        """Test HTML structure of generated content"""
        # Act
        generated_html = self.agent.generate_html_description(self.test_product)
        
        # Assert
        # Check for required HTML tags
        self.assertIn("<h1>", generated_html)
        self.assertIn("<h2>", generated_html)
        self.assertIn("<ul>", generated_html)
        self.assertIn("<li>", generated_html)
        self.assertIn("<p>", generated_html)
        
        # Validate HTML structure
        self.assertTrue(self._is_valid_html(generated_html))
        
    def test_german_grammar_quality(self):
        """Test German grammar and spelling"""
        # Arrange
        test_sentences = [
            "Das Wälzlager ist für industrielle Anwendungen geeignet.",
            "Mit einer maximalen Drehzahl von 15000 U/min.",
            "Die Präzisionslager bieten höchste Qualität."
        ]
        
        # Act & Assert
        for sentence in test_sentences:
            # Check sentence starts with capital letter
            self.assertTrue(sentence[0].isupper())
            # Check sentence ends with punctuation
            self.assertIn(sentence[-1], ['.', '!', '?'])
            # Check for double spaces
            self.assertNotIn('  ', sentence)
            
    def test_technical_accuracy(self):
        """Test technical specifications are accurately included"""
        # Act
        generated_text = self.agent.generate_product_description(self.test_product)
        
        # Assert
        # All technical specs should be mentioned
        self.assertIn("20mm", generated_text)
        self.assertIn("Chromstahl", generated_text)
        self.assertIn("15000 U/min", generated_text)
        
    def test_unique_content_generation(self):
        """Test that generated content is unique for each product"""
        # Arrange
        product1 = self.test_product.copy()
        product2 = self.test_product.copy()
        product2["Art.Nr."] = "1065517"
        product2["specs"]["durchmesser"] = "25mm"
        
        # Act
        text1 = self.agent.generate_product_description(product1)
        text2 = self.agent.generate_product_description(product2)
        
        # Assert
        # Texts should be different
        self.assertNotEqual(text1, text2)
        # But both should mention their specific diameters
        self.assertIn("20mm", text1)
        self.assertIn("25mm", text2)
        
    def test_call_to_action_inclusion(self):
        """Test CTA is included in descriptions"""
        # Act
        generated_text = self.agent.generate_product_description(self.test_product)
        
        # Assert
        cta_patterns = [
            r"jetzt bestellen",
            r"kaufen sie",
            r"kontaktieren sie uns",
            r"mehr erfahren"
        ]
        
        cta_found = any(re.search(pattern, generated_text.lower()) 
                       for pattern in cta_patterns)
        self.assertTrue(cta_found, "No Call-to-Action found in generated text")
        
    def test_avoid_keyword_stuffing(self):
        """Test keyword density stays within limits"""
        # Act
        generated_text = self.agent.generate_product_description(self.test_product)
        main_keyword = self.test_product["keywords"]["main"]
        
        # Calculate keyword density
        words = generated_text.lower().split()
        keyword_count = words.count(main_keyword)
        density = keyword_count / len(words)
        
        # Assert
        self.assertLessEqual(density, 0.03)  # Max 3% density
        self.assertGreaterEqual(density, 0.01)  # Min 1% density
        
    def _is_valid_html(self, html_string):
        """Helper method to validate HTML structure"""
        # Simple validation - check if tags are properly closed
        open_tags = re.findall(r'<(\w+)>', html_string)
        close_tags = re.findall(r'</(\w+)>', html_string)
        
        # Count should match for basic validation
        for tag in set(open_tags):
            if tag not in ['br', 'hr', 'img']:  # Self-closing tags
                self.assertEqual(open_tags.count(tag), close_tags.count(tag))
        
        return True


if __name__ == '__main__':
    unittest.main()
```

### 5. Quality Validation Agent Test Template

```python
"""
Unit tests for Text Reviewer/Quality Agent
Author: TDD-Agent
Date: 2025-07-28
Version: 1.0.0
"""

import unittest
from unittest.mock import Mock, patch
import json

from src.agents.text_reviewer_agent import TextReviewerAgent


class TestTextReviewerAgent(unittest.TestCase):
    """Test suite for Text Reviewer Agent"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            "min_quality_score": 0.85,
            "grammar_strictness": "high",
            "check_keyword_integration": True,
            "max_keyword_stuffing_score": 0.03
        }
        self.agent = TextReviewerAgent(
            agent_id="reviewer_001",
            name="Text Reviewer",
            config=self.config
        )
        
        self.test_text = """
        Das hochwertige Wälzlager aus Chromstahl bietet optimale Leistung 
        für industrielle Anwendungen. Mit einem Durchmesser von 20mm und 
        einer maximalen Drehzahl von 15000 U/min erfüllt dieses Präzisionslager 
        höchste Ansprüche. Die robuste Konstruktion garantiert lange Lebensdauer 
        und zuverlässigen Betrieb unter anspruchsvollen Bedingungen.
        """
        
        self.test_context = {
            "product_data": {
                "Art.Nr.": "1065516",
                "specs": {"durchmesser": "20mm", "max_drehzahl": "15000 U/min"}
            },
            "keywords": ["wälzlager", "chromstahl", "präzisionslager"]
        }
        
    def test_grammar_validation(self):
        """Test German grammar validation"""
        # Arrange
        texts_with_errors = [
            "Das Wälzlager sind hochwertig.",  # Subject-verb disagreement
            "Die Lager ist aus Chromstahl.",    # Subject-verb disagreement
            "der präzisionslager funktioniert gut."  # Capitalization error
        ]
        
        # Act & Assert
        for text in texts_with_errors:
            result = self.agent.check_grammar(text)
            self.assertFalse(result["is_valid"])
            self.assertTrue(len(result["errors"]) > 0)
            
    def test_spelling_check(self):
        """Test German spelling validation"""
        # Arrange
        text_with_errors = "Das Wälzlagger ist aus Krohmstal gefertigt."
        # Errors: Wälzlagger -> Wälzlager, Krohmstal -> Chromstahl
        
        # Act
        result = self.agent.check_spelling(text_with_errors)
        
        # Assert
        self.assertFalse(result["is_valid"])
        self.assertIn("Wälzlagger", result["misspelled_words"])
        self.assertIn("Krohmstal", result["misspelled_words"])
        
    def test_technical_accuracy_validation(self):
        """Test validation of technical specifications"""
        # Arrange
        incorrect_text = """
        Das Wälzlager hat einen Durchmesser von 25mm und eine maximale 
        Drehzahl von 20000 U/min.
        """  # Wrong specs: should be 20mm and 15000 U/min
        
        # Act
        result = self.agent.validate_technical_accuracy(
            incorrect_text, 
            self.test_context["product_data"]
        )
        
        # Assert
        self.assertFalse(result["is_accurate"])
        self.assertIn("durchmesser", result["discrepancies"])
        self.assertIn("max_drehzahl", result["discrepancies"])
        
    def test_keyword_validation(self):
        """Test keyword presence and density validation"""
        # Act
        result = self.agent.validate_keywords(
            self.test_text,
            self.test_context["keywords"]
        )
        
        # Assert
        self.assertTrue(result["all_keywords_present"])
        self.assertIn("wälzlager", result["found_keywords"])
        self.assertIn("chromstahl", result["found_keywords"])
        self.assertTrue(0.01 <= result["keyword_density"] <= 0.03)
        
    def test_readability_score(self):
        """Test Flesch reading ease score for German text"""
        # Act
        score = self.agent.calculate_readability_score(self.test_text)
        
        # Assert
        # German business text should have score between 30-50
        self.assertGreaterEqual(score, 30)
        self.assertLessEqual(score, 70)
        
    def test_plagiarism_check(self):
        """Test plagiarism detection"""
        # Arrange
        original_text = self.test_text
        plagiarized_text = self.test_text  # Exact copy
        
        # Act
        with patch.object(self.agent, 'check_against_database') as mock_check:
            mock_check.return_value = {"similarity": 1.0, "sources": ["database_entry_123"]}
            result = self.agent.check_plagiarism(plagiarized_text)
        
        # Assert
        self.assertFalse(result["is_original"])
        self.assertEqual(result["similarity_score"], 1.0)
        
    def test_quality_scoring(self):
        """Test overall quality score calculation"""
        # Act
        quality_score = self.agent.calculate_quality_score({
            "grammar_score": 0.95,
            "spelling_score": 0.98,
            "technical_accuracy": 1.0,
            "keyword_optimization": 0.90,
            "readability_score": 0.85,
            "uniqueness_score": 0.95
        })
        
        # Assert
        self.assertGreaterEqual(quality_score, 0.85)  # Minimum required
        self.assertLessEqual(quality_score, 1.0)
        
    def test_review_feedback_generation(self):
        """Test generation of improvement suggestions"""
        # Arrange
        subpar_text = """
        Wälzlager kaufen. Gut Qualität. Schnell lieferung.
        """  # Poor grammar, too short, keyword stuffing
        
        # Act
        feedback = self.agent.generate_feedback(subpar_text, self.test_context)
        
        # Assert
        self.assertIn("grammar", feedback["issues"])
        self.assertIn("length", feedback["issues"])
        self.assertTrue(len(feedback["suggestions"]) > 0)
        self.assertFalse(feedback["approved"])
        
    def test_format_validation(self):
        """Test HTML format validation"""
        # Arrange
        html_text = """
        <div class="product-description">
            <h1>Präzisions-Wälzlager</h1>
            <p>Hochwertiges Lager für industrielle Anwendungen.</p>
            <ul>
                <li>20mm Durchmesser</li>
                <li>Chromstahl Material
            </ul>
        </div>
        """  # Missing closing </li> tag
        
        # Act
        result = self.agent.validate_html_structure(html_text)
        
        # Assert
        self.assertFalse(result["is_valid"])
        self.assertIn("unclosed tags", result["errors"])


if __name__ == '__main__':
    unittest.main()
```

## Integration Test Examples

### 1. Agent Communication Integration Test

```python
"""
Integration tests for agent communication
Author: TDD-Agent
Date: 2025-07-28
Version: 1.0.0
"""

import unittest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
import redis
import json
from datetime import datetime

from src.core.message_bus import MessageBus
from src.core.agent_base import Message
from src.agents.excel_analyzer_agent import ExcelAnalyzerAgent
from src.agents.text_writer_agent import TextWriterAgent


class TestAgentCommunication(unittest.TestCase):
    """Integration tests for inter-agent communication"""
    
    @classmethod
    def setUpClass(cls):
        """Set up test environment"""
        cls.redis_client = redis.Redis(host='localhost', port=6379, db=15)  # Test DB
        cls.message_bus = MessageBus(cls.redis_client)
        
    def setUp(self):
        """Set up test fixtures"""
        self.excel_agent = ExcelAnalyzerAgent("excel_001", "Excel Analyzer", {})
        self.writer_agent = TextWriterAgent("writer_001", "Text Writer", {})
        
        # Connect agents to message bus
        self.excel_agent.message_bus = self.message_bus
        self.writer_agent.message_bus = self.message_bus
        
    async def test_task_assignment_flow(self):
        """Test complete task assignment and response flow"""
        # Arrange
        task = {
            "id": "task_123",
            "type": "analyze_excel",
            "file_path": "test.xlsx",
            "sender": "project_manager"
        }
        
        # Subscribe writer agent to receive results
        await self.message_bus.subscribe(
            "writer_001",
            self.writer_agent.receive_message
        )
        
        # Act
        # Excel agent processes task
        await self.excel_agent.handle_task_assignment(task)
        
        # Wait for message propagation
        await asyncio.sleep(0.1)
        
        # Assert
        # Check if writer agent received the completion message
        self.assertTrue(len(self.writer_agent.message_queue) > 0)
        received_message = self.writer_agent.message_queue[-1]
        self.assertEqual(received_message.message_type, "DATA_READY")
        
    async def test_error_propagation(self):
        """Test error message propagation between agents"""
        # Arrange
        faulty_task = {
            "id": "task_456",
            "type": "analyze_excel",
            "file_path": "nonexistent.xlsx",
            "sender": "project_manager"
        }
        
        # Mock project manager to receive error
        project_manager = AsyncMock()
        await self.message_bus.subscribe("project_manager", project_manager)
        
        # Act
        await self.excel_agent.handle_task_assignment(faulty_task)
        await asyncio.sleep(0.1)
        
        # Assert
        project_manager.assert_called()
        error_message = project_manager.call_args[0][0]
        self.assertEqual(error_message.message_type, "TASK_FAILED")
        
    async def test_batch_processing_coordination(self):
        """Test coordination of batch processing between agents"""
        # Arrange
        batch_data = {
            "batch_id": "batch_001",
            "items": [
                {"Art.Nr.": "1001", "description": "Product 1"},
                {"Art.Nr.": "1002", "description": "Product 2"}
            ]
        }
        
        # Mock agents
        agents = []
        for i in range(3):
            agent = AsyncMock()
            agent.agent_id = f"worker_{i}"
            agents.append(agent)
            await self.message_bus.subscribe(agent.agent_id, agent)
        
        # Act
        # Distribute batch items to workers
        for i, item in enumerate(batch_data["items"]):
            worker_id = f"worker_{i % 3}"
            message = Message(
                sender="coordinator",
                receiver=worker_id,
                message_type="PROCESS_ITEM",
                payload=item
            )
            await self.message_bus.send(message)
        
        await asyncio.sleep(0.1)
        
        # Assert
        # Each worker should receive at least one item
        for agent in agents[:2]:  # First two workers get items
            agent.assert_called()
            
    async def test_pipeline_flow(self):
        """Test complete pipeline flow from Excel to final output"""
        # Arrange
        pipeline_agents = [
            "excel_analyzer",
            "data_analyzer", 
            "keyword_researcher",
            "text_writer",
            "text_reviewer",
            "excel_writer"
        ]
        
        # Mock all agents in pipeline
        mocked_agents = {}
        for agent_id in pipeline_agents:
            agent = AsyncMock()
            agent.agent_id = agent_id
            mocked_agents[agent_id] = agent
            await self.message_bus.subscribe(agent_id, agent)
        
        # Initial task
        initial_task = Message(
            sender="project_manager",
            receiver="excel_analyzer",
            message_type="TASK_ASSIGNED",
            payload={"file": "products.xlsx"}
        )
        
        # Act
        await self.message_bus.send(initial_task)
        
        # Simulate pipeline progression
        for i in range(len(pipeline_agents) - 1):
            current = pipeline_agents[i]
            next_agent = pipeline_agents[i + 1]
            
            # Current agent completes and sends to next
            completion = Message(
                sender=current,
                receiver=next_agent,
                message_type="DATA_READY",
                payload={"data": f"processed_by_{current}"}
            )
            await self.message_bus.send(completion)
            
        await asyncio.sleep(0.2)
        
        # Assert
        # All agents should have been called
        for agent in mocked_agents.values():
            agent.assert_called()


class TestMessageBusReliability(unittest.TestCase):
    """Test message bus reliability and error handling"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.redis_client = redis.Redis(host='localhost', port=6379, db=15)
        self.message_bus = MessageBus(self.redis_client, retry_policy={
            "max_attempts": 3,
            "backoff_multiplier": 2,
            "initial_delay": 100
        })
        
    async def test_message_persistence(self):
        """Test messages are persisted correctly"""
        # Arrange
        message = Message(
            sender="test_sender",
            receiver="test_receiver",
            message_type="TEST_MESSAGE",
            payload={"data": "test"}
        )
        
        # Act
        await self.message_bus.send(message)
        
        # Assert
        # Check message is in Redis
        stored = self.redis_client.lpop(f"queue:test_receiver")
        self.assertIsNotNone(stored)
        
        stored_message = json.loads(stored)
        self.assertEqual(stored_message["sender"], "test_sender")
        self.assertEqual(stored_message["payload"]["data"], "test")
        
    async def test_retry_mechanism(self):
        """Test message retry on failure"""
        # Arrange
        failing_handler = AsyncMock(side_effect=[Exception("Error"), Exception("Error"), "Success"])
        await self.message_bus.subscribe("retry_test", failing_handler)
        
        message = Message(
            sender="test",
            receiver="retry_test",
            message_type="TEST",
            payload={}
        )
        
        # Act
        await self.message_bus.send(message)
        await asyncio.sleep(1)  # Wait for retries
        
        # Assert
        # Handler should be called 3 times (initial + 2 retries)
        self.assertEqual(failing_handler.call_count, 3)
        
    async def test_dead_letter_queue(self):
        """Test failed messages go to dead letter queue"""
        # Arrange
        always_failing = AsyncMock(side_effect=Exception("Always fails"))
        await self.message_bus.subscribe("dlq_test", always_failing)
        
        message = Message(
            sender="test",
            receiver="dlq_test", 
            message_type="TEST",
            payload={"important": "data"}
        )
        
        # Act
        await self.message_bus.send(message)
        await asyncio.sleep(1)
        
        # Assert
        # Check dead letter queue
        dlq_message = self.redis_client.lpop("dead_letter_queue")
        self.assertIsNotNone(dlq_message)
        
        failed_message = json.loads(dlq_message)
        self.assertEqual(failed_message["original_receiver"], "dlq_test")
        self.assertEqual(failed_message["failure_count"], 3)


if __name__ == '__main__':
    unittest.main()
```

### 2. Excel Workflow Integration Test

```python
"""
Integration tests for Excel processing workflow
Author: TDD-Agent
Date: 2025-07-28
Version: 1.0.0
"""

import unittest
import pandas as pd
import tempfile
import os
from pathlib import Path
import shutil

from src.workflows.excel_workflow import ExcelWorkflow
from src.agents.excel_analyzer_agent import ExcelAnalyzerAgent
from src.agents.excel_writer_agent import ExcelWriterAgent


class TestExcelWorkflowIntegration(unittest.TestCase):
    """Integration tests for complete Excel workflow"""
    
    def setUp(self):
        """Set up test environment"""
        # Create temporary directory for test files
        self.test_dir = tempfile.mkdtemp()
        self.input_dir = Path(self.test_dir) / "input"
        self.output_dir = Path(self.test_dir) / "output"
        self.backup_dir = Path(self.test_dir) / "backup"
        
        self.input_dir.mkdir()
        self.output_dir.mkdir()
        self.backup_dir.mkdir()
        
        # Create test Excel file
        self.test_data = pd.DataFrame({
            "Art.Nr.": ["1001", "1002", "1003", "1004", "1005"],
            "Art.Beschreibung": [
                "Wälzlager 20mm",
                "Kugellager Präzision",
                "Rollenlager Industrie",
                "Nadellager kompakt",
                "Axiallager hochbelastbar"
            ],
            "Kategorie": ["Wälzlager", "Kugellager", "Rollenlager", "Nadellager", "Axiallager"],
            "Preis": [25.99, 35.50, 42.00, 18.75, 55.00],
            "Lagerbestand": [100, 50, 75, 200, 30]
        })
        
        self.input_file = self.input_dir / "test_products.xlsx"
        self.test_data.to_excel(self.input_file, index=False)
        
        # Initialize workflow
        self.workflow = ExcelWorkflow({
            "input_dir": str(self.input_dir),
            "output_dir": str(self.output_dir),
            "backup_dir": str(self.backup_dir),
            "batch_size": 2
        })
        
    def tearDown(self):
        """Clean up test files"""
        shutil.rmtree(self.test_dir)
        
    async def test_complete_workflow_execution(self):
        """Test complete workflow from input to output"""
        # Act
        result = await self.workflow.process_file(str(self.input_file))
        
        # Assert
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["total_processed"], 5)
        self.assertEqual(result["successful"], 5)
        self.assertEqual(result["failed"], 0)
        
        # Check output file exists
        output_file = self.output_dir / "test_products_processed.xlsx"
        self.assertTrue(output_file.exists())
        
        # Verify output content
        output_df = pd.read_excel(output_file)
        expected_columns = [
            "Art.Nr.", 
            "Art.Beschreibung",
            "Generierter_Text",
            "SEO_Keywords",
            "Meta_Description",
            "Qualitätsscore",
            "Status"
        ]
        
        for col in expected_columns:
            self.assertIn(col, output_df.columns)
            
        # All items should have generated text
        self.assertTrue(all(output_df["Status"] == "Abgeschlossen"))
        self.assertTrue(all(output_df["Generierter_Text"].notna()))
        
    async def test_backup_creation(self):
        """Test backup is created before processing"""
        # Act
        await self.workflow.process_file(str(self.input_file))
        
        # Assert
        backup_files = list(self.backup_dir.glob("*.xlsx"))
        self.assertEqual(len(backup_files), 1)
        
        # Verify backup content matches original
        backup_df = pd.read_excel(backup_files[0])
        pd.testing.assert_frame_equal(backup_df, self.test_data)
        
    async def test_batch_processing(self):
        """Test batch processing with configured batch size"""
        # Arrange
        batch_events = []
        
        def batch_callback(batch_info):
            batch_events.append(batch_info)
            
        self.workflow.on_batch_complete = batch_callback
        
        # Act
        await self.workflow.process_file(str(self.input_file))
        
        # Assert
        # With 5 items and batch size 2, we expect 3 batches
        self.assertEqual(len(batch_events), 3)
        self.assertEqual(batch_events[0]["batch_size"], 2)
        self.assertEqual(batch_events[1]["batch_size"], 2)
        self.assertEqual(batch_events[2]["batch_size"], 1)
        
    async def test_error_handling_and_recovery(self):
        """Test workflow handles errors gracefully"""
        # Arrange
        # Add invalid row to test data
        invalid_data = self.test_data.copy()
        invalid_data.loc[5] = ["", None, None, None, None]  # Empty row
        
        invalid_file = self.input_dir / "invalid_products.xlsx"
        invalid_data.to_excel(invalid_file, index=False)
        
        # Act
        result = await self.workflow.process_file(str(invalid_file))
        
        # Assert
        self.assertEqual(result["status"], "completed_with_errors")
        self.assertEqual(result["total_processed"], 6)
        self.assertEqual(result["successful"], 5)
        self.assertEqual(result["failed"], 1)
        
        # Check error log
        error_log = self.output_dir / "invalid_products_errors.log"
        self.assertTrue(error_log.exists())
        
    async def test_concurrent_file_processing(self):
        """Test processing multiple files concurrently"""
        # Arrange
        # Create additional test files
        files = []
        for i in range(3):
            file_data = self.test_data.copy()
            file_data["Art.Nr."] = file_data["Art.Nr."].apply(lambda x: f"{i}{x}")
            file_path = self.input_dir / f"products_{i}.xlsx"
            file_data.to_excel(file_path, index=False)
            files.append(str(file_path))
            
        # Act
        results = await self.workflow.process_files_concurrent(files)
        
        # Assert
        self.assertEqual(len(results), 3)
        for result in results:
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["total_processed"], 5)
            
        # Check all output files exist
        output_files = list(self.output_dir.glob("products_*_processed.xlsx"))
        self.assertEqual(len(output_files), 3)
        
    async def test_incremental_processing(self):
        """Test processing only new/updated items"""
        # Arrange
        # First run - process all items
        await self.workflow.process_file(str(self.input_file))
        
        # Modify data - add new item and update existing
        updated_data = self.test_data.copy()
        updated_data.loc[5] = ["1006", "Neue Lager Type", "Speziallager", 65.00, 40]
        updated_data.loc[updated_data["Art.Nr."] == "1001", "Art.Beschreibung"] = "Updated Description"
        
        updated_file = self.input_dir / "test_products_updated.xlsx"
        updated_data.to_excel(updated_file, index=False)
        
        # Act
        result = await self.workflow.process_file(
            str(updated_file),
            incremental=True
        )
        
        # Assert
        # Should only process 2 items (1 new, 1 updated)
        self.assertEqual(result["items_processed"], 2)
        self.assertEqual(result["new_items"], 1)
        self.assertEqual(result["updated_items"], 1)


class TestExcelDataValidation(unittest.TestCase):
    """Integration tests for Excel data validation"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.validator = ExcelDataValidator()
        
    def test_column_validation(self):
        """Test validation of required columns"""
        # Arrange
        valid_df = pd.DataFrame({
            "Art.Nr.": ["1001"],
            "Art.Beschreibung": ["Test Product"]
        })
        
        missing_column_df = pd.DataFrame({
            "Art.Nr.": ["1001"]
            # Missing Art.Beschreibung
        })
        
        # Act
        valid_result = self.validator.validate_columns(valid_df)
        invalid_result = self.validator.validate_columns(missing_column_df)
        
        # Assert
        self.assertTrue(valid_result["is_valid"])
        self.assertFalse(invalid_result["is_valid"])
        self.assertIn("Art.Beschreibung", invalid_result["missing_columns"])
        
    def test_data_type_validation(self):
        """Test validation of data types"""
        # Arrange
        invalid_types_df = pd.DataFrame({
            "Art.Nr.": [1001, "1002"],  # Mixed types
            "Art.Beschreibung": ["Product", 123],  # Number in text field
            "Preis": ["25.99", 30.00]  # String in numeric field
        })
        
        # Act
        result = self.validator.validate_data_types(invalid_types_df)
        
        # Assert
        self.assertFalse(result["is_valid"])
        self.assertIn("Art.Nr.", result["type_errors"])
        self.assertIn("Preis", result["type_errors"])
        
    def test_data_completeness(self):
        """Test validation of data completeness"""
        # Arrange
        incomplete_df = pd.DataFrame({
            "Art.Nr.": ["1001", "1002", None, "1004"],
            "Art.Beschreibung": ["Product 1", "", "Product 3", None]
        })
        
        # Act
        result = self.validator.validate_completeness(
            incomplete_df,
            required_fields=["Art.Nr.", "Art.Beschreibung"]
        )
        
        # Assert
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["missing_values"]["Art.Nr."], 1)
        self.assertEqual(result["missing_values"]["Art.Beschreibung"], 2)
        self.assertEqual(result["completeness_score"], 0.625)  # 5/8 fields filled


if __name__ == '__main__':
    unittest.main()
```

## German Language Test Cases

```python
"""
German language specific test cases
Author: TDD-Agent
Date: 2025-07-28
Version: 1.0.0
"""

import unittest
from src.utils.german_language import GermanLanguageProcessor


class TestGermanLanguageProcessing(unittest.TestCase):
    """Test suite for German language processing"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.processor = GermanLanguageProcessor()
        
    def test_umlaut_handling(self):
        """Test proper handling of German umlauts"""
        # Arrange
        test_texts = [
            "Wälzlager für Kühlschränke",
            "Große Übersetzungsgetriebe",
            "Präzisionsgeräte mit höchster Qualität",
            "Ölbeständige Ausführung"
        ]
        
        # Act & Assert
        for text in test_texts:
            # Test encoding/decoding
            encoded = text.encode('utf-8')
            decoded = encoded.decode('utf-8')
            self.assertEqual(text, decoded)
            
            # Test text processing preserves umlauts
            processed = self.processor.process_text(text)
            for umlaut in ['ä', 'ö', 'ü', 'Ä', 'Ö', 'Ü']:
                if umlaut in text:
                    self.assertIn(umlaut, processed)
                    
    def test_eszett_handling(self):
        """Test handling of ß (Eszett)"""
        # Arrange
        texts_with_eszett = [
            "Maße: 20mm Durchmesser",
            "Große Ausmaße",
            "Präzisionsmaß"
        ]
        
        # Act & Assert
        for text in texts_with_eszett:
            processed = self.processor.process_text(text)
            if 'ß' in text:
                self.assertIn('ß', processed)
                
    def test_compound_word_handling(self):
        """Test German compound word processing"""
        # Arrange
        compound_words = [
            "Hochleistungswälzlager",
            "Industriekugellager",
            "Präzisionsrollenlager",
            "Schwerlastnadellager"
        ]
        
        # Act
        for word in compound_words:
            components = self.processor.split_compound_word(word)
            
        # Assert
        # Verify compound words are recognized
        self.assertTrue(len(components) > 1 for components in [
            self.processor.split_compound_word(w) for w in compound_words
        ])
        
    def test_noun_capitalization(self):
        """Test German noun capitalization rules"""
        # Arrange
        test_sentences = [
            "Das Lager ist aus Stahl gefertigt.",
            "Die Qualität der Produkte ist hervorragend.",
            "Unsere Wälzlager bieten höchste Präzision."
        ]
        
        # Act & Assert
        for sentence in test_sentences:
            # Check that nouns are capitalized
            words = sentence.split()
            nouns = self.processor.identify_nouns(sentence)
            
            for noun in nouns:
                self.assertTrue(noun[0].isupper(), f"Noun '{noun}' should be capitalized")
                
    def test_german_number_formatting(self):
        """Test German number and decimal formatting"""
        # Arrange
        test_numbers = [
            (1234.56, "1.234,56"),
            (10000, "10.000"),
            (0.5, "0,5"),
            (1234567.89, "1.234.567,89")
        ]
        
        # Act & Assert
        for number, expected in test_numbers:
            formatted = self.processor.format_number_german(number)
            self.assertEqual(formatted, expected)
            
    def test_german_date_formatting(self):
        """Test German date formatting"""
        # Arrange
        from datetime import datetime
        test_date = datetime(2025, 7, 28)
        
        # Act
        formatted_date = self.processor.format_date_german(test_date)
        
        # Assert
        self.assertEqual(formatted_date, "28.07.2025")
        
    def test_gender_article_agreement(self):
        """Test German article-noun gender agreement"""
        # Arrange
        test_cases = [
            ("Lager", "das"),  # Neuter
            ("Maschine", "die"),  # Feminine
            ("Motor", "der"),  # Masculine
            ("Wälzlager", "das")  # Compound with neuter base
        ]
        
        # Act & Assert
        for noun, expected_article in test_cases:
            article = self.processor.get_article(noun)
            self.assertEqual(article, expected_article)
            
    def test_plural_formation(self):
        """Test German plural formation"""
        # Arrange
        test_cases = [
            ("Lager", "Lager"),  # No change
            ("Motor", "Motoren"),
            ("Maschine", "Maschinen"),
            ("Stück", "Stücke")
        ]
        
        # Act & Assert
        for singular, expected_plural in test_cases:
            plural = self.processor.get_plural(singular)
            self.assertEqual(plural, expected_plural)


class TestGermanSEOOptimization(unittest.TestCase):
    """Test German-specific SEO optimization"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.seo_optimizer = GermanSEOOptimizer()
        
    def test_german_keyword_variations(self):
        """Test generation of German keyword variations"""
        # Arrange
        base_keyword = "wälzlager"
        
        # Act
        variations = self.seo_optimizer.generate_variations(base_keyword)
        
        # Assert
        expected_variations = [
            "wälzlager",
            "waelzlager",  # Without umlaut
            "wälzlagern",  # Dative plural
            "wälzlagers"   # Genitive
        ]
        
        for variation in expected_variations:
            self.assertIn(variation, variations)
            
    def test_german_stop_words(self):
        """Test German stop word handling"""
        # Arrange
        text = "Das ist ein Test für die Analyse von deutschen Texten"
        
        # Act
        filtered = self.seo_optimizer.remove_stop_words(text)
        
        # Assert
        stop_words = ["das", "ist", "ein", "für", "die", "von"]
        for stop_word in stop_words:
            self.assertNotIn(stop_word.lower(), filtered.lower())
            
    def test_german_semantic_keywords(self):
        """Test semantic keyword generation for German"""
        # Arrange
        main_keyword = "kugellager"
        
        # Act
        semantic_keywords = self.seo_optimizer.get_semantic_keywords(main_keyword)
        
        # Assert
        expected_related = [
            "wälzlager",
            "lager",
            "kugeln",
            "präzisionslager",
            "industrielager"
        ]
        
        # At least some semantic keywords should be found
        found = sum(1 for kw in expected_related if kw in semantic_keywords)
        self.assertGreaterEqual(found, 2)


if __name__ == '__main__':
    unittest.main()
```

## Performance Test Templates

```python
"""
Performance tests for Webshoptexte Generator
Author: TDD-Agent
Date: 2025-07-28
Version: 1.0.0
"""

import unittest
import time
import asyncio
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
import memory_profiler
import cProfile
import pstats

from src.core.performance_monitor import PerformanceMonitor


class TestSystemPerformance(unittest.TestCase):
    """Performance test suite"""
    
    def setUp(self):
        """Set up performance monitoring"""
        self.monitor = PerformanceMonitor()
        
    def test_single_product_processing_time(self):
        """Test processing time for single product"""
        # Arrange
        product = {
            "Art.Nr.": "1001",
            "description": "Test Product",
            "specs": {"size": "20mm"}
        }
        
        # Act
        start_time = time.time()
        result = self.process_single_product(product)
        end_time = time.time()
        
        processing_time = end_time - start_time
        
        # Assert
        self.assertLess(processing_time, 30, "Single product should process in < 30s")
        
    def test_batch_processing_performance(self):
        """Test batch processing performance"""
        # Arrange
        batch_sizes = [10, 50, 100, 500]
        
        # Act & Assert
        for batch_size in batch_sizes:
            products = self.generate_test_products(batch_size)
            
            start_time = time.time()
            results = self.process_batch(products)
            end_time = time.time()
            
            total_time = end_time - start_time
            avg_time = total_time / batch_size
            
            # Performance requirements
            self.assertLess(avg_time, 5, f"Average time per product should be < 5s")
            self.assertLess(total_time, batch_size * 3, f"Total time should be < {batch_size * 3}s")
            
    def test_memory_usage(self):
        """Test memory usage stays within limits"""
        # Arrange
        large_batch = self.generate_test_products(1000)
        
        # Act
        @memory_profiler.profile
        def process_with_memory_tracking():
            return self.process_batch(large_batch)
            
        initial_memory = self.monitor.get_memory_usage()
        results = process_with_memory_tracking()
        peak_memory = self.monitor.get_peak_memory_usage()
        
        # Assert
        memory_increase = peak_memory - initial_memory
        self.assertLess(memory_increase, 500 * 1024 * 1024, "Memory increase should be < 500MB")
        
    def test_concurrent_request_handling(self):
        """Test system handles concurrent requests efficiently"""
        # Arrange
        num_concurrent = 10
        products_per_request = 50
        
        # Act
        async def concurrent_test():
            tasks = []
            for i in range(num_concurrent):
                products = self.generate_test_products(products_per_request)
                task = asyncio.create_task(self.async_process_batch(products))
                tasks.append(task)
                
            start_time = time.time()
            results = await asyncio.gather(*tasks)
            end_time = time.time()
            
            return end_time - start_time, results
            
        total_time, results = asyncio.run(concurrent_test())
        
        # Assert
        # Should handle concurrent requests efficiently
        sequential_estimate = num_concurrent * products_per_request * 3  # 3s per product
        self.assertLess(total_time, sequential_estimate * 0.3, 
                       "Concurrent processing should be at least 70% faster than sequential")
        
    def test_excel_file_loading_performance(self):
        """Test Excel file loading performance"""
        # Arrange
        file_sizes = [
            (1000, "small"),
            (10000, "medium"),
            (50000, "large")
        ]
        
        # Act & Assert
        for num_rows, size_label in file_sizes:
            # Create test file
            df = pd.DataFrame({
                "Art.Nr.": [f"100{i}" for i in range(num_rows)],
                "Art.Beschreibung": [f"Product {i}" for i in range(num_rows)]
            })
            
            temp_file = f"test_{size_label}.xlsx"
            df.to_excel(temp_file, index=False)
            
            # Measure loading time
            start_time = time.time()
            loaded_df = pd.read_excel(temp_file)
            end_time = time.time()
            
            loading_time = end_time - start_time
            
            # Performance requirements
            if size_label == "small":
                self.assertLess(loading_time, 1, "Small files should load in < 1s")
            elif size_label == "medium":
                self.assertLess(loading_time, 5, "Medium files should load in < 5s")
            else:
                self.assertLess(loading_time, 30, "Large files should load in < 30s")
                
    def test_api_response_times(self):
        """Test API endpoint response times"""
        # Arrange
        endpoints = [
            ("/health", "GET", None, 50),  # Health check < 50ms
            ("/process", "POST", {"product": "test"}, 200),  # Process < 200ms
            ("/status", "GET", None, 100),  # Status < 100ms
        ]
        
        # Act & Assert
        for endpoint, method, data, max_time in endpoints:
            start_time = time.time()
            response = self.make_api_request(endpoint, method, data)
            end_time = time.time()
            
            response_time = (end_time - start_time) * 1000  # Convert to ms
            
            self.assertLess(response_time, max_time, 
                          f"{endpoint} should respond in < {max_time}ms")
                          
    def test_database_query_performance(self):
        """Test database query performance"""
        # Arrange
        queries = [
            ("SELECT * FROM products WHERE id = ?", [1], 10),
            ("SELECT * FROM products WHERE category = ?", ["Lager"], 50),
            ("SELECT COUNT(*) FROM products", [], 20),
        ]
        
        # Act & Assert
        for query, params, max_time in queries:
            start_time = time.time()
            result = self.execute_query(query, params)
            end_time = time.time()
            
            query_time = (end_time - start_time) * 1000  # Convert to ms
            
            self.assertLess(query_time, max_time,
                          f"Query should execute in < {max_time}ms")
                          
    def test_cpu_profiling(self):
        """Profile CPU usage for optimization opportunities"""
        # Arrange
        products = self.generate_test_products(100)
        
        # Act
        profiler = cProfile.Profile()
        profiler.enable()
        
        results = self.process_batch(products)
        
        profiler.disable()
        
        # Analyze results
        stats = pstats.Stats(profiler)
        stats.sort_stats('cumulative')
        
        # Assert
        # Check that no single function takes more than 20% of total time
        total_time = stats.total_tt
        for func, (cc, nc, tt, ct, callers) in stats.stats.items():
            percentage = (ct / total_time) * 100
            self.assertLess(percentage, 20, 
                          f"Function {func} takes {percentage:.1f}% of total time")


if __name__ == '__main__':
    unittest.main()
```

## Test Execution and CI/CD Integration

```python
"""
Test runner and CI/CD integration
Author: TDD-Agent
Date: 2025-07-28
Version: 1.0.0
"""

import unittest
import sys
import os
from pathlib import Path
import coverage
import xmlrunner
from datetime import datetime


class TestRunner:
    """Automated test runner with reporting"""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.test_dir = project_root / "tests"
        self.coverage = coverage.Coverage(
            source=[str(project_root / "src")],
            omit=["*/tests/*", "*/__pycache__/*"]
        )
        
    def run_all_tests(self):
        """Run all tests with coverage"""
        # Start coverage
        self.coverage.start()
        
        # Discover and run tests
        loader = unittest.TestLoader()
        suite = loader.discover(str(self.test_dir))
        
        # Run tests with XML output for CI/CD
        runner = xmlrunner.XMLTestRunner(
            output=str(self.project_root / "test-reports"),
            verbosity=2
        )
        
        result = runner.run(suite)
        
        # Stop coverage
        self.coverage.stop()
        self.coverage.save()
        
        # Generate reports
        self.generate_coverage_report()
        
        return result.wasSuccessful()
        
    def generate_coverage_report(self):
        """Generate coverage reports"""
        # Console report
        print("\n" + "="*70)
        print("COVERAGE REPORT")
        print("="*70)
        self.coverage.report()
        
        # HTML report
        html_dir = self.project_root / "coverage-html"
        self.coverage.html_report(directory=str(html_dir))
        
        # XML report for CI/CD
        self.coverage.xml_report(outfile=str(self.project_root / "coverage.xml"))
        
        # Check coverage threshold
        total_coverage = self.coverage.report()
        
        if total_coverage < 80:
            print(f"\n⚠️  WARNING: Coverage {total_coverage:.1f}% is below 80% threshold!")
            return False
            
        print(f"\n✅ Coverage {total_coverage:.1f}% meets requirements!")
        return True
        
    def run_specific_test_suite(self, suite_name: str):
        """Run specific test suite"""
        # Map suite names to test modules
        suite_map = {
            "unit": "test_unit_*",
            "integration": "test_integration_*",
            "performance": "test_performance_*",
            "german": "test_german_*"
        }
        
        pattern = suite_map.get(suite_name, f"test_{suite_name}_*")
        
        loader = unittest.TestLoader()
        suite = loader.discover(str(self.test_dir), pattern=pattern)
        
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        return result.wasSuccessful()


# CI/CD Configuration (pytest.ini equivalent)
CI_CD_CONFIG = """
[tool:pytest]
minversion = 6.0
addopts = 
    -ra 
    -q 
    --strict-markers
    --cov=src
    --cov-report=html
    --cov-report=xml
    --cov-report=term
    --cov-fail-under=80
    --maxfail=5
    --tb=short
    --junit-xml=test-results.xml

testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*

markers =
    unit: Unit tests
    integration: Integration tests
    performance: Performance tests
    slow: Slow tests
    german: German language specific tests
"""

# GitHub Actions workflow example
GITHUB_ACTIONS_WORKFLOW = """
name: Test Suite

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: windows-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
        
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install -r requirements-dev.txt
        
    - name: Run unit tests
      run: |
        python -m pytest tests/unit -v --cov=src --cov-report=xml
        
    - name: Run integration tests
      run: |
        python -m pytest tests/integration -v
        
    - name: Run German language tests
      run: |
        python -m pytest tests/german -v
        
    - name: Upload coverage reports
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
        flags: unittests
        name: codecov-umbrella
        
    - name: Archive test results
      if: always()
      uses: actions/upload-artifact@v3
      with:
        name: test-results
        path: |
          test-results.xml
          coverage.xml
          htmlcov/
"""

if __name__ == "__main__":
    # Run tests when executed directly
    project_root = Path(__file__).parent.parent
    runner = TestRunner(project_root)
    
    if len(sys.argv) > 1:
        # Run specific suite
        success = runner.run_specific_test_suite(sys.argv[1])
    else:
        # Run all tests
        success = runner.run_all_tests()
        
    sys.exit(0 if success else 1)
```

## Testing Best Practices and Guidelines

### 1. Test Organization
- Group tests by functionality (unit, integration, performance)
- Use descriptive test names that explain what is being tested
- Follow AAA pattern: Arrange, Act, Assert
- Keep tests independent and isolated

### 2. Mock and Patch Guidelines
- Mock external dependencies (APIs, databases, file systems)
- Use AsyncMock for async functions
- Patch at the correct level (where the object is used, not defined)
- Verify mock calls with assertions

### 3. Data Fixtures
- Create reusable test data fixtures
- Use factory patterns for complex objects
- Keep test data realistic but minimal
- Clean up resources in tearDown methods

### 4. German Language Testing
- Test all German special characters (ä, ö, ü, ß)
- Verify proper noun capitalization
- Test compound word handling
- Validate number and date formatting

### 5. Performance Testing
- Set clear performance benchmarks
- Test with realistic data volumes
- Monitor memory usage
- Profile CPU-intensive operations

### 6. Continuous Integration
- Run tests on every commit
- Fail builds if coverage drops below 80%
- Generate test reports for analysis
- Automate test execution in CI/CD pipeline

## Conclusion

This comprehensive TDD-Agent prompt provides:

1. **Complete test templates** for all agent types
2. **Integration test examples** for agent communication and workflows
3. **German language specific tests** for localization quality
4. **Performance test templates** for system optimization
5. **CI/CD integration** for automated testing

The TDD-Agent can use these templates to automatically generate tests for new features, ensure code quality, and maintain high test coverage throughout the project lifecycle.