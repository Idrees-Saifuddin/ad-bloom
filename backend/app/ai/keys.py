"""Several credentials per provider: GEMINI_API_KEY, GEMINI_API_KEY_2, GEMINI_API_KEY_3, ...

When one runs out of quota it is rested for a while and the next one is used.
"""
import logging
import os
import time
from typing import Any, Callable, Dict, List, Tuple

logger = logging.getLogger(__name__)

MAX_KEYS = 20
DEFAULT_COOLDOWN = 300.0
_resting: Dict[Tuple[str, Tuple[str, ...]], float] = {}


def credentials(*names: str) -> List[Tuple[str, ...]]:
    """Every complete credential set in the environment, in the order to try them.

    Names that belong together share a suffix, e.g. CLOUDFLARE_API_TOKEN_2 goes
    with CLOUDFLARE_ACCOUNT_ID_2. Incomplete and repeated sets are skipped.
    """
    found: List[Tuple[str, ...]] = []
    for number in range(1, MAX_KEYS + 1):
        suffix = "" if number == 1 else f"_{number}"
        values = tuple(os.getenv(name + suffix, "").strip() for name in names)
        if all(values) and values not in found:
            found.append(values)
    return found


def post_with_keys(kind: str, creds: List[Tuple[str, ...]], send: Callable[..., Any]) -> Any:
    """Call send(*credential) until one has quota left, and return its response.

    Returns the last refused response when every credential is used up, or None
    when there is no credential to try. Other errors are returned straight away,
    because another key would not fix them.
    """
    response = None
    ready = [cred for cred in creds if _resting.get((kind, cred), 0) <= time.time()]
    for cred in ready:
        response = send(*cred)
        if response.status_code not in (401, 402, 403, 429):
            return response
        try:
            wait = float(response.headers.get("retry-after"))
        except (TypeError, ValueError):
            wait = DEFAULT_COOLDOWN
        _resting[(kind, cred)] = time.time() + wait
        logger.warning(
            "%s key %d of %d refused (HTTP %s); trying the next one",
            kind, creds.index(cred) + 1, len(creds), response.status_code,
        )
    return response
