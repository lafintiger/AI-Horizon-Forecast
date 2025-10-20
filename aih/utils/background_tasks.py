"""
Background Task Management for AI-Horizon

Provides centralized management of background tasks with:
- Thread pool for controlled concurrency
- Task tracking and status monitoring
- Graceful shutdown handling
- Resource cleanup

Replaces scattered daemon thread creation with managed task execution.
"""

from concurrent.futures import ThreadPoolExecutor, Future
from typing import Callable, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import threading
import time

from aih.utils.logging import get_logger

logger = get_logger(__name__)


class TaskStatus(Enum):
    """Task execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskInfo:
    """Information about a background task."""
    task_id: str
    description: str
    status: TaskStatus
    future: Future
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    result: Any = None


class BackgroundTaskManager:
    """
    Centralized manager for background tasks.
    
    Features:
    - Thread pool with configurable max workers
    - Task tracking and status monitoring
    - Automatic cleanup of completed tasks
    - Graceful shutdown support
    - Task cancellation
    
    Usage:
        # Initialize (usually done once at app startup)
        task_manager = BackgroundTaskManager(max_workers=5)
        
        # Submit a task
        def my_task(arg1, arg2):
            # Do work...
            return result
        
        task_id = task_manager.submit_task(
            task_id="my_collection",
            func=my_task,
            description="Collect artifacts",
            args=(val1, val2)
        )
        
        # Check status
        status = task_manager.get_task_status(task_id)
        
        # Get result (blocks until complete)
        result = task_manager.get_task_result(task_id, timeout=60)
        
        # Shutdown gracefully
        task_manager.shutdown(wait=True)
    """
    
    def __init__(self, max_workers: int = 5, cleanup_interval: int = 300):
        """
        Initialize the background task manager.
        
        Args:
            max_workers: Maximum number of concurrent background tasks (default: 5)
            cleanup_interval: Seconds between cleanup of completed tasks (default: 300)
        """
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="aih-worker"
        )
        
        # Task tracking
        self.active_tasks: Dict[str, TaskInfo] = {}
        self.task_lock = threading.Lock()
        
        # Statistics
        self.stats = {
            'total_submitted': 0,
            'total_completed': 0,
            'total_failed': 0,
            'total_cancelled': 0,
            'peak_concurrent': 0
        }
        
        # Cleanup thread
        self.cleanup_interval = cleanup_interval
        self._cleanup_thread = None
        self._shutdown = False
        self._start_cleanup_thread()
        
        logger.info(f"BackgroundTaskManager initialized with {max_workers} workers")
    
    def submit_task(
        self,
        task_id: str,
        func: Callable,
        description: str = "",
        args: tuple = (),
        kwargs: dict = None,
        replace_existing: bool = True
    ) -> str:
        """
        Submit a background task for execution.
        
        Args:
            task_id: Unique identifier for the task
            func: Callable to execute in background
            description: Human-readable task description
            args: Positional arguments for func
            kwargs: Keyword arguments for func
            replace_existing: If True, cancel existing task with same ID
        
        Returns:
            The task_id
        
        Raises:
            ValueError: If task_id exists and replace_existing is False
        """
        if kwargs is None:
            kwargs = {}
        
        with self.task_lock:
            # Handle existing task
            if task_id in self.active_tasks:
                if replace_existing:
                    logger.warning(f"Replacing existing task: {task_id}")
                    self.cancel_task(task_id)
                else:
                    raise ValueError(f"Task {task_id} already exists")
            
            # Submit to executor
            future = self.executor.submit(func, *args, **kwargs)
            
            # Create task info
            task_info = TaskInfo(
                task_id=task_id,
                description=description or str(func.__name__),
                status=TaskStatus.PENDING,
                future=future
            )
            
            # Add completion callback
            future.add_done_callback(
                lambda f: self._on_task_complete(task_id, f)
            )
            
            # Track task
            self.active_tasks[task_id] = task_info
            self.stats['total_submitted'] += 1
            
            # Update peak concurrent
            current_active = len([t for t in self.active_tasks.values() 
                                 if t.status in [TaskStatus.PENDING, TaskStatus.RUNNING]])
            if current_active > self.stats['peak_concurrent']:
                self.stats['peak_concurrent'] = current_active
            
            logger.info(f"✅ Submitted task: {task_id} - {description}")
            return task_id
    
    def _on_task_complete(self, task_id: str, future: Future) -> None:
        """Callback when a task completes."""
        with self.task_lock:
            if task_id not in self.active_tasks:
                return
            
            task_info = self.active_tasks[task_id]
            task_info.completed_at = datetime.now()
            
            try:
                if future.cancelled():
                    task_info.status = TaskStatus.CANCELLED
                    self.stats['total_cancelled'] += 1
                    logger.info(f"❌ Task cancelled: {task_id}")
                
                elif future.exception():
                    task_info.status = TaskStatus.FAILED
                    task_info.error = str(future.exception())
                    self.stats['total_failed'] += 1
                    logger.error(f"❌ Task failed: {task_id} - {task_info.error}")
                
                else:
                    task_info.status = TaskStatus.COMPLETED
                    task_info.result = future.result()
                    self.stats['total_completed'] += 1
                    logger.info(f"✅ Task completed: {task_id}")
            
            except Exception as e:
                logger.error(f"Error in task completion callback for {task_id}: {e}")
    
    def get_task_status(self, task_id: str) -> Optional[TaskStatus]:
        """
        Get the current status of a task.
        
        Args:
            task_id: Task identifier
        
        Returns:
            TaskStatus enum value, or None if task not found
        """
        with self.task_lock:
            if task_id not in self.active_tasks:
                return None
            
            task_info = self.active_tasks[task_id]
            
            # Update status if running
            if task_info.status == TaskStatus.PENDING and task_info.future.running():
                task_info.status = TaskStatus.RUNNING
            
            return task_info.status
    
    def get_task_info(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a task.
        
        Args:
            task_id: Task identifier
        
        Returns:
            Dictionary with task details, or None if not found
        """
        with self.task_lock:
            if task_id not in self.active_tasks:
                return None
            
            task_info = self.active_tasks[task_id]
            
            return {
                'task_id': task_info.task_id,
                'description': task_info.description,
                'status': task_info.status.value,
                'started_at': task_info.started_at.isoformat(),
                'completed_at': task_info.completed_at.isoformat() if task_info.completed_at else None,
                'error': task_info.error,
                'running': task_info.future.running(),
                'done': task_info.future.done()
            }
    
    def get_task_result(self, task_id: str, timeout: Optional[float] = None) -> Any:
        """
        Get the result of a completed task (blocks until complete).
        
        Args:
            task_id: Task identifier
            timeout: Maximum time to wait in seconds (None = wait forever)
        
        Returns:
            Task result
        
        Raises:
            KeyError: If task not found
            TimeoutError: If timeout exceeded
            Exception: If task failed with an exception
        """
        with self.task_lock:
            if task_id not in self.active_tasks:
                raise KeyError(f"Task {task_id} not found")
            
            task_info = self.active_tasks[task_id]
        
        # Wait for result (releases lock)
        return task_info.future.result(timeout=timeout)
    
    def cancel_task(self, task_id: str) -> bool:
        """
        Cancel a running or pending task.
        
        Args:
            task_id: Task identifier
        
        Returns:
            True if cancelled, False if already completed or not found
        """
        with self.task_lock:
            if task_id not in self.active_tasks:
                return False
            
            task_info = self.active_tasks[task_id]
            cancelled = task_info.future.cancel()
            
            if cancelled:
                task_info.status = TaskStatus.CANCELLED
                task_info.completed_at = datetime.now()
                logger.info(f"Cancelled task: {task_id}")
            
            return cancelled
    
    def list_active_tasks(self) -> Dict[str, Dict[str, Any]]:
        """
        Get information about all active (running or pending) tasks.
        
        Returns:
            Dictionary mapping task_id to task info
        """
        with self.task_lock:
            active = {}
            for task_id, task_info in self.active_tasks.items():
                if task_info.status in [TaskStatus.PENDING, TaskStatus.RUNNING]:
                    active[task_id] = {
                        'description': task_info.description,
                        'status': task_info.status.value,
                        'started_at': task_info.started_at.isoformat()
                    }
            return active
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get task manager statistics.
        
        Returns:
            Dictionary with statistics
        """
        with self.task_lock:
            active_count = len([t for t in self.active_tasks.values() 
                               if t.status in [TaskStatus.PENDING, TaskStatus.RUNNING]])
            
            return {
                **self.stats,
                'current_active': active_count,
                'total_tracked': len(self.active_tasks),
                'max_workers': self.max_workers
            }
    
    def _start_cleanup_thread(self) -> None:
        """Start the cleanup thread for removing old completed tasks."""
        def cleanup_loop():
            while not self._shutdown:
                time.sleep(self.cleanup_interval)
                if not self._shutdown:
                    self._cleanup_old_tasks()
        
        self._cleanup_thread = threading.Thread(
            target=cleanup_loop,
            name="task-cleanup",
            daemon=True
        )
        self._cleanup_thread.start()
    
    def _cleanup_old_tasks(self, max_age_seconds: int = 3600) -> None:
        """
        Remove old completed tasks from tracking.
        
        Args:
            max_age_seconds: Remove tasks completed more than this many seconds ago
        """
        with self.task_lock:
            now = datetime.now()
            to_remove = []
            
            for task_id, task_info in self.active_tasks.items():
                if task_info.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                    if task_info.completed_at:
                        age = (now - task_info.completed_at).total_seconds()
                        if age > max_age_seconds:
                            to_remove.append(task_id)
            
            for task_id in to_remove:
                del self.active_tasks[task_id]
            
            if to_remove:
                logger.info(f"Cleaned up {len(to_remove)} old tasks")
    
    def shutdown(self, wait: bool = True, timeout: Optional[float] = None) -> None:
        """
        Shutdown the task manager and cleanup resources.
        
        Args:
            wait: If True, wait for active tasks to complete
            timeout: Maximum time to wait in seconds (only if wait=True)
        """
        logger.info(f"Shutting down BackgroundTaskManager (wait={wait})...")
        
        self._shutdown = True
        
        # Shutdown executor
        self.executor.shutdown(wait=wait, cancel_futures=not wait)
        
        # Final cleanup
        with self.task_lock:
            active_count = len([t for t in self.active_tasks.values() 
                               if t.status in [TaskStatus.PENDING, TaskStatus.RUNNING]])
            
            if active_count > 0:
                logger.warning(f"{active_count} tasks were still active at shutdown")
        
        logger.info("BackgroundTaskManager shutdown complete")


# Global task manager instance (initialized by application)
_global_task_manager: Optional[BackgroundTaskManager] = None


def get_task_manager() -> BackgroundTaskManager:
    """
    Get the global task manager instance.
    
    Returns:
        The global BackgroundTaskManager
    
    Raises:
        RuntimeError: If task manager not initialized
    """
    if _global_task_manager is None:
        raise RuntimeError("Task manager not initialized. Call initialize_task_manager() first.")
    return _global_task_manager


def initialize_task_manager(max_workers: int = 5) -> BackgroundTaskManager:
    """
    Initialize the global task manager.
    
    Args:
        max_workers: Maximum concurrent background tasks
    
    Returns:
        The initialized BackgroundTaskManager
    """
    global _global_task_manager
    
    if _global_task_manager is not None:
        logger.warning("Task manager already initialized")
        return _global_task_manager
    
    _global_task_manager = BackgroundTaskManager(max_workers=max_workers)
    return _global_task_manager


def shutdown_task_manager(wait: bool = True) -> None:
    """
    Shutdown the global task manager.
    
    Args:
        wait: If True, wait for active tasks to complete
    """
    global _global_task_manager
    
    if _global_task_manager is not None:
        _global_task_manager.shutdown(wait=wait)
        _global_task_manager = None


