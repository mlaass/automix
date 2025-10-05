"""RenderJob entity and related models.

This module defines the RenderJob entity that tracks the state and progress
of rendering operations from mix plan input to output files.
"""

import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
from enum import Enum

from .output import OutputConfig
from .progress import ProgressTracker


class RenderStatus(Enum):
    """Enumeration of render job statuses."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class RenderJob:
    """Represents a rendering job with state tracking and progress monitoring."""
    
    def __init__(self, mix_plan: Dict[str, Any], output_config: OutputConfig):
        """Initialize a new render job.
        
        Args:
            mix_plan: The mix plan JSON data to render
            output_config: Output configuration settings
            
        Raises:
            ValueError: If mix_plan or output_config is invalid
        """
        if mix_plan is None:
            raise ValueError("mix_plan cannot be None")
        
        if output_config is None:
            raise ValueError("output_config cannot be None")
        
        self.job_id = str(uuid.uuid4())
        self.mix_plan = mix_plan
        self.output_config = output_config
        self.status = RenderStatus.PENDING
        self.created_at = datetime.now()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.error_message: Optional[str] = None
        self.output_files: List[str] = []
        self.progress = ProgressTracker()
        
        # Validate inputs
        self._validate_mix_plan()
        self._validate_output_config()
    
    def _validate_mix_plan(self) -> None:
        """Validate the mix plan structure.
        
        Raises:
            ValueError: If mix plan is invalid
        """
        if not isinstance(self.mix_plan, dict):
            raise ValueError("mix_plan must be a dictionary")
        
        # Check required top-level fields
        required_fields = ["metadata", "tracks", "sequence", "transitions"]
        for field in required_fields:
            if field not in self.mix_plan:
                raise ValueError(f"mix_plan missing required field: {field}")
        
        # Validate metadata
        metadata = self.mix_plan["metadata"]
        if not isinstance(metadata, dict):
            raise ValueError("mix_plan.metadata must be a dictionary")
        
        required_metadata = ["version", "total_duration", "num_tracks"]
        for field in required_metadata:
            if field not in metadata:
                raise ValueError(f"mix_plan.metadata missing required field: {field}")
        
        # Validate tracks
        tracks = self.mix_plan["tracks"]
        if not isinstance(tracks, list):
            raise ValueError("mix_plan.tracks must be a list")
        
        if len(tracks) != metadata["num_tracks"]:
            raise ValueError(f"Number of tracks ({len(tracks)}) doesn't match metadata ({metadata['num_tracks']})")
        
        # Validate each track
        for i, track in enumerate(tracks):
            if not isinstance(track, dict):
                raise ValueError(f"Track {i} must be a dictionary")
            
            required_track_fields = ["id", "file_path", "duration"]
            for field in required_track_fields:
                if field not in track:
                    raise ValueError(f"Track {i} missing required field: {field}")
    
    def _validate_output_config(self) -> None:
        """Validate the output configuration.
        
        Raises:
            ValueError: If output config is invalid
        """
        try:
            self.output_config.validate()
        except Exception as e:
            raise ValueError(f"Invalid output configuration: {e}")
    
    def validate_mix_plan(self) -> bool:
        """Validate mix plan against schema.
        
        Returns:
            True if valid
            
        Raises:
            ValueError: If validation fails
        """
        self._validate_mix_plan()
        
        # Additional validation: check track references in sequence
        track_ids = {track["id"] for track in self.mix_plan["tracks"]}
        
        for seq_item in self.mix_plan["sequence"]:
            if seq_item["track_id"] not in track_ids:
                raise ValueError(f"Sequence references unknown track: {seq_item['track_id']}")
        
        # Validate transitions
        for transition in self.mix_plan["transitions"]:
            from_track = transition["from_track"]
            to_track = transition["to_track"]
            
            if from_track not in track_ids:
                raise ValueError(f"Transition references unknown from_track: {from_track}")
            
            if to_track not in track_ids:
                raise ValueError(f"Transition references unknown to_track: {to_track}")
            
            # Check transition duration vs track length
            from_track_data = next(t for t in self.mix_plan["tracks"] if t["id"] == from_track)
            transition_duration = transition["duration"]
            
            if transition_duration > from_track_data["duration"]:
                raise ValueError(
                    f"Transition duration {transition_duration}s exceeds track length "
                    f"{from_track_data['duration']}s for track {from_track}"
                )
        
        return True
    
    def validate_output_paths(self) -> bool:
        """Validate that output paths are writable.
        
        Returns:
            True if valid
            
        Raises:
            ValueError: If paths are not writable
        """
        output_dir = self.output_config.output_directory
        
        if not output_dir.exists():
            raise ValueError(f"Output directory does not exist: {output_dir}")
        
        if not output_dir.is_dir():
            raise ValueError(f"Output path is not a directory: {output_dir}")
        
        # Test write permissions
        test_file = output_dir / f".test_write_{self.job_id}"
        try:
            test_file.write_text("test")
            test_file.unlink()
        except Exception:
            raise ValueError(f"Output directory is not writable: {output_dir}")
        
        return True
    
    def start_processing(self) -> None:
        """Mark the job as started and update status.
        
        Raises:
            ValueError: If job is not in PENDING state
        """
        if self.status != RenderStatus.PENDING:
            raise ValueError(f"Invalid state transition from {self.status.value} to processing")
        
        self.status = RenderStatus.PROCESSING
        self.started_at = datetime.now()
    
    def complete_successfully(self) -> None:
        """Mark the job as completed successfully.
        
        Raises:
            ValueError: If job is not in PROCESSING state
        """
        if self.status != RenderStatus.PROCESSING:
            raise ValueError(f"Invalid state transition from {self.status.value} to completed")
        
        self.status = RenderStatus.COMPLETED
        self.completed_at = datetime.now()
    
    def fail_with_error(self, error_message: str) -> None:
        """Mark the job as failed with an error message.
        
        Args:
            error_message: Description of the error that occurred
        """
        self.status = RenderStatus.FAILED
        self.completed_at = datetime.now()
        self.error_message = error_message
    
    def update_progress(self, overall_progress: float, message: str = "") -> None:
        """Update job progress.
        
        Args:
            overall_progress: Overall progress (0.0 to 1.0)
            message: Optional progress message
        """
        if not 0.0 <= overall_progress <= 1.0:
            raise ValueError(f"Progress must be between 0.0 and 1.0, got {overall_progress}")
        
        self.progress.overall_progress = overall_progress
        if message:
            self.progress.add_message(message, "info")
    
    def add_output_file(self, file_path: str) -> None:
        """Add an output file to the job's file list.
        
        Args:
            file_path: Path to the generated output file
        """
        if file_path not in self.output_files:
            self.output_files.append(file_path)
    
    @property
    def render_duration(self) -> Optional[float]:
        """Get the total render duration in seconds.
        
        Returns:
            Duration in seconds, or None if not completed
        """
        if self.started_at is None or self.completed_at is None:
            return None
        
        return (self.completed_at - self.started_at).total_seconds()
    
    @property
    def duration(self) -> float:
        """Get the mix duration from metadata.
        
        Returns:
            Mix duration in seconds
        """
        return self.mix_plan["metadata"]["total_duration"]
    
    @property
    def render_time(self) -> Optional[float]:
        """Alias for render_duration for compatibility.
        
        Returns:
            Duration in seconds, or None if not completed
        """
        return self.render_duration
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize the render job to a dictionary.
        
        Returns:
            Dictionary representation of the render job
        """
        return {
            "job_id": self.job_id,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error_message": self.error_message,
            "output_files": self.output_files,
            "mix_plan": self.mix_plan,
            "output_config": self.output_config.to_dict(),
            "progress": self.progress.to_dict(),
            "render_duration": self.render_duration
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RenderJob':
        """Deserialize a render job from a dictionary.
        
        Args:
            data: Dictionary representation of the render job
            
        Returns:
            RenderJob instance
        """
        from .output import OutputConfig
        from .progress import ProgressTracker
        
        # Create job with basic data
        job = cls.__new__(cls)  # Skip __init__
        job.job_id = data["job_id"]
        job.status = RenderStatus(data["status"])
        job.created_at = datetime.fromisoformat(data["created_at"])
        job.started_at = datetime.fromisoformat(data["started_at"]) if data["started_at"] else None
        job.completed_at = datetime.fromisoformat(data["completed_at"]) if data["completed_at"] else None
        job.error_message = data["error_message"]
        job.output_files = data["output_files"]
        job.mix_plan = data["mix_plan"]
        job.output_config = OutputConfig.from_dict(data["output_config"])
        job.progress = ProgressTracker.from_dict(data["progress"])
        
        return job
