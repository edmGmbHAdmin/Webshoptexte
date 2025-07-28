"""
Integration tests for Excel Analyzer Agent
Tests with real Excel files and full workflow
"""

import unittest
import asyncio
from pathlib import Path
import tempfile
import pandas as pd
import json
import shutil
from datetime import datetime

from src.agents.excel_analyzer import ExcelAnalyzerAgent


class TestExcelAnalyzerIntegration(unittest.TestCase):
    """Integration tests for Excel Analyzer Agent"""
    
    @classmethod
    def setUpClass(cls):
        """Set up test environment"""
        cls.test_dir = Path(tempfile.mkdtemp())
        cls.input_dir = cls.test_dir / 'input'
        cls.output_dir = cls.test_dir / 'output'
        cls.log_dir = cls.test_dir / 'logs'
        
        # Create directories
        cls.input_dir.mkdir(parents=True)
        cls.output_dir.mkdir(parents=True)
        cls.log_dir.mkdir(parents=True)
        
        # Create test Excel files
        cls._create_test_files()
    
    @classmethod
    def tearDownClass(cls):
        """Clean up test environment"""
        shutil.rmtree(cls.test_dir)
    
    @classmethod
    def _create_test_files(cls):
        """Create test Excel files with various scenarios"""
        # Standard file with good data
        standard_data = pd.DataFrame({
            'Art.Nr.': ['1065516', '1065618', '1098361', '1097453', '1234567'],
            'Art.Bez.1': ['6203-2RSH', '6206-2RS1', '22314-E1-XL', 'NU314-E-XL-TVP2', '7208-B-XL'],
            'Art.Bez.2': [
                'SKF Rillenkugellager, einreihig, abgedichtet',
                'SKF Rillenkugellager, einreihig, abgedichtet',
                'FAG Pendelrollenlager mit zylindrischer Bohrung',
                'FAG Zylinderrollenlager mit Käfig',
                'INA Schrägkugellager'
            ]
        })
        standard_file = cls.input_dir / 'standard_bearings.xlsx'
        standard_data.to_excel(standard_file, index=False)
        
        # File with missing data
        missing_data = pd.DataFrame({
            'Art.Nr.': ['2001', '2002', '2003', '2004'],
            'Art.Bez.1': ['UCFL204-J7', None, '6305-2Z', 'NA4904'],
            'Art.Bez.2': [None, 'NSK Lager', 'Kugellager', None]
        })
        missing_file = cls.input_dir / 'missing_data.xlsx'
        missing_data.to_excel(missing_file, index=False)
        
        # File with non-standard manufacturers
        nonstandard_data = pd.DataFrame({
            'Art.Nr.': ['3001', '3002', '3003'],
            'Art.Bez.1': ['CUSTOM-001', 'SPECIAL-002', 'OEM-003'],
            'Art.Bez.2': [
                'NoName Speziallager für Sonderanwendungen',
                'Hersteller XYZ Hochtemperaturlager',
                'Linearlager mit Kugelumlauf'
            ]
        })
        nonstandard_file = cls.input_dir / 'nonstandard_manufacturers.xlsx'
        nonstandard_data.to_excel(nonstandard_file, index=False)
        
        # Large file for performance testing
        large_data = pd.DataFrame({
            'Art.Nr.': [f'L{i:06d}' for i in range(1000)],
            'Art.Bez.1': [f'BEARING-{i:04d}' for i in range(1000)],
            'Art.Bez.2': ['SKF Rillenkugellager' if i % 2 == 0 else 'FAG Zylinderrollenlager' 
                         for i in range(1000)]
        })
        large_file = cls.input_dir / 'large_dataset.xlsx'
        large_data.to_excel(large_file, index=False)
    
    def setUp(self):
        """Set up for each test"""
        self.config = {
            'agent_id': 'test_excel_analyzer',
            'name': 'Test Excel Analyzer',
            'input_dir': str(self.input_dir),
            'output_dir': str(self.output_dir),
            'log_dir': str(self.log_dir)
        }
        
        self.agent = ExcelAnalyzerAgent(
            self.config['agent_id'],
            self.config['name'],
            self.config
        )
        
        # Mock message bus
        self.agent.send_message = asyncio.coroutine(lambda *args, **kwargs: None)
    
    async def test_standard_file_processing(self):
        """Test processing a standard Excel file"""
        file_path = self.input_dir / 'standard_bearings.xlsx'
        task = {'file_path': str(file_path)}
        
        result = await self.agent.process_task(task)
        
        # Verify result
        self.assertEqual(result['status'], 'success')
        self.assertEqual(result['record_count'], 5)
        self.assertEqual(result['error_count'], 0)
        
        # Verify output file exists
        output_path = Path(result['output_path'])
        self.assertTrue(output_path.exists())
        
        # Verify output content
        with open(output_path, 'r', encoding='utf-8') as f:
            output_data = json.load(f)
        
        self.assertEqual(len(output_data['records']), 5)
        
        # Check first record
        first_record = output_data['records'][0]
        self.assertEqual(first_record['article_designation'], '6203-2RSH')
        self.assertEqual(first_record['manufacturer'], 'SKF')
        self.assertEqual(first_record['article_group'], 'Rillenkugellager')
        self.assertGreaterEqual(first_record['parsing_confidence'], 0.8)
    
    async def test_missing_data_handling(self):
        """Test handling of missing data"""
        file_path = self.input_dir / 'missing_data.xlsx'
        task = {'file_path': str(file_path)}
        
        result = await self.agent.process_task(task)
        
        # Should have some records and some errors
        self.assertEqual(result['status'], 'success')
        self.assertGreater(result['record_count'], 0)
        
        # Verify output
        output_path = Path(result['output_path'])
        with open(output_path, 'r', encoding='utf-8') as f:
            output_data = json.load(f)
        
        # Check that records with article designation were processed
        designations = [r['article_designation'] for r in output_data['records']]
        self.assertIn('UCFL204-J7', designations)
        self.assertIn('6305-2Z', designations)
        
        # Check parsing notes for records with missing manufacturer info
        for record in output_data['records']:
            if record['article_designation'] == 'UCFL204-J7':
                self.assertLess(record['parsing_confidence'], 0.8)
                self.assertIn('Could not identify', record['parsing_notes'])
    
    async def test_nonstandard_manufacturers(self):
        """Test handling of non-standard manufacturers"""
        file_path = self.input_dir / 'nonstandard_manufacturers.xlsx'
        task = {'file_path': str(file_path)}
        
        result = await self.agent.process_task(task)
        
        self.assertEqual(result['status'], 'success')
        self.assertEqual(result['record_count'], 3)
        
        # Verify output
        output_path = Path(result['output_path'])
        with open(output_path, 'r', encoding='utf-8') as f:
            output_data = json.load(f)
        
        # All records should have low confidence due to unknown manufacturers
        for record in output_data['records']:
            self.assertLess(record['parsing_confidence'], 0.8)
            self.assertEqual(record['manufacturer'], '')  # No known manufacturer
    
    async def test_large_file_performance(self):
        """Test performance with large file"""
        file_path = self.input_dir / 'large_dataset.xlsx'
        task = {'file_path': str(file_path)}
        
        start_time = datetime.now()
        result = await self.agent.process_task(task)
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Verify it processed correctly
        self.assertEqual(result['status'], 'success')
        self.assertEqual(result['record_count'], 1000)
        
        # Performance check - should process 1000 rows in less than 1 second
        self.assertLess(processing_time, 1.0)
    
    async def test_batch_processing(self):
        """Test batch processing of multiple files"""
        file_paths = [
            str(self.input_dir / 'standard_bearings.xlsx'),
            str(self.input_dir / 'missing_data.xlsx'),
            str(self.input_dir / 'nonstandard_manufacturers.xlsx')
        ]
        
        batch_result = await self.agent.process_batch(file_paths)
        
        # Verify batch results
        self.assertEqual(batch_result['total_files'], 3)
        self.assertGreaterEqual(batch_result['successful'], 3)
        self.assertEqual(batch_result['failed'], 0)
        
        # Verify all files were processed
        for result in batch_result['results']:
            self.assertIn(result['status'], ['success', 'partial'])
            if result['status'] in ['success', 'partial']:
                output_path = Path(result['output'])
                self.assertTrue(output_path.exists())
    
    async def test_error_recovery(self):
        """Test error recovery with corrupted file"""
        # Create a corrupted Excel file
        corrupted_file = self.input_dir / 'corrupted.xlsx'
        with open(corrupted_file, 'wb') as f:
            f.write(b'This is not a valid Excel file')
        
        task = {'file_path': str(corrupted_file)}
        
        # Should raise an exception
        with self.assertRaises(Exception):
            await self.agent.process_task(task)
    
    async def test_output_format_compliance(self):
        """Test that output complies with specified JSON schema"""
        file_path = self.input_dir / 'standard_bearings.xlsx'
        task = {'file_path': str(file_path)}
        
        result = await self.agent.process_task(task)
        output_path = Path(result['output_path'])
        
        with open(output_path, 'r', encoding='utf-8') as f:
            output_data = json.load(f)
        
        # Verify metadata structure
        metadata = output_data['metadata']
        self.assertIn('source_file', metadata)
        self.assertIn('processing_timestamp', metadata)
        self.assertIn('total_records', metadata)
        self.assertIn('agent_version', metadata)
        
        # Verify records structure
        for record in output_data['records']:
            self.assertIn('record_id', record)
            self.assertIn('row_number', record)
            self.assertIn('article_designation', record)
            self.assertIn('manufacturer', record)
            self.assertIn('article_group', record)
            self.assertIn('parsing_confidence', record)
            self.assertIn('parsing_notes', record)
            
            # Verify data types
            self.assertIsInstance(record['row_number'], int)
            self.assertIsInstance(record['parsing_confidence'], float)
            self.assertGreaterEqual(record['parsing_confidence'], 0.0)
            self.assertLessEqual(record['parsing_confidence'], 1.0)
        
        # Verify errors structure (if any)
        if 'errors' in output_data:
            for error in output_data['errors']:
                self.assertIn('row_number', error)
                self.assertIn('error_type', error)
                self.assertIn('error_message', error)
                self.assertIn('raw_data', error)


def run_async_test(coro):
    """Helper to run async tests"""
    loop = asyncio.get_event_loop()
    return loop.run_until_complete(coro)


# Convert async test methods for unittest
for attr_name in dir(TestExcelAnalyzerIntegration):
    attr = getattr(TestExcelAnalyzerIntegration, attr_name)
    if callable(attr) and attr_name.startswith('test_') and asyncio.iscoroutinefunction(attr):
        setattr(TestExcelAnalyzerIntegration, attr_name, 
                lambda self, coro=attr: run_async_test(coro(self)))


if __name__ == '__main__':
    unittest.main()