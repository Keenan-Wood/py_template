"""Template Project.

A short description of the project.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("template-project")
except PackageNotFoundError:  # pragma: no cover - only when running from an uninstalled tree
    __version__ = "0.0.0"

__all__ = ["__version__"]
