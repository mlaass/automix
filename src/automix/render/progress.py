"""Progress tracking functionality for AutoMix renderer.

This module handles real-time progress reporting and status tracking
during the rendering process with 10-second update frequency requirement.
"""

import threading
import time
from typing import Optional, List, Callable, Dict, Any
from datetime import datetime, timedelta
from ..models.enums import RenderPhase
from ..exceptions import SystemError


class ProgressTracker:
    """Tracks and reports progress during rendering operations with 10-second updates."""
    
    def __init__(self, callback: Optional[Callable] = None, update_interval: float = 10.0):
        """Initialize the progress tracker.
        
        Args:
            callback: Optional callback function for progress updates
            update_interval: Update interval in seconds (default 10.0 for requirement)
        """
        self.callback = callback
        self.update_interval = update_interval
        self.current_phase = RenderPhase.VALIDATION
        self.phase_progress = 0.0
        self.overall_progress = 0.0
        self.messages = []
        self.start_time = datetime.now()
        self.last_update_time = datetime.now()
        self.current_track = None
        self.context = {}
        
        # Phase weights for overall progress calculation
        self.phase_weights = {
            RenderPhase.VALIDATION: 0.10,
            RenderPhase.AUDIO_PROCESSING: 0.50,
            RenderPhase.VIDEO_PROCESSING: 0.30,
            RenderPhase.METADATA_GENERATION: 0.10
        }
        
        # Threading for automatic updates
        self._stop_updates = False
        self._update_thread = None
        self._lock = threading.Lock()
        
        # Start automatic update thread
        self._start_update_thread()
    
    def _start_update_thread(self) -> None:
        """Start the automatic update thread for 10-second intervals."""
        def update_worker():
            while not self._stop_updates:
                time.sleep(self.update_interval)
                if not self._stop_updates:
                    with self._lock:
                        self._trigger_callback()
        
        self._update_thread = threading.Thread(target=update_worker, daemon=True)
        self._update_thread.start()
    
    def _stop_update_thread(self) -> None:
        """Stop the automatic update thread."""
        self._stop_updates = True
        if self._update_thread and self._update_thread.is_alive():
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
    
    def _trigger_callback(self) -> None:
        """Trigger the progress callback with current state."""
        if self.callback:
            try:
                progress_info = {
                    'current_phase': self.current_phase.value,
                    'phase_progress': self.phase_progress,
                    'overall_progress': self.overall_progress,
                    'current_track': self.current_track,
                    'elapsed_time': (datetime.now() - self.start_time).total_seconds(),
                    'estimated_completion': self.get_estimated_completion(),
                    'messages': [msg for msg in self.messages[-5:]],  # Last 5 messages
                    'context': self.context.copy(),
                    'last_update': self.last_update_time.isoformat()
                }
                self.callback(progress_info)
            except Exception as e:
                # Log callback error but don't stop processing
                self.add_message(f"Progress callback error: {str(e)}", "warning")
    
    def update_progress(self, phase: RenderPhase, progress: float, 
                       context: Optional[Dict[str, Any]] = None) -> None:
        """Update the current progress state.
        
        Args:
            phase: Current rendering phase
            progress: Progress within current phase (0.0 to 1.0)
            context: Optional context information
            
        Raises:
            SystemError: If progress update fails
        """
        try:
            if not 0.0 <= progress <= 1.0:
                raise ValueError(f"Progress must be between 0.0 and 1.0, got {progress}")
            
            with self._lock:
                self.current_phase = phase
                self.phase_progress = progress
                self.overall_progress = self._calculate_overall_progress()
                self.last_update_time = datetime.now()
                
                if context:
                    self.context.update(context)
                
                # Trigger immediate callback for significant updates
                self._trigger_callback()
                
        except Exception as e:
            raise SystemError(
                f"Progress update failed: {str(e)}",
                error_code="SYSTEM_001",
                context={
                    "phase": phase.value,
                    "progress": progress,
                    "error": str(e),
                    "processing_phase": "progress_tracking",
                    "suggested_action": "Check progress tracking system integrity"
                }
            )
    
    def add_message(self, message: str, level: str = "info", 
                   context: Optional[Dict[str, Any]] = None) -> None:
        """Add a progress message.
        
        Args:
            message: Progress message text
            level: Message level (info, warning, error, debug)
            context: Optional context data
            
        Raises:
            SystemError: If message addition fails
        """
        try:
            valid_levels = ["info", "warning", "error", "debug"]
            if level not in valid_levels:
                raise ValueError(f"Invalid message level: {level}. Valid levels: {valid_levels}")
            
            with self._lock:
                message_entry = {
                    'message': message,
                    'level': level,
                    'timestamp': datetime.now().isoformat(),
                    'context': context
                }
                
                self.messages.append(message_entry)
                
                # Keep only last 100 messages to prevent memory issues
                if len(self.messages) > 100:
                    self.messages = self.messages[-100:]
                
                # Trigger callback for important messages
                if level in ["warning", "error"]:
                    self._trigger_callback()
                    
        except Exception as e:
            # Don't raise for message errors to avoid disrupting main process
            print(f"Warning: Failed to add progress message: {e}")
    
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
            'last_update': self.last_update_time.isoformat(),
            'update_interval': self.update_interval,
            'current_phase': self.current_phase.value,
            'phase_progress': self.phase_progress,
            'overall_progress': self.overall_progress
        }
    
    def get_update_interval(self) -> float:
        """Get the update interval in seconds.
        
        Returns:
            Update interval (should be <= 10.0 seconds per requirement)
        """
        return self.update_interval
    
    def is_update_frequency_compliant(self) -> bool:
        """Check if update frequency meets the 10-second requirement.
        
        Returns:
            True if update interval is <= 10.0 seconds
        """
        return self.update_interval <= 10.0
    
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
            self.context.clear()
    
    def get_status_summary(self) -> Dict[str, Any]:
        """Get a comprehensive status summary.
        
        Returns:
            Dictionary with complete status information
        """
        with self._lock:
            return {
                'current_phase': self.current_phase.value,
                'phase_progress': self.phase_progress,
                'overall_progress': self.overall_progress,
                'current_track': self.current_track,
                'elapsed_time': (datetime.now() - self.start_time).total_seconds(),
                'estimated_completion': self.get_estimated_completion().isoformat() if self.get_estimated_completion() else None,
                'recent_messages': self.messages[-10:],  # Last 10 messages
                'context': self.context.copy(),
                'performance_metrics': self.get_performance_metrics(),
                'update_frequency_compliant': self.is_update_frequency_compliant()
            }
    
    def __del__(self):
        """Cleanup when tracker is destroyed."""
        try:
            self._stop_update_thread()
        except:
            pass  # Ignore errors during cleanup
