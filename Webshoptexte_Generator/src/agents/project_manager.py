"""
Modul: Project Manager Agent
Beschreibung: Orchestrierung und Koordination des gesamten Workflows
Autor: Project Manager Coordinator
Datum: 2025-01-28
Version: 1.0.0
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import json
import uuid
from pathlib import Path
from collections import defaultdict

from src.core.agent_base import BaseAgent, AgentStatus
from src.core.message_bus import MessageBus, Message, MessageType, MessagePriority

logger = logging.getLogger(__name__)


class WorkflowStage(Enum):
    """Workflow stages for processing"""
    INITIALIZATION = "INITIALIZATION"
    EXCEL_ANALYSIS = "EXCEL_ANALYSIS"
    WEB_SCRAPING = "WEB_SCRAPING"
    DATA_ANALYSIS = "DATA_ANALYSIS"
    KEYWORD_RESEARCH = "KEYWORD_RESEARCH"
    TEXT_GENERATION = "TEXT_GENERATION"
    TEXT_REVIEW = "TEXT_REVIEW"
    EXCEL_UPDATE = "EXCEL_UPDATE"
    COMPLETION = "COMPLETION"


class TaskStatus(Enum):
    """Task execution status"""
    PENDING = "PENDING"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    RETRY = "RETRY"
    CANCELLED = "CANCELLED"


class ProjectManagerAgent(BaseAgent):
    """
    Central orchestrator for the entire workflow.
    
    Responsibilities:
    - Workflow orchestration and task distribution
    - Agent coordination and monitoring
    - Progress tracking and reporting
    - Error handling and recovery
    - Resource management
    - Performance monitoring
    """
    
    def __init__(self, agent_id: str, name: str, config: Dict[str, Any]):
        """
        Initialize Project Manager Agent.
        
        Args:
            agent_id: Unique agent identifier
            name: Human-readable agent name
            config: Agent configuration
        """
        super().__init__(agent_id, name, config)
        
        # Workflow configuration
        self.workflow_pipeline = config.get('workflow_pipeline', [
            'excel_analyzer',
            'web_scraper',
            'data_analyzer',
            'keyword_researcher',
            'text_writer',
            'text_reviewer',
            'excel_writer'
        ])
        
        # Agent registry
        self.registered_agents: Dict[str, Dict[str, Any]] = {}
        self.agent_capabilities: Dict[str, List[str]] = {}
        self.agent_status: Dict[str, AgentStatus] = {}
        
        # Task management
        self.active_tasks: Dict[str, Dict[str, Any]] = {}
        self.task_queue: List[Dict[str, Any]] = []
        self.completed_tasks: List[str] = []
        self.failed_tasks: List[Dict[str, Any]] = []
        
        # Batch processing
        self.current_batch: Optional[Dict[str, Any]] = None
        self.batch_progress: Dict[str, Any] = defaultdict(dict)
        
        # Performance monitoring
        self.performance_metrics: Dict[str, Any] = {
            'total_tasks': 0,
            'completed_tasks': 0,
            'failed_tasks': 0,
            'average_processing_time': 0,
            'agent_performance': defaultdict(dict)
        }
        
        # Configuration
        self.max_concurrent_tasks = config.get('max_concurrent_tasks', 5)
        self.task_timeout = config.get('task_timeout_seconds', 300)
        self.retry_attempts = config.get('retry_attempts', 3)
        self.batch_size = config.get('batch_size', 10)
        
        # Message bus
        self.message_bus: Optional[MessageBus] = None
        
    async def initialize(self, message_bus: MessageBus) -> None:
        """
        Initialize Project Manager with message bus.
        
        Args:
            message_bus: Message bus instance for communication
        """
        self.message_bus = message_bus
        
        # Subscribe to relevant message types
        await self.message_bus.subscribe(
            self.agent_id,
            self.handle_message,
            [
                MessageType.STATUS_UPDATE.value,
                MessageType.TASK_COMPLETED.value,
                MessageType.TASK_FAILED.value,
                MessageType.ERROR_REPORT.value,
                MessageType.HEARTBEAT.value
            ]
        )
        
        # Register agents
        await self._discover_agents()
        
        logger.info(f"Project Manager {self.agent_id} initialized successfully")
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a main project task.
        
        Args:
            task: Task dictionary containing project details
            
        Returns:
            Processing results
        """
        try:
            self.status = AgentStatus.PROCESSING
            task_id = task.get('task_id', str(uuid.uuid4()))
            
            logger.info(f"Starting project task {task_id}")
            
            # Validate task
            if not self.validate_task(task):
                raise ValueError("Invalid task configuration")
            
            # Initialize workflow
            workflow_id = await self._initialize_workflow(task)
            
            # Process based on task type
            if task.get('type') == 'batch_processing':
                result = await self._process_batch(task, workflow_id)
            elif task.get('type') == 'single_product':
                result = await self._process_single_product(task, workflow_id)
            else:
                result = await self._process_standard_workflow(task, workflow_id)
            
            # Generate report
            report = await self._generate_completion_report(workflow_id)
            
            self.status = AgentStatus.COMPLETED
            self.tasks_completed += 1
            
            return {
                'status': 'success',
                'workflow_id': workflow_id,
                'task_id': task_id,
                'results': result,
                'report': report,
                'metrics': await self.get_performance_metrics()
            }
            
        except Exception as e:
            logger.error(f"Project task failed: {e}")
            self.status = AgentStatus.ERROR
            self.tasks_failed += 1
            
            return {
                'status': 'error',
                'error': str(e),
                'task_id': task.get('task_id'),
                'metrics': await self.get_performance_metrics()
            }
    
    def validate_task(self, task: Dict[str, Any]) -> bool:
        """
        Validate project task.
        
        Args:
            task: Task to validate
            
        Returns:
            True if valid, False otherwise
        """
        required_fields = ['type']
        
        # Check required fields
        for field in required_fields:
            if field not in task:
                logger.error(f"Missing required field: {field}")
                return False
        
        # Validate based on task type
        task_type = task.get('type')
        
        if task_type == 'batch_processing':
            if 'input_file' not in task:
                logger.error("Batch processing requires input_file")
                return False
                
        elif task_type == 'single_product':
            if 'product_data' not in task:
                logger.error("Single product processing requires product_data")
                return False
        
        return True
    
    async def handle_message(self, message: Message) -> None:
        """
        Handle incoming messages.
        
        Args:
            message: Received message
        """
        try:
            logger.debug(f"Received message: {message.message_type} from {message.sender}")
            
            if message.message_type == MessageType.STATUS_UPDATE.value:
                await self._handle_status_update(message)
                
            elif message.message_type == MessageType.TASK_COMPLETED.value:
                await self._handle_task_completion(message)
                
            elif message.message_type == MessageType.TASK_FAILED.value:
                await self._handle_task_failure(message)
                
            elif message.message_type == MessageType.ERROR_REPORT.value:
                await self._handle_error_report(message)
                
            elif message.message_type == MessageType.HEARTBEAT.value:
                await self._handle_heartbeat(message)
                
        except Exception as e:
            logger.error(f"Error handling message: {e}")
    
    # Workflow Management Methods
    
    async def _initialize_workflow(self, task: Dict[str, Any]) -> str:
        """
        Initialize a new workflow.
        
        Args:
            task: Initial task configuration
            
        Returns:
            Workflow ID
        """
        workflow_id = str(uuid.uuid4())
        
        self.batch_progress[workflow_id] = {
            'task': task,
            'stages': {stage.value: TaskStatus.PENDING for stage in WorkflowStage},
            'current_stage': WorkflowStage.INITIALIZATION,
            'started_at': datetime.utcnow().isoformat(),
            'products_processed': 0,
            'total_products': task.get('total_products', 0),
            'errors': []
        }
        
        logger.info(f"Initialized workflow {workflow_id}")
        
        # Notify all agents about new workflow
        await self.message_bus.broadcast(
            self.agent_id,
            MessageType.SYNC_REQUEST.value,
            {
                'workflow_id': workflow_id,
                'task_type': task.get('type'),
                'priority': task.get('priority', 'normal')
            }
        )
        
        return workflow_id
    
    async def _process_standard_workflow(
        self,
        task: Dict[str, Any],
        workflow_id: str
    ) -> Dict[str, Any]:
        """
        Process standard workflow pipeline.
        
        Args:
            task: Task configuration
            workflow_id: Workflow identifier
            
        Returns:
            Processing results
        """
        results = {}
        
        for stage_name in self.workflow_pipeline:
            stage = WorkflowStage[stage_name.upper()]
            
            # Update current stage
            self.batch_progress[workflow_id]['current_stage'] = stage
            self.batch_progress[workflow_id]['stages'][stage.value] = TaskStatus.IN_PROGRESS
            
            # Execute stage
            stage_result = await self._execute_stage(
                stage,
                task,
                workflow_id,
                previous_results=results
            )
            
            if stage_result['status'] == 'success':
                results[stage.value] = stage_result['data']
                self.batch_progress[workflow_id]['stages'][stage.value] = TaskStatus.COMPLETED
            else:
                self.batch_progress[workflow_id]['stages'][stage.value] = TaskStatus.FAILED
                self.batch_progress[workflow_id]['errors'].append({
                    'stage': stage.value,
                    'error': stage_result.get('error')
                })
                
                # Decide whether to continue or abort
                if not task.get('continue_on_error', True):
                    break
        
        return results
    
    async def _process_batch(
        self,
        task: Dict[str, Any],
        workflow_id: str
    ) -> Dict[str, Any]:
        """
        Process batch of products.
        
        Args:
            task: Task configuration with batch details
            workflow_id: Workflow identifier
            
        Returns:
            Batch processing results
        """
        input_file = task.get('input_file')
        batch_results = []
        
        # First, analyze the Excel file
        excel_analysis = await self._execute_stage(
            WorkflowStage.EXCEL_ANALYSIS,
            {'file_path': input_file},
            workflow_id
        )
        
        if excel_analysis['status'] != 'success':
            return {'status': 'error', 'error': 'Excel analysis failed'}
        
        products = excel_analysis['data'].get('products', [])
        total_products = len(products)
        
        self.batch_progress[workflow_id]['total_products'] = total_products
        
        # Process products in batches
        for i in range(0, total_products, self.batch_size):
            batch = products[i:i + self.batch_size]
            batch_id = f"{workflow_id}_batch_{i // self.batch_size}"
            
            logger.info(f"Processing batch {batch_id} ({len(batch)} products)")
            
            # Process each product in the batch
            batch_tasks = []
            for product in batch:
                product_task = self._create_product_task(product, workflow_id)
                batch_tasks.append(product_task)
            
            # Execute batch concurrently
            batch_results_chunk = await asyncio.gather(
                *[self._process_single_product(pt, workflow_id) for pt in batch_tasks],
                return_exceptions=True
            )
            
            batch_results.extend(batch_results_chunk)
            
            self.batch_progress[workflow_id]['products_processed'] += len(batch)
            
            # Send progress update
            await self._send_progress_update(workflow_id)
        
        return {
            'status': 'success',
            'total_processed': total_products,
            'results': batch_results,
            'failed_products': [r for r in batch_results if isinstance(r, Exception) or r.get('status') == 'error']
        }
    
    async def _process_single_product(
        self,
        task: Dict[str, Any],
        workflow_id: str
    ) -> Dict[str, Any]:
        """
        Process a single product through the pipeline.
        
        Args:
            task: Product task details
            workflow_id: Workflow identifier
            
        Returns:
            Product processing results
        """
        product_id = task.get('product_id', str(uuid.uuid4()))
        results = {'product_id': product_id}
        
        try:
            # Execute each stage for the product
            for stage_name in self.workflow_pipeline:
                if stage_name == 'excel_analyzer':
                    continue  # Skip for single product
                    
                stage_task = self._prepare_stage_task(
                    stage_name,
                    task.get('product_data', {}),
                    results
                )
                
                stage_result = await self._assign_task_to_agent(
                    stage_name,
                    stage_task,
                    workflow_id
                )
                
                if stage_result['status'] == 'success':
                    results[stage_name] = stage_result['data']
                else:
                    logger.error(f"Stage {stage_name} failed for product {product_id}")
                    if not task.get('continue_on_error', True):
                        break
            
            return {
                'status': 'success',
                'product_id': product_id,
                'results': results
            }
            
        except Exception as e:
            logger.error(f"Failed to process product {product_id}: {e}")
            return {
                'status': 'error',
                'product_id': product_id,
                'error': str(e)
            }
    
    async def _execute_stage(
        self,
        stage: WorkflowStage,
        task: Dict[str, Any],
        workflow_id: str,
        previous_results: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute a workflow stage.
        
        Args:
            stage: Workflow stage to execute
            task: Task configuration
            workflow_id: Workflow identifier
            previous_results: Results from previous stages
            
        Returns:
            Stage execution results
        """
        logger.info(f"Executing stage: {stage.value}")
        
        # Map stage to agent
        agent_mapping = {
            WorkflowStage.EXCEL_ANALYSIS: 'excel_analyzer',
            WorkflowStage.WEB_SCRAPING: 'web_scraper',
            WorkflowStage.DATA_ANALYSIS: 'data_analyzer',
            WorkflowStage.KEYWORD_RESEARCH: 'keyword_researcher',
            WorkflowStage.TEXT_GENERATION: 'text_writer',
            WorkflowStage.TEXT_REVIEW: 'text_reviewer',
            WorkflowStage.EXCEL_UPDATE: 'excel_writer'
        }
        
        agent_id = agent_mapping.get(stage)
        
        if not agent_id:
            return {'status': 'error', 'error': f'No agent mapped for stage {stage.value}'}
        
        # Prepare stage task
        stage_task = self._prepare_stage_task(agent_id, task, previous_results)
        
        # Assign task to agent
        result = await self._assign_task_to_agent(agent_id, stage_task, workflow_id)
        
        return result
    
    async def _assign_task_to_agent(
        self,
        agent_id: str,
        task: Dict[str, Any],
        workflow_id: str
    ) -> Dict[str, Any]:
        """
        Assign task to specific agent.
        
        Args:
            agent_id: Target agent ID
            task: Task to assign
            workflow_id: Workflow identifier
            
        Returns:
            Task execution results
        """
        task_id = str(uuid.uuid4())
        
        # Create task record
        self.active_tasks[task_id] = {
            'agent_id': agent_id,
            'task': task,
            'workflow_id': workflow_id,
            'status': TaskStatus.ASSIGNED,
            'assigned_at': datetime.utcnow().isoformat(),
            'attempts': 0
        }
        
        # Send task assignment message
        message = Message(
            message_id=task_id,
            sender=self.agent_id,
            receiver=agent_id,
            message_type=MessageType.TASK_ASSIGNED.value,
            payload={
                'task_id': task_id,
                'workflow_id': workflow_id,
                'task': task
            },
            priority=MessagePriority.HIGH
        )
        
        # Wait for task completion
        try:
            response = await self.message_bus.send_message(
                message,
                wait_for_ack=True,
                timeout=self.task_timeout
            )
            
            if response and response.message_type == MessageType.TASK_COMPLETED.value:
                self.active_tasks[task_id]['status'] = TaskStatus.COMPLETED
                return {
                    'status': 'success',
                    'data': response.payload.get('result')
                }
            else:
                raise TimeoutError(f"Task {task_id} timed out")
                
        except Exception as e:
            logger.error(f"Task assignment failed: {e}")
            
            # Retry logic
            if self.active_tasks[task_id]['attempts'] < self.retry_attempts:
                self.active_tasks[task_id]['attempts'] += 1
                self.active_tasks[task_id]['status'] = TaskStatus.RETRY
                
                await asyncio.sleep(5)  # Wait before retry
                return await self._assign_task_to_agent(agent_id, task, workflow_id)
            else:
                self.active_tasks[task_id]['status'] = TaskStatus.FAILED
                return {
                    'status': 'error',
                    'error': str(e)
                }
    
    def _prepare_stage_task(
        self,
        stage: str,
        task_data: Dict[str, Any],
        previous_results: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Prepare task data for specific stage.
        
        Args:
            stage: Stage name
            task_data: Original task data
            previous_results: Results from previous stages
            
        Returns:
            Prepared task for the stage
        """
        stage_task = {
            'stage': stage,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Customize task based on stage
        if stage == 'excel_analyzer':
            stage_task.update({
                'file_path': task_data.get('file_path'),
                'column_mapping': task_data.get('column_mapping')
            })
            
        elif stage == 'web_scraper':
            stage_task.update({
                'product_info': previous_results.get('excel_analyzer', {}),
                'manufacturer_urls': task_data.get('manufacturer_urls', [])
            })
            
        elif stage == 'keyword_researcher':
            stage_task.update({
                'product_data': previous_results.get('data_analyzer', {}),
                'target_keywords': task_data.get('target_keywords', [])
            })
            
        elif stage == 'text_writer':
            stage_task.update({
                'product_data': previous_results.get('data_analyzer', {}),
                'keywords': previous_results.get('keyword_researcher', {}),
                'template': task_data.get('text_template')
            })
            
        elif stage == 'text_reviewer':
            stage_task.update({
                'generated_text': previous_results.get('text_writer', {}),
                'original_data': previous_results.get('data_analyzer', {}),
                'review_criteria': task_data.get('review_criteria')
            })
            
        elif stage == 'excel_writer':
            stage_task.update({
                'original_file': task_data.get('file_path'),
                'updated_data': previous_results,
                'output_file': task_data.get('output_file')
            })
        
        return stage_task
    
    def _create_product_task(
        self,
        product: Dict[str, Any],
        workflow_id: str
    ) -> Dict[str, Any]:
        """
        Create task for single product processing.
        
        Args:
            product: Product data
            workflow_id: Workflow identifier
            
        Returns:
            Product task configuration
        """
        return {
            'type': 'single_product',
            'product_id': product.get('article_number', str(uuid.uuid4())),
            'product_data': product,
            'workflow_id': workflow_id,
            'priority': 'normal'
        }
    
    # Message Handlers
    
    async def _handle_status_update(self, message: Message) -> None:
        """Handle agent status update"""
        agent_id = message.sender
        status = message.payload.get('status')
        
        self.agent_status[agent_id] = AgentStatus[status]
        
        logger.debug(f"Agent {agent_id} status updated to {status}")
    
    async def _handle_task_completion(self, message: Message) -> None:
        """Handle task completion notification"""
        task_id = message.payload.get('task_id')
        
        if task_id in self.active_tasks:
            self.active_tasks[task_id]['status'] = TaskStatus.COMPLETED
            self.active_tasks[task_id]['completed_at'] = datetime.utcnow().isoformat()
            
            # Update metrics
            self.performance_metrics['completed_tasks'] += 1
            
            # Move to completed list
            self.completed_tasks.append(task_id)
            
            logger.info(f"Task {task_id} completed by {message.sender}")
    
    async def _handle_task_failure(self, message: Message) -> None:
        """Handle task failure notification"""
        task_id = message.payload.get('task_id')
        error = message.payload.get('error')
        
        if task_id in self.active_tasks:
            self.active_tasks[task_id]['status'] = TaskStatus.FAILED
            self.active_tasks[task_id]['error'] = error
            self.active_tasks[task_id]['failed_at'] = datetime.utcnow().isoformat()
            
            # Update metrics
            self.performance_metrics['failed_tasks'] += 1
            
            # Add to failed list
            self.failed_tasks.append({
                'task_id': task_id,
                'error': error,
                'agent': message.sender
            })
            
            logger.error(f"Task {task_id} failed: {error}")
    
    async def _handle_error_report(self, message: Message) -> None:
        """Handle error report from agent"""
        error_info = message.payload
        
        logger.error(f"Error report from {message.sender}: {error_info}")
        
        # Store error for reporting
        workflow_id = error_info.get('workflow_id')
        if workflow_id and workflow_id in self.batch_progress:
            self.batch_progress[workflow_id]['errors'].append({
                'agent': message.sender,
                'error': error_info,
                'timestamp': datetime.utcnow().isoformat()
            })
    
    async def _handle_heartbeat(self, message: Message) -> None:
        """Handle agent heartbeat"""
        agent_id = message.sender
        
        if agent_id not in self.registered_agents:
            await self._register_agent(agent_id, message.payload)
        
        # Update last seen timestamp
        self.registered_agents[agent_id]['last_heartbeat'] = datetime.utcnow().isoformat()
    
    # Agent Management
    
    async def _discover_agents(self) -> None:
        """Discover and register available agents"""
        # Get list of registered agents from message bus
        registered = await self.message_bus.get_registered_agents()
        
        for agent_id in registered:
            if agent_id != self.agent_id:
                await self._register_agent(agent_id, {})
        
        logger.info(f"Discovered {len(self.registered_agents)} agents")
    
    async def _register_agent(
        self,
        agent_id: str,
        agent_info: Dict[str, Any]
    ) -> None:
        """
        Register an agent.
        
        Args:
            agent_id: Agent identifier
            agent_info: Agent information
        """
        self.registered_agents[agent_id] = {
            'id': agent_id,
            'info': agent_info,
            'registered_at': datetime.utcnow().isoformat(),
            'capabilities': agent_info.get('capabilities', [])
        }
        
        self.agent_capabilities[agent_id] = agent_info.get('capabilities', [])
        self.agent_status[agent_id] = AgentStatus.IDLE
        
        logger.info(f"Registered agent: {agent_id}")
    
    # Reporting and Monitoring
    
    async def _send_progress_update(self, workflow_id: str) -> None:
        """Send workflow progress update"""
        progress = self.batch_progress.get(workflow_id, {})
        
        await self.message_bus.broadcast(
            self.agent_id,
            MessageType.PROGRESS_UPDATE.value,
            {
                'workflow_id': workflow_id,
                'current_stage': progress.get('current_stage', '').value if hasattr(progress.get('current_stage'), 'value') else '',
                'products_processed': progress.get('products_processed', 0),
                'total_products': progress.get('total_products', 0),
                'percentage': (progress.get('products_processed', 0) / max(progress.get('total_products', 1), 1)) * 100
            }
        )
    
    async def _generate_completion_report(self, workflow_id: str) -> Dict[str, Any]:
        """
        Generate workflow completion report.
        
        Args:
            workflow_id: Workflow identifier
            
        Returns:
            Completion report
        """
        progress = self.batch_progress.get(workflow_id, {})
        
        report = {
            'workflow_id': workflow_id,
            'status': 'completed',
            'started_at': progress.get('started_at'),
            'completed_at': datetime.utcnow().isoformat(),
            'duration': str(
                datetime.utcnow() - datetime.fromisoformat(progress.get('started_at', datetime.utcnow().isoformat()))
            ),
            'products_processed': progress.get('products_processed', 0),
            'total_products': progress.get('total_products', 0),
            'stages': progress.get('stages', {}),
            'errors': progress.get('errors', []),
            'success_rate': (
                (progress.get('products_processed', 0) - len(progress.get('errors', []))) /
                max(progress.get('products_processed', 1), 1) * 100
            )
        }
        
        return report
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """
        Get current performance metrics.
        
        Returns:
            Performance metrics dictionary
        """
        metrics = self.performance_metrics.copy()
        
        # Add current status
        metrics['active_tasks'] = len(self.active_tasks)
        metrics['registered_agents'] = len(self.registered_agents)
        metrics['agent_status'] = {
            agent_id: status.value
            for agent_id, status in self.agent_status.items()
        }
        
        # Calculate success rate
        total = metrics['completed_tasks'] + metrics['failed_tasks']
        if total > 0:
            metrics['success_rate'] = (metrics['completed_tasks'] / total) * 100
        else:
            metrics['success_rate'] = 0
        
        return metrics
    
    async def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """
        Get status of specific workflow.
        
        Args:
            workflow_id: Workflow identifier
            
        Returns:
            Workflow status information
        """
        if workflow_id not in self.batch_progress:
            return {'status': 'not_found'}
        
        progress = self.batch_progress[workflow_id]
        
        return {
            'workflow_id': workflow_id,
            'current_stage': progress.get('current_stage', '').value if hasattr(progress.get('current_stage'), 'value') else '',
            'stages': progress.get('stages', {}),
            'products_processed': progress.get('products_processed', 0),
            'total_products': progress.get('total_products', 0),
            'errors': len(progress.get('errors', [])),
            'started_at': progress.get('started_at')
        }
    
    def get_settings(self) -> Dict[str, Any]:
        """Get agent settings"""
        return {
            'max_concurrent_tasks': self.max_concurrent_tasks,
            'task_timeout': self.task_timeout,
            'retry_attempts': self.retry_attempts,
            'batch_size': self.batch_size,
            'workflow_pipeline': self.workflow_pipeline
        }