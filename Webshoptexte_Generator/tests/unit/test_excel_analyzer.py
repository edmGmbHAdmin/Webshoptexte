"""
Unit tests for Excel Analyzer Agent
"""

import unittest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
import pandas as pd
import numpy as np
from pathlib import Path
import json
import tempfile
import os
from datetime import datetime
import asyncio

from src.agents.excel_analyzer import ExcelAnalyzerAgent


class TestExcelAnalyzerAgent(unittest.TestCase):
    """Test cases for Excel Analyzer Agent"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'agent_id': 'test_excel_analyzer',
            'name': 'Test Excel Analyzer',
            'input_dir': 'test_data/input',
            'output_dir': 'test_data/output',
            'log_dir': 'test_data/logs'
        }
        
        # Create agent instance with mocked message bus
        self.agent = ExcelAnalyzerAgent(
            self.config['agent_id'],
            self.config['name'],
            self.config
        )
        self.agent.message_bus = AsyncMock()
        
        # Create test data
        self.test_data = pd.DataFrame({
            'Art.Nr.': ['1065516', '1065618', '1191119', '1098361', '1097453'],
            'Art.Bez.1': ['6203-2RSH', '6206-2RS1', 'UCFL204-J7', '22314-E1-XL', 'NU314-E-XL-TVP2'],
            'Art.Bez.2': [
                'SKF Rillenkugellager, einreihig, abgedichtet',
                'SKF Rillenkugellager, einreihig, abgedichtet',
                None,
                'FAG Pendelrollenlager mit zylindrischer Bohrung',
                'FAG Zylinderrollenlager mit Käfig'
            ]
        })
    
    def tearDown(self):
        """Clean up after tests"""
        # Clean up any temporary files
        pass
    
    def test_validate_task_valid(self):
        """Test task validation with valid task"""
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp_path = tmp.name
            self.test_data.to_excel(tmp_path, index=False)
        
        try:
            task = {'file_path': tmp_path}
            self.assertTrue(self.agent.validate_task(task))
        finally:
            os.unlink(tmp_path)
    
    def test_validate_task_missing_field(self):
        """Test task validation with missing required field"""
        task = {}
        self.assertFalse(self.agent.validate_task(task))
    
    def test_validate_task_file_not_found(self):
        """Test task validation with non-existent file"""
        task = {'file_path': '/non/existent/file.xlsx'}
        self.assertFalse(self.agent.validate_task(task))
    
    def test_validate_task_unsupported_extension(self):
        """Test task validation with unsupported file extension"""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            tmp_path = tmp.name
        
        try:
            task = {'file_path': tmp_path}
            self.assertFalse(self.agent.validate_task(task))
        finally:
            os.unlink(tmp_path)
    
    def test_validate_columns_valid(self):
        """Test column validation with valid columns"""
        self.assertTrue(self.agent._validate_columns(self.test_data))
    
    def test_validate_columns_missing_column(self):
        """Test column validation with missing column"""
        df = self.test_data.drop(columns=['Art.Bez.2'])
        self.assertFalse(self.agent._validate_columns(df))
    
    def test_parse_manufacturer_and_group_skf(self):
        """Test parsing SKF manufacturer and article group"""
        text = 'SKF Rillenkugellager, einreihig, abgedichtet'
        manufacturer, group, confidence = self.agent._parse_manufacturer_and_group(text)
        
        self.assertEqual(manufacturer, 'SKF')
        self.assertEqual(group, 'Rillenkugellager')
        self.assertGreaterEqual(confidence, 0.8)
    
    def test_parse_manufacturer_and_group_fag(self):
        """Test parsing FAG manufacturer and article group"""
        text = 'FAG Pendelrollenlager mit zylindrischer Bohrung'
        manufacturer, group, confidence = self.agent._parse_manufacturer_and_group(text)
        
        self.assertEqual(manufacturer, 'FAG')
        self.assertEqual(group, 'Pendelrollenlager')
        self.assertGreaterEqual(confidence, 0.8)
    
    def test_parse_manufacturer_and_group_no_manufacturer(self):
        """Test parsing with no identifiable manufacturer"""
        text = 'Speziallager für Hochtemperaturanwendungen'
        manufacturer, group, confidence = self.agent._parse_manufacturer_and_group(text)
        
        self.assertEqual(manufacturer, '')
        self.assertEqual(group, 'Speziallager für Hochtemperaturanwendungen')
        self.assertLess(confidence, 0.8)
    
    def test_parse_manufacturer_and_group_empty(self):
        """Test parsing empty or NaN text"""
        manufacturer, group, confidence = self.agent._parse_manufacturer_and_group('')
        self.assertEqual(manufacturer, '')
        self.assertEqual(group, '')
        self.assertEqual(confidence, 0.0)
        
        manufacturer, group, confidence = self.agent._parse_manufacturer_and_group('nan')
        self.assertEqual(manufacturer, '')
        self.assertEqual(group, '')
        self.assertEqual(confidence, 0.0)
    
    async def test_process_row_valid(self):
        """Test processing a valid row"""
        row = pd.Series({
            'Art.Nr.': '1065516',
            'Art.Bez.1': '6203-2RSH',
            'Art.Bez.2': 'SKF Rillenkugellager, einreihig, abgedichtet'
        })
        
        record = await self.agent._process_row(row, 2)
        
        self.assertIsNotNone(record)
        self.assertEqual(record['article_designation'], '6203-2RSH')
        self.assertEqual(record['manufacturer'], 'SKF')
        self.assertEqual(record['article_group'], 'Rillenkugellager')
        self.assertGreaterEqual(record['parsing_confidence'], 0.8)
        self.assertEqual(record['parsing_notes'], '')
    
    async def test_process_row_empty_designation(self):
        """Test processing row with empty article designation"""
        row = pd.Series({
            'Art.Nr.': '1065516',
            'Art.Bez.1': np.nan,
            'Art.Bez.2': 'SKF Rillenkugellager'
        })
        
        record = await self.agent._process_row(row, 2)
        self.assertIsNone(record)
    
    async def test_process_row_no_manufacturer_info(self):
        """Test processing row with no manufacturer info"""
        row = pd.Series({
            'Art.Nr.': '1191119',
            'Art.Bez.1': 'UCFL204-J7',
            'Art.Bez.2': np.nan
        })
        
        record = await self.agent._process_row(row, 3)
        
        self.assertIsNotNone(record)
        self.assertEqual(record['article_designation'], 'UCFL204-J7')
        self.assertEqual(record['manufacturer'], '')
        self.assertEqual(record['article_group'], '')
        self.assertEqual(record['parsing_confidence'], 0.0)
        self.assertIn('Could not identify', record['parsing_notes'])
    
    @patch('pandas.read_excel')
    async def test_analyze_excel_file(self, mock_read_excel):
        """Test analyzing an Excel file"""
        mock_read_excel.return_value = self.test_data
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp_path = Path(tmp.name)
        
        try:
            result = await self.agent._analyze_excel_file(tmp_path)
            
            # Check metadata
            self.assertEqual(result['metadata']['source_file'], str(tmp_path))
            self.assertEqual(result['metadata']['agent_version'], '1.0.0')
            self.assertIn('processing_timestamp', result['metadata'])
            
            # Check records
            self.assertGreater(len(result['records']), 0)
            self.assertEqual(len(result['records']), 4)  # One row has NaN article designation
            
            # Check specific record
            first_record = result['records'][0]
            self.assertEqual(first_record['article_designation'], '6203-2RSH')
            self.assertEqual(first_record['manufacturer'], 'SKF')
            
        finally:
            os.unlink(tmp_path)
    
    async def test_save_result(self):
        """Test saving analysis result"""
        result = {
            'metadata': {
                'source_file': 'test.xlsx',
                'processing_timestamp': datetime.utcnow().isoformat(),
                'total_records': 2,
                'agent_version': '1.0.0'
            },
            'records': [
                {
                    'record_id': 'test-id-1',
                    'row_number': 2,
                    'article_designation': '6203-2RSH',
                    'manufacturer': 'SKF',
                    'article_group': 'Rillenkugellager',
                    'parsing_confidence': 0.9,
                    'parsing_notes': ''
                }
            ],
            'errors': []
        }
        
        with tempfile.TemporaryDirectory() as tmpdir:
            self.agent.output_dir = Path(tmpdir)
            
            output_path = await self.agent._save_result(result, 'test_file')
            
            self.assertTrue(output_path.exists())
            self.assertTrue(output_path.name.endswith('_test_file_analyzed.json'))
            
            # Verify saved content
            with open(output_path, 'r', encoding='utf-8') as f:
                saved_data = json.load(f)
            
            self.assertEqual(saved_data['metadata']['total_records'], 2)
            self.assertEqual(len(saved_data['records']), 1)
    
    async def test_process_task_success(self):
        """Test successful task processing"""
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp_path = tmp.name
            self.test_data.to_excel(tmp_path, index=False)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            self.agent.output_dir = Path(tmpdir)
            
            try:
                task = {'file_path': tmp_path}
                result = await self.agent.process_task(task)
                
                self.assertEqual(result['status'], 'success')
                self.assertIn('output_path', result)
                self.assertGreater(result['record_count'], 0)
                self.assertEqual(result['error_count'], 0)
                
                # Verify message was sent
                self.agent.send_message.assert_called()
                
            finally:
                os.unlink(tmp_path)
    
    async def test_process_batch(self):
        """Test batch processing"""
        # Create test files
        temp_files = []
        with tempfile.TemporaryDirectory() as tmpdir:
            self.agent.output_dir = Path(tmpdir)
            
            for i in range(3):
                with tempfile.NamedTemporaryFile(
                    suffix='.xlsx', 
                    delete=False,
                    dir=tmpdir
                ) as tmp:
                    self.test_data.to_excel(tmp.name, index=False)
                    temp_files.append(tmp.name)
            
            try:
                # Process batch
                batch_result = await self.agent.process_batch(temp_files)
                
                self.assertEqual(batch_result['total_files'], 3)
                self.assertEqual(batch_result['successful'], 3)
                self.assertEqual(batch_result['failed'], 0)
                self.assertEqual(len(batch_result['results']), 3)
                
                # Verify progress messages were sent
                calls = [call for call in self.agent.send_message.call_args_list
                        if call[0][1] == 'batch_progress']
                self.assertEqual(len(calls), 3)
                
            finally:
                for f in temp_files:
                    if os.path.exists(f):
                        os.unlink(f)


class TestExcelAnalyzerIntegration(unittest.TestCase):
    """Integration tests for Excel Analyzer Agent"""
    
    async def test_end_to_end_processing(self):
        """Test end-to-end processing with real Excel file"""
        # This test would use actual Excel files and verify the complete workflow
        # For now, we'll skip it as it requires actual test data
        pass


def run_async_test(coro):
    """Helper to run async tests"""
    loop = asyncio.get_event_loop()
    return loop.run_until_complete(coro)


# Modify test methods to work with async
for attr_name in dir(TestExcelAnalyzerAgent):
    attr = getattr(TestExcelAnalyzerAgent, attr_name)
    if callable(attr) and attr_name.startswith('test_') and asyncio.iscoroutinefunction(attr):
        setattr(TestExcelAnalyzerAgent, attr_name, 
                lambda self, coro=attr: run_async_test(coro(self)))


if __name__ == '__main__':
    unittest.main()