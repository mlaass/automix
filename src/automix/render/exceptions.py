"""Exception classes for AutoMix renderer.

This module defines custom exceptions used throughout the rendering process
to provide clear error handling and debugging information.
"""


class RenderError(Exception):
    """Base exception for all rendering errors."""
    
    def __init__(self, message: str, error_code: str = "RENDER_000", context: dict = None):
        """Initialize render error.
        
        Args:
            message: Human-readable error message
            error_code: Standardized error code for programmatic handling
            context: Additional context data for debugging
        """
        super().__init__(message)
        self.error_code = error_code
        self.context = context or {}


class ValidationError(RenderError):
    """Raised when input validation fails."""
    
    def __init__(self, message: str, error_code: str = "VALIDATION_001", context: dict = None):
        super().__init__(message, error_code, context)


class AudioProcessingError(RenderError):
    """Raised when audio processing operations fail."""
    
    def __init__(self, message: str, error_code: str = "AUDIO_PROCESSING_001", context: dict = None):
        super().__init__(message, error_code, context)


class VideoProcessingError(RenderError):
    """Raised when video processing operations fail."""
    
    def __init__(self, message: str, error_code: str = "VIDEO_PROCESSING_001", context: dict = None):
        super().__init__(message, error_code, context)


class MetadataError(RenderError):
    """Raised when metadata generation fails."""
    
    def __init__(self, message: str, error_code: str = "METADATA_001", context: dict = None):
        super().__init__(message, error_code, context)


class SystemError(RenderError):
    """Raised when system resource errors occur."""
    
    def __init__(self, message: str, error_code: str = "SYSTEM_001", context: dict = None):
        super().__init__(message, error_code, context)
