"""
REST API wrapper for Excel Analyzer Agent
Provides HTTP endpoints for Excel file processing
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from pathlib import Path
import uuid
import tempfile
import shutil
from typing import List, Dict, Any, Optional
from datetime import datetime
import asyncio
import json

from src.agents.excel_analyzer import ExcelAnalyzerAgent


class ExcelAnalyzerAPI:
    """API wrapper for Excel Analyzer Agent"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize API with agent configuration"""
        self.config = config
        self.agent = ExcelAnalyzerAgent(
            config.get('agent_id', 'excel_analyzer_api'),
            config.get('name', 'Excel Analyzer API'),
            config
        )
        
        # Mock message bus for API usage
        self.agent.send_message = asyncio.coroutine(lambda *args, **kwargs: None)
        
        # Job tracking
        self.jobs = {}
        
        # Initialize FastAPI app
        self.app = FastAPI(
            title="Excel Analyzer API",
            description="REST API for processing Excel files with product data",
            version="1.0.0"
        )
        
        self._setup_routes()
    
    def _setup_routes(self):
        """Set up API routes"""
        
        @self.app.get("/")
        async def root():
            """API root endpoint"""
            return {
                "service": "Excel Analyzer API",
                "version": "1.0.0",
                "endpoints": {
                    "POST /analyze": "Process a single Excel file",
                    "POST /analyze/batch": "Process multiple Excel files",
                    "GET /status/{job_id}": "Get job status",
                    "GET /result/{job_id}": "Get processing results",
                    "GET /health": "Health check"
                }
            }
        
        @self.app.post("/analyze")
        async def analyze_file(
            background_tasks: BackgroundTasks,
            file: UploadFile = File(...)
        ):
            """Process a single Excel file"""
            # Validate file extension
            if not file.filename.endswith(('.xlsx', '.xls')):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid file format. Only .xlsx and .xls files are supported."
                )
            
            # Generate job ID
            job_id = str(uuid.uuid4())
            
            # Save uploaded file
            temp_dir = Path(tempfile.mkdtemp())
            temp_file = temp_dir / file.filename
            
            try:
                with open(temp_file, 'wb') as f:
                    content = await file.read()
                    f.write(content)
                
                # Create job entry
                self.jobs[job_id] = {
                    'id': job_id,
                    'status': 'pending',
                    'filename': file.filename,
                    'created_at': datetime.utcnow().isoformat(),
                    'temp_file': str(temp_file),
                    'temp_dir': str(temp_dir)
                }
                
                # Process in background
                background_tasks.add_task(
                    self._process_file,
                    job_id,
                    temp_file
                )
                
                return JSONResponse(
                    status_code=202,
                    content={
                        'job_id': job_id,
                        'status': 'accepted',
                        'message': f'File {file.filename} accepted for processing'
                    }
                )
                
            except Exception as e:
                # Clean up on error
                shutil.rmtree(temp_dir, ignore_errors=True)
                raise HTTPException(
                    status_code=500,
                    detail=f"Error processing file: {str(e)}"
                )
        
        @self.app.post("/analyze/batch")
        async def analyze_batch(
            background_tasks: BackgroundTasks,
            files: List[UploadFile] = File(...)
        ):
            """Process multiple Excel files"""
            # Validate all files
            for file in files:
                if not file.filename.endswith(('.xlsx', '.xls')):
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid file format for {file.filename}"
                    )
            
            # Generate batch job ID
            job_id = str(uuid.uuid4())
            
            # Save uploaded files
            temp_dir = Path(tempfile.mkdtemp())
            file_paths = []
            
            try:
                for file in files:
                    temp_file = temp_dir / file.filename
                    with open(temp_file, 'wb') as f:
                        content = await file.read()
                        f.write(content)
                    file_paths.append(str(temp_file))
                
                # Create job entry
                self.jobs[job_id] = {
                    'id': job_id,
                    'status': 'pending',
                    'type': 'batch',
                    'files': [f.filename for f in files],
                    'file_count': len(files),
                    'created_at': datetime.utcnow().isoformat(),
                    'temp_dir': str(temp_dir)
                }
                
                # Process in background
                background_tasks.add_task(
                    self._process_batch,
                    job_id,
                    file_paths
                )
                
                return JSONResponse(
                    status_code=202,
                    content={
                        'job_id': job_id,
                        'status': 'accepted',
                        'message': f'Batch of {len(files)} files accepted for processing'
                    }
                )
                
            except Exception as e:
                # Clean up on error
                shutil.rmtree(temp_dir, ignore_errors=True)
                raise HTTPException(
                    status_code=500,
                    detail=f"Error processing batch: {str(e)}"
                )
        
        @self.app.get("/status/{job_id}")
        async def get_job_status(job_id: str):
            """Get job processing status"""
            if job_id not in self.jobs:
                raise HTTPException(
                    status_code=404,
                    detail="Job not found"
                )
            
            job = self.jobs[job_id]
            
            return {
                'job_id': job_id,
                'status': job['status'],
                'created_at': job['created_at'],
                'completed_at': job.get('completed_at'),
                'filename': job.get('filename'),
                'files': job.get('files'),
                'progress': job.get('progress')
            }
        
        @self.app.get("/result/{job_id}")
        async def get_job_result(job_id: str):
            """Get job processing results"""
            if job_id not in self.jobs:
                raise HTTPException(
                    status_code=404,
                    detail="Job not found"
                )
            
            job = self.jobs[job_id]
            
            if job['status'] != 'completed':
                raise HTTPException(
                    status_code=400,
                    detail=f"Job is not completed. Current status: {job['status']}"
                )
            
            # Return result file
            if 'output_path' in job:
                return FileResponse(
                    job['output_path'],
                    media_type='application/json',
                    filename=Path(job['output_path']).name
                )
            else:
                return JSONResponse(
                    content=job.get('result', {})
                )
        
        @self.app.get("/health")
        async def health_check():
            """Health check endpoint"""
            return {
                'status': 'healthy',
                'service': 'Excel Analyzer API',
                'timestamp': datetime.utcnow().isoformat()
            }
        
        @self.app.delete("/cleanup/{job_id}")
        async def cleanup_job(job_id: str):
            """Clean up job data and temporary files"""
            if job_id not in self.jobs:
                raise HTTPException(
                    status_code=404,
                    detail="Job not found"
                )
            
            job = self.jobs[job_id]
            
            # Clean up temporary files
            if 'temp_dir' in job:
                shutil.rmtree(job['temp_dir'], ignore_errors=True)
            
            # Remove job from tracking
            del self.jobs[job_id]
            
            return {
                'message': f'Job {job_id} cleaned up successfully'
            }
    
    async def _process_file(self, job_id: str, file_path: Path):
        """Process a single file in background"""
        job = self.jobs[job_id]
        
        try:
            job['status'] = 'processing'
            job['started_at'] = datetime.utcnow().isoformat()
            
            # Process the file
            task = {'file_path': str(file_path)}
            result = await self.agent.process_task(task)
            
            # Update job with results
            job['status'] = 'completed'
            job['completed_at'] = datetime.utcnow().isoformat()
            job['output_path'] = result['output_path']
            job['result'] = {
                'record_count': result['record_count'],
                'error_count': result['error_count'],
                'output_path': result['output_path']
            }
            
        except Exception as e:
            job['status'] = 'failed'
            job['completed_at'] = datetime.utcnow().isoformat()
            job['error'] = str(e)
        
        finally:
            # Clean up temp file after processing
            if file_path.exists():
                file_path.unlink()
    
    async def _process_batch(self, job_id: str, file_paths: List[str]):
        """Process multiple files in background"""
        job = self.jobs[job_id]
        
        try:
            job['status'] = 'processing'
            job['started_at'] = datetime.utcnow().isoformat()
            job['progress'] = {'current': 0, 'total': len(file_paths)}
            
            # Process the batch
            batch_result = await self.agent.process_batch(file_paths)
            
            # Update job with results
            job['status'] = 'completed'
            job['completed_at'] = datetime.utcnow().isoformat()
            job['result'] = batch_result
            
            # Create summary file
            summary_path = Path(job['temp_dir']) / 'batch_summary.json'
            with open(summary_path, 'w', encoding='utf-8') as f:
                json.dump(batch_result, f, indent=2)
            
            job['output_path'] = str(summary_path)
            
        except Exception as e:
            job['status'] = 'failed'
            job['completed_at'] = datetime.utcnow().isoformat()
            job['error'] = str(e)


# Factory function to create API instance
def create_api(config: Optional[Dict[str, Any]] = None) -> FastAPI:
    """Create and configure the Excel Analyzer API"""
    if config is None:
        config = {
            'agent_id': 'excel_analyzer_api',
            'name': 'Excel Analyzer API',
            'input_dir': 'data/input/excel',
            'output_dir': 'data/processed/excel_analyzer',
            'log_dir': 'data/logs/excel_analyzer'
        }
    
    api_wrapper = ExcelAnalyzerAPI(config)
    return api_wrapper.app


# For running with uvicorn
app = create_api()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)