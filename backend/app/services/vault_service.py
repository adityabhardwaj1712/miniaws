"""
services/vault_service.py — Fernet-based secrets encryption and decryption.
Never logs or returns raw secret values.
"""

import logging

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings

logger = logging.getLogger(__name__)


def _get_fernet() -> Fernet:
    """Get Fernet instance from FERNET_KEY env var."""
    key = settings.FERNET_KEY
    if not key:
        raise ValueError("FERNET_KEY not configured in environment")
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a plaintext secret value using Fernet symmetric encryption."""
    f = _get_fernet()
    return f.encrypt(plaintext.encode()).decode()


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt a Fernet-encrypted secret value."""
    f = _get_fernet()
    try:
        return f.decrypt(ciphertext.encode()).decode()
    except InvalidToken:
        raise ValueError("Failed to decrypt secret — invalid key or corrupted data")


def rotate_secrets_key(old_key: str, new_key: str, ciphertext: str) -> str:
    """Re-encrypt a secret from old key to new key."""
    old_fernet = Fernet(old_key.encode())
    new_fernet = Fernet(new_key.encode())
    plaintext = old_fernet.decrypt(ciphertext.encode())
    return new_fernet.encrypt(plaintext).decode()


def resolve_secret_references(script_content: str, secrets_dict: dict) -> dict:
    """
    Resolve {{secret:KEY_NAME}} references in script content.
    Returns a dict of env vars to inject (secrets are NEVER embedded in script text).
    """
    import re
    env_vars = {}
    pattern = r"\{\{secret:(\w+)\}\}"
    matches = re.findall(pattern, script_content)
    for key_name in matches:
        if key_name in secrets_dict:
            env_vars[key_name] = secrets_dict[key_name]
        else:
            logger.warning("Secret reference '%s' not found in vault", key_name)
    return env_vars
