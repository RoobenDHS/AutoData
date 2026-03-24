"""Publishers registry re-export."""
from autodata.publishers.base import PublisherRegistry, register_publisher

__all__ = ["PublisherRegistry", "register_publisher"]
