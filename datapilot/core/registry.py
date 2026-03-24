"""
Unified Registry Module
----------------------
A centralized, generic registry for all datapilot extension points.
Replaces fragmented registries in connectors, processors, and templates.
"""

from __future__ import annotations
import functools
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar, Generic

T = TypeVar("T")

class Registry(Generic[T]):
    """Generic registry for storing and retrieving components by name."""

    def __init__(self, name: str):
        self.name = name
        self._registry: Dict[str, T] = {}

    def register(self, name: str, item: T) -> None:
        """Register an item under a specific name."""
        self._registry[name.lower()] = item

    def get(self, name: str) -> Optional[T]:
        """Retrieve an item by name."""
        return self._registry.get(name.lower())

    def list(self) -> List[str]:
        """List all registered names."""
        return sorted(self._registry.keys())

    def all(self) -> Dict[str, T]:
        """Return the complete registry."""
        return dict(self._registry)


@dataclass
class PipelineTemplate:
    """A pre-configured sequence of steps."""
    name: str
    description: str
    steps: List[Any] = field(default_factory=list)

# Global instances for core components
ConnectorRegistry = Registry[Type[Any]]("Connectors")
PublisherRegistry = Registry[Type[Any]]("Publishers")
StepRegistry      = Registry[Callable]("Steps")
TemplateRegistry  = Registry[PipelineTemplate]("Templates")


def register_connector(name: str):
    """Decorator to register a connector."""
    def decorator(cls: Type[Any]) -> Type[Any]:
        ConnectorRegistry.register(name, cls)
        return cls
    return decorator

def register_publisher(name: str):
    """Decorator to register a publisher."""
    def decorator(cls: Type[Any]) -> Type[Any]:
        PublisherRegistry.register(name, cls)
        return cls
    return decorator

def register_step(name: str):
    """Decorator to register a processing step."""
    def decorator(fn: Callable) -> Callable:
        StepRegistry.register(name, fn)
        return fn
    return decorator

def register_template(name: str, description: Optional[str] = None):
    """Decorator to register a pipeline template."""
    def decorator(fn: Callable[..., List[Any]]) -> Callable:
        steps = fn()
        tpl = PipelineTemplate(
            name=name,
            description=description or fn.__doc__ or "No description",
            steps=steps
        )
        TemplateRegistry.register(name, tpl)
        return fn
    return decorator

