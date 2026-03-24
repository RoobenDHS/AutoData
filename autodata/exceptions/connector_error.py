from autodata.exceptions.base import AutoDataError

class ConnectorError(AutoDataError):
    """Raised when data source connection or reading fails."""
    pass
