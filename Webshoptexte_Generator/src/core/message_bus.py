"""
Modul: Message Bus
Beschreibung: Zentrale Nachrichtenvermittlung für Inter-Agent-Kommunikation
Autor: Project Manager Coordinator
Datum: 2025-01-28
Version: 1.0.0
"""

import asyncio
import json
import logging
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime, timedelta
from collections import defaultdict, deque
import uuid
from enum import Enum
from dataclasses import dataclass, asdict
import redis.asyncio as aioredis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)


class MessagePriority(Enum):
    """Message priority levels"""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


class MessageType(Enum):
    """Standard message types"""
    # Task Management
    TASK_ASSIGNED = "TASK_ASSIGNED"
    TASK_ACCEPTED = "TASK_ACCEPTED"
    TASK_REJECTED = "TASK_REJECTED"
    TASK_COMPLETED = "TASK_COMPLETED"
    TASK_FAILED = "TASK_FAILED"
    
    # Status Updates
    STATUS_REQUEST = "STATUS_REQUEST"
    STATUS_UPDATE = "STATUS_UPDATE"
    PROGRESS_UPDATE = "PROGRESS_UPDATE"
    
    # Data Transfer
    DATA_REQUEST = "DATA_REQUEST"
    DATA_RESPONSE = "DATA_RESPONSE"
    DATA_VALIDATION = "DATA_VALIDATION"
    
    # Error Handling
    ERROR_REPORT = "ERROR_REPORT"
    ERROR_RECOVERY = "ERROR_RECOVERY"
    
    # Coordination
    SYNC_REQUEST = "SYNC_REQUEST"
    BATCH_READY = "BATCH_READY"
    PIPELINE_COMPLETE = "PIPELINE_COMPLETE"
    
    # System
    HEARTBEAT = "HEARTBEAT"
    SHUTDOWN = "SHUTDOWN"


@dataclass
class Message:
    """Message data structure for inter-agent communication"""
    message_id: str
    sender: str
    receiver: str
    message_type: str
    payload: Dict[str, Any]
    correlation_id: Optional[str] = None
    priority: MessagePriority = MessagePriority.NORMAL
    timestamp: Optional[str] = None
    ttl: Optional[int] = None  # Time to live in seconds
    retry_count: int = 0
    
    def __post_init__(self):
        """Initialize computed fields"""
        if not self.message_id:
            self.message_id = str(uuid.uuid4())
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()
        if not self.correlation_id:
            self.correlation_id = self.message_id
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        data = asdict(self)
        data['priority'] = self.priority.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Message':
        """Create from dictionary"""
        data['priority'] = MessagePriority(data.get('priority', 1))
        return cls(**data)
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict())
    
    @classmethod
    def from_json(cls, json_str: str) -> 'Message':
        """Create from JSON string"""
        return cls.from_dict(json.loads(json_str))


class MessageBus:
    """
    Central message bus for agent communication.
    
    Features:
    - Async message passing
    - Priority queues
    - Message persistence with Redis
    - Dead letter queue for failed messages
    - Pub/Sub patterns
    - Message acknowledgment and retry
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize message bus.
        
        Args:
            config: Configuration dictionary with Redis settings
        """
        self.config = config
        self.redis_client: Optional[aioredis.Redis] = None
        self.subscribers: Dict[str, List[Callable]] = defaultdict(list)
        self.message_handlers: Dict[str, Callable] = {}
        self.dead_letter_queue: deque = deque(maxlen=1000)
        self.is_running = False
        
        # Configuration
        self.max_retry_attempts = config.get('max_retry_attempts', 3)
        self.retry_delay = config.get('retry_delay_seconds', 5)
        self.message_ttl = config.get('message_ttl_seconds', 3600)
        self.batch_size = config.get('batch_size', 10)
        
        # Statistics
        self.messages_sent = 0
        self.messages_delivered = 0
        self.messages_failed = 0
        
        # Background tasks
        self.background_tasks = []
        
    async def connect(self) -> None:
        """
        Connect to Redis.
        
        Raises:
            RedisError: If connection fails
        """
        try:
            self.redis_client = await aioredis.from_url(
                f"redis://{self.config.get('host', 'localhost')}:{self.config.get('port', 6379)}",
                db=self.config.get('db', 0),
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            
            # Test connection
            await self.redis_client.ping()
            logger.info("Successfully connected to Redis message bus")
            
            self.is_running = True
            
            # Start background tasks
            self.background_tasks = [
                asyncio.create_task(self._process_message_queue()),
                asyncio.create_task(self._process_retry_queue()),
                asyncio.create_task(self._cleanup_expired_messages())
            ]
            
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            # Fallback to in-memory queue if Redis is not available
            logger.warning("Falling back to in-memory message queue")
            self.redis_client = None
            self.is_running = True
    
    async def disconnect(self) -> None:
        """Disconnect from Redis and cleanup"""
        self.is_running = False
        
        # Cancel background tasks
        for task in self.background_tasks:
            task.cancel()
        
        if self.redis_client:
            await self.redis_client.close()
            
        logger.info("Message bus disconnected")
    
    async def send_message(
        self,
        message: Message,
        wait_for_ack: bool = False,
        timeout: float = 30.0
    ) -> Optional[Message]:
        """
        Send a message to an agent.
        
        Args:
            message: Message to send
            wait_for_ack: Whether to wait for acknowledgment
            timeout: Timeout for acknowledgment
            
        Returns:
            Response message if wait_for_ack is True
        """
        try:
            # Add to priority queue
            queue_name = f"queue:{message.receiver}:{message.priority.name}"
            
            if self.redis_client:
                # Use Redis for persistence
                await self.redis_client.lpush(queue_name, message.to_json())
                await self.redis_client.expire(queue_name, self.message_ttl)
                
                # Publish for real-time subscribers
                await self.redis_client.publish(
                    f"channel:{message.receiver}",
                    message.to_json()
                )
            else:
                # In-memory fallback
                await self._handle_local_message(message)
            
            self.messages_sent += 1
            logger.debug(f"Sent message {message.message_id} to {message.receiver}")
            
            if wait_for_ack:
                response = await self._wait_for_response(
                    message.correlation_id,
                    timeout
                )
                return response
                
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            self.messages_failed += 1
            await self._add_to_dead_letter_queue(message, str(e))
            raise
    
    async def broadcast(
        self,
        sender: str,
        message_type: str,
        payload: Dict[str, Any],
        exclude: Optional[List[str]] = None
    ) -> None:
        """
        Broadcast message to all agents.
        
        Args:
            sender: Sender agent ID
            message_type: Type of message
            payload: Message payload
            exclude: List of agent IDs to exclude
        """
        exclude = exclude or []
        
        # Get all registered agents
        agents = await self.get_registered_agents()
        
        for agent_id in agents:
            if agent_id not in exclude and agent_id != sender:
                message = Message(
                    message_id=str(uuid.uuid4()),
                    sender=sender,
                    receiver=agent_id,
                    message_type=message_type,
                    payload=payload,
                    priority=MessagePriority.NORMAL
                )
                await self.send_message(message)
    
    async def subscribe(
        self,
        agent_id: str,
        callback: Callable,
        message_types: Optional[List[str]] = None
    ) -> None:
        """
        Subscribe an agent to receive messages.
        
        Args:
            agent_id: Agent ID
            callback: Callback function for messages
            message_types: Optional list of message types to filter
        """
        self.subscribers[agent_id].append({
            'callback': callback,
            'message_types': message_types or []
        })
        
        # Register agent in Redis
        if self.redis_client:
            await self.redis_client.sadd("registered_agents", agent_id)
            
        logger.info(f"Agent {agent_id} subscribed to message bus")
    
    async def unsubscribe(self, agent_id: str) -> None:
        """
        Unsubscribe an agent from message bus.
        
        Args:
            agent_id: Agent ID to unsubscribe
        """
        if agent_id in self.subscribers:
            del self.subscribers[agent_id]
            
        if self.redis_client:
            await self.redis_client.srem("registered_agents", agent_id)
            
        logger.info(f"Agent {agent_id} unsubscribed from message bus")
    
    async def get_registered_agents(self) -> List[str]:
        """Get list of registered agents"""
        if self.redis_client:
            agents = await self.redis_client.smembers("registered_agents")
            return list(agents)
        else:
            return list(self.subscribers.keys())
    
    async def get_queue_length(self, agent_id: str) -> Dict[str, int]:
        """
        Get message queue lengths for an agent.
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Dictionary with queue lengths by priority
        """
        lengths = {}
        
        for priority in MessagePriority:
            queue_name = f"queue:{agent_id}:{priority.name}"
            
            if self.redis_client:
                length = await self.redis_client.llen(queue_name)
            else:
                length = 0  # In-memory queue length
                
            lengths[priority.name] = length
            
        return lengths
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Get message bus statistics"""
        stats = {
            'messages_sent': self.messages_sent,
            'messages_delivered': self.messages_delivered,
            'messages_failed': self.messages_failed,
            'dead_letter_queue_size': len(self.dead_letter_queue),
            'registered_agents': await self.get_registered_agents(),
            'is_connected': self.redis_client is not None
        }
        
        # Add queue lengths for all agents
        for agent_id in await self.get_registered_agents():
            stats[f'queue_{agent_id}'] = await self.get_queue_length(agent_id)
            
        return stats
    
    # Private methods
    
    async def _handle_local_message(self, message: Message) -> None:
        """Handle message in local memory (fallback)"""
        if message.receiver in self.subscribers:
            for subscriber in self.subscribers[message.receiver]:
                callback = subscriber['callback']
                message_types = subscriber['message_types']
                
                if not message_types or message.message_type in message_types:
                    await callback(message)
                    self.messages_delivered += 1
    
    async def _wait_for_response(
        self,
        correlation_id: str,
        timeout: float
    ) -> Optional[Message]:
        """Wait for response message"""
        start_time = asyncio.get_event_loop().time()
        
        while (asyncio.get_event_loop().time() - start_time) < timeout:
            # Check for response
            if self.redis_client:
                response_data = await self.redis_client.get(
                    f"response:{correlation_id}"
                )
                if response_data:
                    await self.redis_client.delete(f"response:{correlation_id}")
                    return Message.from_json(response_data)
                    
            await asyncio.sleep(0.1)
            
        return None
    
    async def _process_message_queue(self) -> None:
        """Background task to process message queues"""
        while self.is_running:
            try:
                if not self.redis_client:
                    await asyncio.sleep(1)
                    continue
                    
                # Process messages for each agent
                agents = await self.get_registered_agents()
                
                for agent_id in agents:
                    # Process by priority (highest first)
                    for priority in sorted(
                        MessagePriority,
                        key=lambda p: p.value,
                        reverse=True
                    ):
                        queue_name = f"queue:{agent_id}:{priority.name}"
                        
                        # Process batch of messages
                        for _ in range(self.batch_size):
                            message_data = await self.redis_client.rpop(queue_name)
                            
                            if not message_data:
                                break
                                
                            message = Message.from_json(message_data)
                            await self._deliver_message(message)
                            
                await asyncio.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Error processing message queue: {e}")
                await asyncio.sleep(1)
    
    async def _deliver_message(self, message: Message) -> None:
        """Deliver message to subscriber"""
        try:
            if message.receiver in self.subscribers:
                for subscriber in self.subscribers[message.receiver]:
                    callback = subscriber['callback']
                    message_types = subscriber['message_types']
                    
                    if not message_types or message.message_type in message_types:
                        await callback(message)
                        self.messages_delivered += 1
                        logger.debug(
                            f"Delivered message {message.message_id} to {message.receiver}"
                        )
                        
        except Exception as e:
            logger.error(f"Failed to deliver message {message.message_id}: {e}")
            
            # Retry logic
            message.retry_count += 1
            
            if message.retry_count < self.max_retry_attempts:
                await self._add_to_retry_queue(message)
            else:
                await self._add_to_dead_letter_queue(message, str(e))
    
    async def _add_to_retry_queue(self, message: Message) -> None:
        """Add message to retry queue"""
        if self.redis_client:
            retry_time = datetime.utcnow() + timedelta(
                seconds=self.retry_delay * message.retry_count
            )
            await self.redis_client.zadd(
                "retry_queue",
                {message.to_json(): retry_time.timestamp()}
            )
            logger.info(
                f"Message {message.message_id} added to retry queue "
                f"(attempt {message.retry_count}/{self.max_retry_attempts})"
            )
    
    async def _add_to_dead_letter_queue(
        self,
        message: Message,
        error: str
    ) -> None:
        """Add failed message to dead letter queue"""
        dead_letter_entry = {
            'message': message.to_dict(),
            'error': error,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        self.dead_letter_queue.append(dead_letter_entry)
        
        if self.redis_client:
            await self.redis_client.lpush(
                "dead_letter_queue",
                json.dumps(dead_letter_entry)
            )
            await self.redis_client.ltrim("dead_letter_queue", 0, 999)
            
        logger.error(
            f"Message {message.message_id} moved to dead letter queue: {error}"
        )
        self.messages_failed += 1
    
    async def _process_retry_queue(self) -> None:
        """Background task to process retry queue"""
        while self.is_running:
            try:
                if not self.redis_client:
                    await asyncio.sleep(5)
                    continue
                    
                # Get messages ready for retry
                current_time = datetime.utcnow().timestamp()
                messages = await self.redis_client.zrangebyscore(
                    "retry_queue",
                    0,
                    current_time,
                    start=0,
                    num=10
                )
                
                for message_data in messages:
                    message = Message.from_json(message_data)
                    
                    # Remove from retry queue
                    await self.redis_client.zrem("retry_queue", message_data)
                    
                    # Re-send message
                    await self.send_message(message)
                    
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"Error processing retry queue: {e}")
                await asyncio.sleep(5)
    
    async def _cleanup_expired_messages(self) -> None:
        """Background task to cleanup expired messages"""
        while self.is_running:
            try:
                if not self.redis_client:
                    await asyncio.sleep(60)
                    continue
                    
                # Cleanup old messages from dead letter queue
                await self.redis_client.ltrim("dead_letter_queue", 0, 999)
                
                # Cleanup expired response keys
                # (Implementation depends on specific needs)
                
                await asyncio.sleep(300)  # Run every 5 minutes
                
            except Exception as e:
                logger.error(f"Error cleaning up expired messages: {e}")
                await asyncio.sleep(60)


# Factory function for creating message bus instance
async def create_message_bus(config: Dict[str, Any]) -> MessageBus:
    """
    Create and initialize message bus.
    
    Args:
        config: Configuration dictionary
        
    Returns:
        Initialized MessageBus instance
    """
    message_bus = MessageBus(config)
    await message_bus.connect()
    return message_bus