"""Read PlantConnectome secrets from systemd credentials.

Production uses a root-owned credential file mounted by systemd. Falling back
to the environment keeps local development possible without copying secrets
into the repository.
"""

import os
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def _credential_values():
    credentials_dir = os.environ.get("CREDENTIALS_DIRECTORY")
    if not credentials_dir:
        return {}

    credential = Path(credentials_dir) / "plantconnectome.env"
    try:
        lines = credential.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}

    values = {}
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def get_secret(name):
    """Return a protected production credential or a local-development value."""
    return _credential_values().get(name) or os.environ.get(name)
