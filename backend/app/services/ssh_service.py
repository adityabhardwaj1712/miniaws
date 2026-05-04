"""
services/ssh_service.py — Paramiko SSH executor for remote command execution.
Decrypts SSH keys stored with Fernet before use.
"""

import asyncio
import io
import logging
from typing import Tuple

import paramiko

from app.core.config import settings

logger = logging.getLogger(__name__)


def _decrypt_ssh_key(encrypted_key: str) -> str:
    """Decrypt a Fernet-encrypted SSH private key."""
    from cryptography.fernet import Fernet
    f = Fernet(settings.FERNET_KEY.encode())
    return f.decrypt(encrypted_key.encode()).decode()


def _run_ssh_command(host: str, port: int, user: str, key_str: str, command: str) -> Tuple[int, str, str]:
    """Execute a command over SSH synchronously (runs in thread pool)."""
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        if key_str:
            key = paramiko.RSAKey.from_private_key(io.StringIO(key_str))
            client.connect(host, port=port, username=user, pkey=key, timeout=30)
        else:
            client.connect(host, port=port, username=user, timeout=30)

        _, stdout, stderr = client.exec_command(command, timeout=120)
        exit_code = stdout.channel.recv_exit_status()
        output = stdout.read().decode("utf-8", errors="replace")[:50000]
        error = stderr.read().decode("utf-8", errors="replace")[:10000]
        return exit_code, output, error
    finally:
        client.close()


async def execute_remote_command(server, command: str) -> Tuple[int, str, str]:
    """
    Execute a command on a remote server via SSH.
    Runs the blocking paramiko call in a thread pool.
    """
    key_str = ""
    if server.ssh_key_encrypted:
        key_str = _decrypt_ssh_key(server.ssh_key_encrypted)

    return await asyncio.to_thread(
        _run_ssh_command,
        server.ip,
        server.port,
        server.ssh_user or "root",
        key_str,
        command,
    )
