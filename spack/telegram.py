from __future__ import annotations

from typing import Any

try:
    import aiogram as _aiogram
    from aiogram import (
        Bot,
        Dispatcher,
        F,
        Router,
        __version__,
        client,
        enums,
        exceptions,
        filters,
        fsm,
        methods,
        types,
        utils,
        webhook,
    )
except ImportError:
    _aiogram = None  # type: ignore[assignment]
    Bot = None  # type: ignore[assignment]
    Dispatcher = None  # type: ignore[assignment]
    Router = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]
    F = None  # type: ignore[assignment]
    filters = None  # type: ignore[assignment]
    enums = None  # type: ignore[assignment]
    exceptions = None  # type: ignore[assignment]
    fsm = None  # type: ignore[assignment]
    utils = None  # type: ignore[assignment]
    client = None  # type: ignore[assignment]
    methods = None  # type: ignore[assignment]
    webhook = None  # type: ignore[assignment]
    __version__ = ""

__all__ = [
    "Bot",
    "Dispatcher",
    "Router",
    "types",
    "F",
    "filters",
    "enums",
    "exceptions",
    "fsm",
    "utils",
    "client",
    "methods",
    "webhook",
    "__version__",
]


def __getattr__(name: str) -> Any:
    if _aiogram is not None and hasattr(_aiogram, name):
        return getattr(_aiogram, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
