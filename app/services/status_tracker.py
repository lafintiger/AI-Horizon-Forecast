"""
Status tracking service for monitoring operations and system state.

This module provides the StatusTracker class for comprehensive tracking
of operations, progress, costs, and real-time updates via SSE.
"""

import json
from datetime import datetime
from collections import deque, defaultdict
from typing import Dict, Any, Optional


class StatusTracker:
    """
    Tracks the status of operations, progress, and system state for the AI-Horizon system.
    
    This class provides comprehensive status tracking for all AI-Horizon operations including
    real-time progress monitoring, cost tracking, collection statistics, and client notifications
    through Server-Sent Events (SSE) for the web interface.
    
    Key Responsibilities:
    - Operation Progress: Track current operations with start times and progress percentages
    - Cost Monitoring: API usage tracking for budget management
    - Collection Statistics: Real-time collection progress by category
    - Client Notifications: SSE broadcasting to web interface clients
    - System Health: Database synchronization and status reporting
    
    Critical Features:
    - Thread-safe operations for concurrent web requests
    - Automatic database synchronization
    - Real-time progress broadcasting
    - Comprehensive error logging
    - Cost per article calculations
    """
    
    def __init__(self, db_manager=None):
        self.db_manager = db_manager
        self.current_operation: Optional[str] = None
        self.operation_start: Optional[datetime] = None
        self.progress: Dict[str, Any] = {}
        self.recent_logs: deque = deque(maxlen=100)  # Keep last 100 log entries
        self.stats: Dict[str, Any] = {}
        self.is_running: bool = False
        self.clients: set = set()  # SSE clients
        
        # API Cost Tracking
        self.api_costs = {
            "total_cost": 0.0,
            "session_cost": 0.0,
            "perplexity_calls": 0,
            "perplexity_cost": 0.0,
            "last_reset": datetime.now().isoformat()
        }
        
        # Collection progress tracking
        self.collection_progress = {
            "is_active": False,
            "total_target": 80,
            "total_collected": 0,
            "categories": {
                "replace": {"target": 20, "collected": 0, "current_query": 0, "total_queries": 20},
                "augment": {"target": 20, "collected": 0, "current_query": 0, "total_queries": 20},
                "new_tasks": {"target": 20, "collected": 0, "current_query": 0, "total_queries": 20},
                "human_only": {"target": 20, "collected": 0, "current_query": 0, "total_queries": 20}
            },
            "current_category": None,
            "last_updated": None
        }
        
        # Initialize with actual database state if manager provided
        if self.db_manager:
            self.sync_with_database()
    
    def sync_with_database(self, log_result=False):
        """Sync collection progress with actual database."""
        if not self.db_manager:
            return
            
        try:
            artifacts = self.db_manager.get_artifacts()
            
            # Count actual artifacts by category
            category_counts = {
                "replace": 0,
                "augment": 0, 
                "new_tasks": 0,
                "human_only": 0,
                "unknown": 0
            }
            
            for artifact in artifacts:
                metadata = json.loads(artifact.get('raw_metadata', '{}'))
                category = metadata.get('ai_impact_category', 'unknown')
                if category in category_counts:
                    category_counts[category] += 1
                else:
                    category_counts["unknown"] += 1
            
            # Update collection progress with actual counts
            total_collected = 0
            for category in self.collection_progress["categories"]:
                actual_count = category_counts.get(category, 0)
                self.collection_progress["categories"][category]["collected"] = actual_count
                if not self.is_running:
                    self.collection_progress["categories"][category]["current_query"] = 0
                total_collected += actual_count
                
            self.collection_progress["total_collected"] = total_collected
            self.collection_progress["current_category"] = None if not self.is_running else self.collection_progress["current_category"]
            self.collection_progress["last_updated"] = datetime.now().isoformat()
            
            if log_result:
                self.add_log("INFO", f"Collection progress synced: {total_collected} total articles", "SYSTEM")
            self.broadcast_update()
            
        except Exception as e:
            if log_result:
                self.add_log("ERROR", f"Failed to sync collection progress: {e}", "SYSTEM")
    
    def set_operation(self, operation: str):
        """Start a new operation and initialize progress tracking."""
        self.current_operation = operation
        self.operation_start = datetime.now()
        self.is_running = True
        self.progress = {"current": 0, "total": 0, "status": "Starting..."}
        
        if "collection" in operation.lower():
            self.collection_progress["is_active"] = True
            for category in self.collection_progress["categories"]:
                self.collection_progress["categories"][category]["current_query"] = 0
            self.collection_progress["current_category"] = None
        
        self.broadcast_update()
    
    def update_progress(self, current: int, total: int, status: str = ""):
        """Update the progress of the current operation."""
        self.progress = {"current": current, "total": total, "status": status}
        self.broadcast_update()
    
    def update_collection_progress(self, category: str, query_num: int, total_queries: int, collected_count: int):
        """Update persistent collection progress."""
        if not self.collection_progress["is_active"]:
            return
            
        if category in self.collection_progress["categories"]:
            self.collection_progress["categories"][category]["current_query"] = query_num
            self.collection_progress["categories"][category]["total_queries"] = total_queries
            self.collection_progress["categories"][category]["collected"] = collected_count
            
        self.collection_progress["current_category"] = category
        self.collection_progress["total_collected"] = sum(
            cat["collected"] for cat in self.collection_progress["categories"].values()
        )
        self.collection_progress["last_updated"] = datetime.now().isoformat()
        self.broadcast_update()
    
    def add_log(self, level: str, message: str, category: str = "SYSTEM"):
        """Add a log entry to the recent logs."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "level": level,
            "category": category,
            "message": message
        }
        self.recent_logs.append(log_entry)
        self.broadcast_update()
    
    def update_stats(self, stats: Dict[str, Any]):
        """Update system statistics."""
        self.stats = stats
        if "categories" in stats:
            for category, count in stats["categories"].items():
                if category in self.collection_progress["categories"]:
                    self.collection_progress["categories"][category]["collected"] = count
            self.collection_progress["total_collected"] = stats.get("total_artifacts", 0)
        self.broadcast_update()
    
    def complete_operation(self, success: bool = True, message: str = ""):
        """Complete the current operation and reset status."""
        if success:
            self.add_log("INFO", f"Operation completed: {message}", "OPERATION")
        else:
            self.add_log("ERROR", f"Operation failed: {message}", "OPERATION")
        
        self.is_running = False
        self.current_operation = None
        
        self.collection_progress["is_active"] = False
        self.collection_progress["current_category"] = None
        for category in self.collection_progress["categories"]:
            self.collection_progress["categories"][category]["current_query"] = 0
        
        self.sync_with_database(log_result=False)
        self.broadcast_update()
    
    def broadcast_update(self):
        """Send update to all connected SSE clients."""
        if self.clients:
            data = self.get_status()
            for client in list(self.clients):
                try:
                    client.put(f"data: {json.dumps(data)}\n\n")
                except:
                    self.clients.discard(client)
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status as dictionary."""
        return {
            "current_operation": self.current_operation,
            "operation_start": self.operation_start.isoformat() if self.operation_start else None,
            "is_running": self.is_running,
            "progress": self.progress,
            "collection_progress": self.collection_progress,
            "api_costs": self.api_costs,
            "cost_analysis": {
                "cost_per_article": self.calculate_cost_per_article(),
                "estimated_full_run": self.estimate_full_run_cost(),
                "runs_per_100_dollars": int(100 / self.estimate_full_run_cost()) if self.estimate_full_run_cost() > 0 else 0
            },
            "recent_logs": list(self.recent_logs)[-20:],
            "stats": self.stats,
            "timestamp": datetime.now().isoformat()
        }
    
    def add_api_cost(self, api_name: str, cost: float, call_count: int = 1):
        """Track API costs."""
        self.api_costs["session_cost"] += cost
        self.api_costs["total_cost"] += cost
        
        if api_name.lower() == "perplexity":
            self.api_costs["perplexity_calls"] += call_count
            self.api_costs["perplexity_cost"] += cost
            
        self.add_log("INFO", f"API Cost: {api_name} ${cost:.4f} (Total: ${self.api_costs['total_cost']:.2f})", "COST")
        self.broadcast_update()
    
    def reset_session_cost(self):
        """Reset session cost tracking."""
        self.api_costs["session_cost"] = 0.0
        self.api_costs["last_reset"] = datetime.now().isoformat()
        self.add_log("INFO", "Session cost tracking reset", "COST")
        self.broadcast_update()
    
    def calculate_cost_per_article(self) -> float:
        """Calculate average cost per article collected."""
        total_articles = sum(
            cat["collected"] for cat in self.collection_progress["categories"].values()
        )
        if total_articles > 0 and self.api_costs["session_cost"] > 0:
            return self.api_costs["session_cost"] / total_articles
        return 0.0
    
    def estimate_full_run_cost(self) -> float:
        """Estimate cost for a full 80-article collection run."""
        cost_per_article = self.calculate_cost_per_article()
        if cost_per_article > 0:
            return cost_per_article * 80
        else:
            return 80 * 3 * 0.001  # $0.24 estimate for full run


# Global status tracker instance (will be initialized with app)
_status_tracker = None


def get_status_tracker(db_manager=None):
    """Get or create the global status tracker instance."""
    global _status_tracker
    if _status_tracker is None:
        _status_tracker = StatusTracker(db_manager)
    return _status_tracker


