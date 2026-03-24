"""
AutoData Exception Hierarchy
---------------------------
Professional, domain-specific exceptions for better error handling and debugging.
"""

class AutoDataError(Exception):
    """Base exception for all AutoData errors."""
    pass

class PipelineError(AutoDataError):
    """Raised when a pipeline execution fails."""
    pass

class ConnectorError(AutoDataError):
    """Raised when data source connection or reading fails."""
    pass

class ValidationError(AutoDataError):
    """Raised when dataset validation fails."""
    pass

class TemplateError(AutoDataError):
    """Raised when a template is invalid or missing."""
    pass

class OptimizerError(AutoDataError):
    """Raised when the runtime optimizer encounters a failure."""
    pass
