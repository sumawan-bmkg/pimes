"""
Plugin — abstract base for all LAWS plugins.

All plugins implement Plugin ABC.  Registry accepts Plugin instances only.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from enum import auto, Enum


class PluginType(Enum):
    VALIDATOR = auto()
    PREDICTION_VALIDATOR = auto()
    DECISION_RULE = auto()
    FUSION_STRATEGY = auto()
    RENDERER = auto()
    SCIENTIFIC_PROCESSOR = auto()
    NOTIFICATION = auto()
    PERSISTENCE = auto()
    METRICS = auto()
    STAGE = auto()


class Plugin(ABC):
    """Base contract for all plugins.  Lifecycle: initialize → shutdown."""

    @property
    @abstractmethod
    def plugin_type(self) -> PluginType:
        ...

    @property
    @abstractmethod
    def plugin_name(self) -> str:
        ...

    @property
    @abstractmethod
    def plugin_version(self) -> str:
        ...

    @property
    @abstractmethod
    def priority(self) -> int:
        """Lower = executed earlier."""
        ...

    def initialize(self) -> None:
        """Override for per-plugin init.  Called once during kernel startup."""

    def shutdown(self) -> None:
        """Override for per-plugin cleanup.  Called once during kernel shutdown."""
