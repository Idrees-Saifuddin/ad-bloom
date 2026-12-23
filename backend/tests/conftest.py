import os
import re

import pytest

_CREDENTIAL = re.compile(r"(_API_KEY|_API_TOKEN|_ACCOUNT_ID)(_\d+)?$")


@pytest.fixture(autouse=True)
def no_real_credentials(monkeypatch):
    """A developer's .env is loaded on import; keep real keys out of every test."""
    for name in list(os.environ):
        if _CREDENTIAL.search(name):
            monkeypatch.delenv(name)
