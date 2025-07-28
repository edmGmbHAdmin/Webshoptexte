"""
Excel Analyzer Agent
Responsible for parsing Excel files and producing standardized JSON output.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
import re
import logging
import asyncio
from openpyxl import load_workbook

from src.core.agent_base import BaseAgent, AgentStatus


class ExcelAnalyzerAgent(BaseAgent):
    """
    Agent responsible for analyzing Excel files containing product data
    and converting them to standardized JSON format.
    """
    
    AGENT_VERSION = "1.0.0"
    
    # Known manufacturer patterns for parsing
    MANUFACTURER_PATTERNS = {
        'SKF': r'^SKF\s+',
        'FAG': r'^FAG\s+',
        'INA': r'^INA\s+',
        'NSK': r'^NSK\s+',
        'NTN': r'^NTN\s+',
        'TIMKEN': r'^TIMKEN\s+',
        'KOYO': r'^KOYO\s+',
        'NACHI': r'^NACHI\s+',
    }
    
    # Common article group patterns
    ARTICLE_GROUP_PATTERNS = [
        (r'Rillenkugellager', 'Rillenkugellager'),
        (r'Pendelrollenlager', 'Pendelrollenlager'),
        (r'Zylinderrollenlager', 'Zylinderrollenlager'),
        (r'Kegelrollenlager', 'Kegelrollenlager'),
        (r'Pendelkugellager', 'Pendelkugellager'),
        (r'Axial-?\s*lager', 'Axiallager'),
        (r'Nadellager', 'Nadellager'),
        (r'Gelenklager', 'Gelenklager'),
    ]
    
    def __init__(self, agent_id: str, name: str, config: Dict[str, Any]):
        """Initialize the Excel Analyzer Agent"""
        super().__init__(agent_id, name, config)
        
        self.input_dir = Path(config.get('input_dir', 'data/input/excel'))
        self.output_dir = Path(config.get('output_dir', 'data/processed/excel_analyzer'))
        self.log_dir = Path(config.get('log_dir', 'data/logs/excel_analyzer'))
        
        # Ensure directories exist
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Set up file handler for this agent
        self._setup_file_logging()
        
    def _setup_file_logging(self):
        """Set up file logging for the agent"""
        log_file = self.log_dir / f"{datetime.now().strftime('%Y-%m-%d')}_excel_analyzer.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
    
    def validate_task(self, task: Dict[str, Any]) -> bool:
        """Validate if the task is suitable for this agent"""
        required_fields = ['file_path']
        
        # Check if all required fields are present
        for field in required_fields:
            if field not in task:
                self.logger.error(f"Missing required field: {field}")
                return False
        
        # Check if file exists
        file_path = Path(task['file_path'])
        if not file_path.exists():
            self.logger.error(f"File not found: {file_path}")
            return False
        
        # Check if file has supported extension
        if file_path.suffix.lower() not in ['.xlsx', '.xls']:
            self.logger.error(f"Unsupported file extension: {file_path.suffix}")
            return False
        
        return True
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process the Excel file analysis task"""
        file_path = Path(task['file_path'])
        self.logger.info(f"Starting analysis of file: {file_path}")
        
        try:
            # Read and analyze the Excel file
            result = await self._analyze_excel_file(file_path)
            
            # Save the result
            output_path = await self._save_result(result, file_path.stem)
            
            # Publish to message bus
            await self._publish_completion(file_path, result, output_path)
            
            return {
                'status': 'success',
                'output_path': str(output_path),
                'record_count': len(result['records']),
                'error_count': len(result['errors'])
            }
            
        except Exception as e:
            self.logger.error(f"Error processing file {file_path}: {str(e)}")
            raise
    
    async def _analyze_excel_file(self, file_path: Path) -> Dict[str, Any]:
        """Analyze the Excel file and extract data"""
        self.logger.info(f"Reading Excel file: {file_path}")
        
        # Initialize result structure
        result = {
            'metadata': {
                'source_file': str(file_path),
                'processing_timestamp': datetime.utcnow().isoformat(),
                'total_records': 0,
                'agent_version': self.AGENT_VERSION
            },
            'records': [],
            'errors': []
        }
        
        try:
            # Read Excel file
            df = pd.read_excel(file_path, dtype=str)
            
            # Validate columns
            if not self._validate_columns(df):
                raise ValueError("Invalid column structure")
            
            # Process each row
            for idx, row in df.iterrows():
                try:
                    record = await self._process_row(row, idx + 2)  # +2 for Excel row number (1-indexed + header)
                    if record:
                        result['records'].append(record)
                except Exception as e:
                    error = {
                        'row_number': idx + 2,
                        'error_type': type(e).__name__,
                        'error_message': str(e),
                        'raw_data': row.to_dict()
                    }
                    result['errors'].append(error)
                    self.logger.warning(f"Error processing row {idx + 2}: {str(e)}")
            
            result['metadata']['total_records'] = len(result['records'])
            
        except Exception as e:
            self.logger.error(f"Error reading Excel file: {str(e)}")
            raise
        
        return result
    
    def _validate_columns(self, df: pd.DataFrame) -> bool:
        """Validate that the DataFrame has the expected columns"""
        expected_columns = ['Art.Nr.', 'Art.Bez.1', 'Art.Bez.2']
        
        # Check if all expected columns are present
        for col in expected_columns:
            if col not in df.columns:
                self.logger.error(f"Missing expected column: {col}")
                return False
        
        return True
    
    async def _process_row(self, row: pd.Series, row_number: int) -> Optional[Dict[str, Any]]:
        """Process a single row of data"""
        # Extract basic fields
        article_designation = str(row.get('Art.Bez.1', '')).strip()
        manufacturer_and_group = str(row.get('Art.Bez.2', '')).strip()
        
        # Skip if article designation is empty
        if not article_designation or article_designation.lower() == 'nan':
            self.logger.warning(f"Row {row_number}: Empty article designation, skipping")
            return None
        
        # Parse manufacturer and article group
        manufacturer, article_group, confidence = self._parse_manufacturer_and_group(
            manufacturer_and_group
        )
        
        # Create record
        record = {
            'record_id': str(uuid.uuid4()),
            'row_number': row_number,
            'article_designation': article_designation,
            'manufacturer': manufacturer,
            'article_group': article_group,
            'parsing_confidence': confidence,
            'parsing_notes': ''
        }
        
        # Add parsing notes if confidence is low
        if confidence < 0.8:
            if not manufacturer:
                record['parsing_notes'] = 'Could not identify manufacturer. '
            if not article_group:
                record['parsing_notes'] += 'Could not identify article group.'
            record['parsing_notes'] = record['parsing_notes'].strip()
        
        return record
    
    def _parse_manufacturer_and_group(self, text: str) -> Tuple[str, str, float]:
        """
        Parse manufacturer and article group from combined text
        
        Returns:
            Tuple of (manufacturer, article_group, confidence)
        """
        if not text or text.lower() == 'nan':
            return '', '', 0.0
        
        manufacturer = ''
        article_group = ''
        confidence = 0.0
        
        # Try to extract manufacturer
        for mfr, pattern in self.MANUFACTURER_PATTERNS.items():
            if re.search(pattern, text, re.IGNORECASE):
                manufacturer = mfr
                # Remove manufacturer from text to get article group
                remaining_text = re.sub(pattern, '', text, flags=re.IGNORECASE).strip()
                confidence += 0.5
                break
        else:
            # No known manufacturer found
            remaining_text = text
        
        # Try to extract article group
        for pattern, group_name in self.ARTICLE_GROUP_PATTERNS:
            if re.search(pattern, remaining_text, re.IGNORECASE):
                article_group = group_name
                confidence += 0.5
                break
        
        # If no specific group found, use the remaining text as article group
        if not article_group and remaining_text:
            article_group = remaining_text
            confidence += 0.3
        
        # Adjust confidence based on what we found
        if manufacturer and article_group:
            confidence = min(confidence, 1.0)
        elif manufacturer or article_group:
            confidence = min(confidence, 0.7)
        
        return manufacturer, article_group, confidence
    
    async def _save_result(self, result: Dict[str, Any], base_filename: str) -> Path:
        """Save the analysis result to a JSON file"""
        # Create date-based subdirectory
        date_dir = self.output_dir / datetime.now().strftime('%Y-%m-%d')
        date_dir.mkdir(exist_ok=True)
        
        # Generate output filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_filename = f"{timestamp}_{base_filename}_analyzed.json"
        output_path = date_dir / output_filename
        
        # Save JSON file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"Saved analysis result to: {output_path}")
        
        return output_path
    
    async def _publish_completion(self, input_file: Path, result: Dict[str, Any], 
                                  output_path: Path) -> None:
        """Publish completion message to message bus"""
        message_payload = {
            'file_path': str(input_file),
            'record_count': len(result['records']),
            'error_count': len(result['errors']),
            'status': 'success' if len(result['errors']) == 0 else 'partial',
            'output_location': str(output_path)
        }
        
        await self.send_message(
            'project_manager',
            'excel_processing_complete',
            message_payload
        )
        
        self.logger.info(f"Published completion message for {input_file}")
    
    async def process_batch(self, file_paths: List[str]) -> Dict[str, Any]:
        """Process multiple Excel files in a batch"""
        batch_results = {
            'total_files': len(file_paths),
            'successful': 0,
            'failed': 0,
            'partial': 0,
            'results': []
        }
        
        for i, file_path in enumerate(file_paths):
            # Send progress update
            await self.send_message(
                'project_manager',
                'batch_progress',
                {
                    'current_file': i + 1,
                    'total_files': len(file_paths),
                    'current_file_path': file_path
                }
            )
            
            try:
                task = {'file_path': file_path}
                result = await self.process_task(task)
                
                if result['error_count'] == 0:
                    batch_results['successful'] += 1
                else:
                    batch_results['partial'] += 1
                
                batch_results['results'].append({
                    'file': file_path,
                    'status': 'success' if result['error_count'] == 0 else 'partial',
                    'output': result['output_path']
                })
                
            except Exception as e:
                batch_results['failed'] += 1
                batch_results['results'].append({
                    'file': file_path,
                    'status': 'failed',
                    'error': str(e)
                })
                
        return batch_results