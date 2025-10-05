"""Progress tracking models.

This module defines progress tracking functionality for rendering operations
with real-time updates and 10-second frequency requirements.
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum

from .enums import RenderPhase


@dataclass
class ProgressMessage:
    """Represents a progress message with timestamp and level."""
    
    message: str
    level: str
    timestamp: datetime
    context: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            'message': self.message,
            'level': self.level,
            'timestamp': self.timestamp.isoformat(),
            'context': self.context
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProgressMessage':
        """Deserialize from dictionary."""
        return cls(
            message=data['message'],
            level=data['level'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            context=data.get('context')
        )


class ProgressTracker:
    """Tracks and reports progress during rendering operations with 10-second updates."""
    
    def __init__(self, callback: Optional[Callable] = None):
        """Initialize progress tracker.
        
        Args:
            callback: Optional callback function for progress updates
        """
        self.callback = callback
        self.current_phase = RenderPhase.VALIDATION
        self.phase_progress = 0.0
        self.overall_progress = 0.0
        self.messages: List[ProgressMessage] = []
        self.start_time = datetime.now()
        self.last_update_time = datetime.now()
        self.current_track: Optional[str] = None
        self.current_context: Dict[str, Any] = {}
        
        # Phase weights for overall progress calculation
        self.phase_weights = {
            RenderPhase.VALIDATION: 0.10,
            RenderPhase.AUDIO_PROCESSING: 0.50,
            RenderPhase.VIDEO_PROCESSING: 0.30,
            RenderPhase.METADATA_GENERATION: 0.10
        }
        
        # Threading for automatic updates
        self._stop_updates = False
        self._update_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        
        # Start automatic update thread
        self._start_update_thread()
    
    def _start_update_thread(self) -> None:
        """Start the automatic update thread for 10-second intervals."""
        def update_worker():
            while not self._stop_updates:
                time.sleep(10.0)  # 10-second interval requirement
                if not self._stop_updates:
                    with self._lock:
                        if self.callback:
                            self.callback(self._get_progress_info())
        
        self._update_thread = threading.Thread(target=update_worker, daemon=True)
        self._update_thread.start()
    
    def _stop_update_thread(self) -> None:
        """Stop the automatic update thread."""
        self._stop_updates = True
        if self._update_thread:
            self._update_thread.join(timeout=1.0)
    
    def _calculate_overall_progress(self) -> float:
        """Calculate overall progress based on current phase and phase progress.
        
        Returns:
            Overall progress (0.0 to 1.0)
        """
        completed_phases_weight = 0.0
        
        # Add weight of completed phases
        for phase, weight in self.phase_weights.items():
            if phase.value < self.current_phase.value:
                completed_phases_weight += weight
            elif phase == self.current_phase:
                # Add partial weight for current phase
                completed_phases_weight += weight * self.phase_progress
                break
        
        return min(completed_phases_weight, 1.0)
    
    def _get_progress_info(self) -> Dict[str, Any]:
        """Get current progress information for callbacks.
        
        Returns:
            Dictionary with progress information
        """
        return {
            'current_phase': self.current_phase.value,
            'phase_progress': self.phase_progress,
            'overall_progress': self.overall_progress,
            'current_track': self.current_track,
            'elapsed_time': (datetime.now() - self.start_time).total_seconds(),
            'estimated_completion': self.get_estimated_completion(),
            'messages': [msg.to_dict() for msg in self.messages[-5:]],  # Last 5 messages
            'context': self.current_context.copy()
        }
    
    def update_progress(self, phase: RenderPhase, phase_progress: float, 
                       context: Optional[Dict[str, Any]] = None) -> None:
        """Update the current progress state.
        
        Args:
            phase: Current rendering phase
            phase_progress: Progress within current phase (0.0 to 1.0)
            context: Optional context information
            
        Raises:
            ValueError: If phase_progress is out of range
        """
        if not 0.0 <= phase_progress <= 1.0:
            raise ValueError(f"Phase progress must be between 0.0 and 1.0, got {phase_progress}")
        
        with self._lock:
            self.current_phase = phase
            self.phase_progress = phase_progress
            self.overall_progress = self._calculate_overall_progress()
            self.last_update_time = datetime.now()
            
            if context:
                self.current_context.update(context)
            
            # Trigger immediate callback
            if self.callback:
                self.callback(self._get_progress_info())
    
    def add_message(self, message: str, level: str = "info", 
                   context: Optional[Dict[str, Any]] = None) -> None:
        """Add a progress message.
        
        Args:
            message: Progress message text
            level: Message level (info, warning, error, debug)
            context: Optional context data
            
        Raises:
            ValueError: If message level is invalid
        """
        valid_levels = ["info", "warning", "error", "debug"]
        if level not in valid_levels:
            raise ValueError(f"Invalid message level: {level}. Valid levels: {valid_levels}")
        
        with self._lock:
            progress_message = ProgressMessage(
                message=message,
                level=level,
                timestamp=datetime.now(),
                context=context
            )
            
            self.messages.append(progress_message)
            
            # Keep only last 100 messages to prevent memory issues
            if len(self.messages) > 100:
                self.messages = self.messages[-100:]
    
    def set_current_track(self, track_info: str) -> None:
        """Set the current track being processed.
        
        Args:
            track_info: Information about the current track
        """
        with self._lock:
            self.current_track = track_info
    
    def get_estimated_completion(self) -> Optional[datetime]:
        """Get estimated completion time based on current progress.
        
        Returns:
            Estimated completion datetime, or None if insufficient data
        """
        if self.overall_progress <= 0.0:
            return None
        
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        if elapsed < 5.0:  # Need at least 5 seconds of data
            return None
        
        # Estimate total time based on current progress
        estimated_total_time = elapsed / self.overall_progress
        remaining_time = estimated_total_time - elapsed
        
        return datetime.now() + timedelta(seconds=remaining_time)
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for the rendering process.
        
        Returns:
            Dictionary with performance metrics
        """
        elapsed_time = (datetime.now() - self.start_time).total_seconds()
        
        processing_speed = None
        if self.overall_progress > 0.0 and elapsed_time > 0.0:
            processing_speed = self.overall_progress / elapsed_time
        
        return {
            'elapsed_time': elapsed_time,
            'processing_speed': processing_speed,
            'messages_count': len(self.messages),
            'last_update': self.last_update_time.isoformat()
        }
    
    def get_update_interval(self) -> float:
        """Get the update interval in seconds.
        
        Returns:
            Update interval (should be <= 10.0 seconds)
        """
        return 10.0  # 10-second requirement
    
    def reset(self) -> None:
        """Reset progress tracker for a new job."""
        with self._lock:
            self.current_phase = RenderPhase.VALIDATION
            self.phase_progress = 0.0
            self.overall_progress = 0.0
            self.messages.clear()
            self.start_time = datetime.now()
            self.last_update_time = datetime.now()
            self.current_track = None
            self.current_context.clear()
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize progress tracker to dictionary.
        
        Returns:
            Dictionary representation
        """
        with self._lock:
            return {
                'current_phase': self.current_phase.value,
                'phase_progress': self.phase_progress,
                'overall_progress': self.overall_progress,
                'messages': [msg.to_dict() for msg in self.messages],
                'start_time': self.start_time.isoformat(),
                'last_update_time': self.last_update_time.isoformat(),
                'current_track': self.current_track,
                'current_context': self.current_context.copy()
            }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProgressTracker':
        """Deserialize progress tracker from dictionary.
        
        Args:
            data: Dictionary representation
            
        Returns:
            ProgressTracker instance
        """
        tracker = cls.__new__(cls)  # Skip __init__ to avoid starting thread
        tracker.callback = None
        tracker.current_phase = RenderPhase(data['current_phase'])
        tracker.phase_progress = data['phase_progress']
        tracker.overall_progress = data['overall_progress']
        tracker.messages = [ProgressMessage.from_dict(msg) for msg in data['messages']]
        tracker.start_time = datetime.fromisoformat(data['start_time'])
        tracker.last_update_time = datetime.fromisoformat(data['last_update_time'])
        tracker.current_track = data.get('current_track')
        tracker.current_context = data.get('current_context', {})
        
        # Initialize threading attributes
        tracker._stop_updates = True  # Don't start thread for deserialized tracker
        tracker._update_thread = None
        tracker._lock = threading.Lock()
        
        # Initialize phase weights
        tracker.phase_weights = {
            RenderPhase.VALIDATION: 0.10,
            RenderPhase.AUDIO_PROCESSING: 0.50,
            RenderPhase.VIDEO_PROCESSING: 0.30,
            RenderPhase.METADATA_GENERATION: 0.10
        }
        
        return tracker
    
    def __del__(self):
        """Cleanup when tracker is destroyed."""
        try:
            self._stop_update_thread()
        except:
            pass  # Ignore errors during cleanup
