"""Exception classes for AutoMix renderer.

This module defines custom exception classes that follow the error format
specification for consistent error handling and reporting.
"""

from typing import Dict, Any, Optional


class AutoMixError(Exception):
    """Base exception class for AutoMix errors."""
    
    def __init__(self, message: str, error_code: str = "AUTOMIX_000", 
                 context: Optional[Dict[str, Any]] = None):
        """Initialize AutoMix error.
        
        Args:
            message: Human-readable error message
            error_code: Standardized error code
            context: Additional context information
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.context = context or {}


class ValidationError(AutoMixError):
    """Error during validation phase."""
    
    def __init__(self, message: str, error_code: str = "VALIDATION_001", 
                 context: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, context)


class AudioProcessingError(AutoMixError):
    """Error during audio processing phase."""
    
    def __init__(self, message: str, error_code: str = "AUDIO_PROCESSING_001", 
                 context: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, context)


class VideoProcessingError(AutoMixError):
    """Error during video processing phase."""
    
    def __init__(self, message: str, error_code: str = "VIDEO_PROCESSING_001", 
                 context: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, context)


class MetadataError(AutoMixError):
    """Error during metadata generation phase."""
    
    def __init__(self, message: str, error_code: str = "METADATA_001", 
                 context: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, context)


class SystemError(AutoMixError):
    """System-level error (disk space, memory, etc.)."""
    
    def __init__(self, message: str, error_code: str = "SYSTEM_001", 
                 context: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, context)
