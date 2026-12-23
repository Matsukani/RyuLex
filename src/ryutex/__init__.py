"""Native dictionary publication from verified NRDB snapshots."""
from importlib.metadata import PackageNotFoundError, version

try:
	__version__ = version("ryutex")
except PackageNotFoundError:
	__version__ = "uninstalled"

from .build import build
