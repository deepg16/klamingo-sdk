"""Official thin Python SDK for the Klamingo API."""

from klamingo.client import (
    DEFAULT_BASE_URL,
    DEFAULT_TIMEOUT,
    SDK_VERSION,
    AlignmentMode,
    AsyncKlamingoClient,
    KlamingoClient,
    TimeMode,
)
from klamingo.exceptions import KlamingoAPIError
from klamingo.webhooks import verify_klamingo_signature

__version__ = SDK_VERSION

__all__ = [
    "DEFAULT_BASE_URL",
    "DEFAULT_TIMEOUT",
    "AlignmentMode",
    "AsyncKlamingoClient",
    "KlamingoAPIError",
    "KlamingoClient",
    "TimeMode",
    "__version__",
    "verify_klamingo_signature",
]
