"""CelestScope Backend."""

import importlib.metadata

__version__: str | None
try:
    __version__ = importlib.metadata.version("celestscope_backend")
except importlib.metadata.PackageNotFoundError:
    __version__ = None
