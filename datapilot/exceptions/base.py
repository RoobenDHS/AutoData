"""
datapilot Exception Hierarchy
---------------------------
Professional, domain-specific exceptions for better error handling and debugging.
"""

class datapilotError(Exception):
    """Base exception for all datapilot errors."""
    pass

class PipelineError(datapilotError):
    """Raised when a pipeline execution fails."""
    pass

class ConnectorError(datapilotError):
    """Raised when data source connection or reading fails."""
    pass

class ValidationError(datapilotError):
    """Raised when dataset validation fails."""
    pass

class TemplateError(datapilotError):
    """Raised when a template is invalid or missing."""
    pass

class OptimizerError(datapilotError):
    """Raised when the runtime optimizer encounters a failure."""
    pass

