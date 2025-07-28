"""
Base Agent Class
Provides the foundation for all agents in the Webshoptexte Generator system.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging
import uuid
from enum import Enum


class AgentStatus(Enum):
    """Agent status enumeration"""
    IDLE = "idle"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"
    BLOCKED = "blocked"


class Message:
    """Message class for inter-agent communication"""
    
    def __init__(
        self,
        sender: str,
        receiver: str,
        message_type: str,
        payload: Dict[str, Any],
        correlation_id: Optional[str] = None
    ):
        self.sender = sender
        self.receiver = receiver
        self.message_type = message_type
        self.payload = payload
        self.correlation_id = correlation_id or str(uuid.uuid4())
        self.timestamp = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary"""
        return {
            "sender": self.sender,
            "receiver": self.receiver,
            "message_type": self.message_type,
            "payload": self.payload,
            "correlation_id": self.correlation_id,
            "timestamp": self.timestamp
        }


class BaseAgent(ABC):
    """Abstract base class for all agents"""
    
    def __init__(self, agent_id: str, name: str, config: Dict[str, Any]):
        """
        Initialize base agent
        
        Args:
            agent_id: Unique identifier for the agent
            name: Human-readable name for the agent
            config: Configuration dictionary for the agent
        """
        self.agent_id = agent_id
        self.name = name
        self.config = config
        self.status = AgentStatus.IDLE
        self.current_task = None
        self.message_queue = []
        self.logger = logging.getLogger(f"agent.{agent_id}")
        
        # Statistics
        self.tasks_completed = 0
        self.tasks_failed = 0
        self.total_processing_time = 0
        self.last_activity = datetime.utcnow()
    
    @abstractmethod
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a task - must be implemented by each agent
        
        Args:
            task: Task dictionary containing task details
            
        Returns:
            Result dictionary with processing results
        """
        pass
    
    @abstractmethod
    def validate_task(self, task: Dict[str, Any]) -> bool:
        """
        Validate if the agent can handle the given task
        
        Args:
            task: Task to validate
            
        Returns:
            True if task is valid, False otherwise
        """
        pass
    
    async def receive_message(self, message: Message) -> None:
        """
        Receive a message from another agent
        
        Args:
            message: Message object
        """
        self.logger.info(f"Received message from {message.sender}: {message.message_type}")
        self.message_queue.append(message)
        
        # Process message based on type
        if message.message_type == "TASK_ASSIGNED":
            await self.handle_task_assignment(message.payload)
        elif message.message_type == "STATUS_REQUEST":
            await self.send_status_update()
    
    async def send_message(self, receiver: str, message_type: str, payload: Dict[str, Any]) -> None:
        """
        Send a message to another agent
        
        Args:
            receiver: Agent ID of the receiver
            message_type: Type of message
            payload: Message payload
        """
        message = Message(
            sender=self.agent_id,
            receiver=receiver,
            message_type=message_type,
            payload=payload
        )
        
        # This will be implemented by the message bus
        await self.message_bus.send(message)
    
    async def handle_task_assignment(self, task: Dict[str, Any]) -> None:
        """
        Handle task assignment
        
        Args:
            task: Task to be processed
        """
        if not self.validate_task(task):
            self.logger.error(f"Invalid task received: {task}")
            await self.send_message(
                task.get("sender", "project_manager"),
                "TASK_REJECTED",
                {"reason": "Invalid task format", "task_id": task.get("id")}
            )
            return
        
        self.status = AgentStatus.PROCESSING
        self.current_task = task
        
        try:
            start_time = datetime.utcnow()
            result = await self.process_task(task)
            end_time = datetime.utcnow()
            
            processing_time = (end_time - start_time).total_seconds()
            self.total_processing_time += processing_time
            self.tasks_completed += 1
            
            self.status = AgentStatus.COMPLETED
            
            await self.send_message(
                task.get("sender", "project_manager"),
                "TASK_COMPLETED",
                {
                    "task_id": task.get("id"),
                    "result": result,
                    "processing_time": processing_time
                }
            )
            
        except Exception as e:
            self.logger.error(f"Error processing task: {str(e)}")
            self.status = AgentStatus.ERROR
            self.tasks_failed += 1
            
            await self.send_message(
                task.get("sender", "project_manager"),
                "TASK_FAILED",
                {
                    "task_id": task.get("id"),
                    "error": str(e)
                }
            )
        
        finally:
            self.current_task = None
            self.last_activity = datetime.utcnow()
            if self.status != AgentStatus.ERROR:
                self.status = AgentStatus.IDLE
    
    async def send_status_update(self) -> None:
        """Send current status update"""
        status_data = {
            "agent_id": self.agent_id,
            "status": self.status.value,
            "current_task": self.current_task,
            "tasks_completed": self.tasks_completed,
            "tasks_failed": self.tasks_failed,
            "average_processing_time": (
                self.total_processing_time / self.tasks_completed 
                if self.tasks_completed > 0 else 0
            ),
            "last_activity": self.last_activity.isoformat()
        }
        
        await self.send_message(
            "project_manager",
            "STATUS_UPDATE",
            status_data
        )
    
    def get_capabilities(self) -> List[str]:
        """Get agent capabilities from config"""
        return self.config.get("capabilities", [])
    
    def get_settings(self) -> Dict[str, Any]:
        """Get agent settings from config"""
        return self.config.get("settings", {})
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id='{self.agent_id}', name='{self.name}', status='{self.status.value}')"