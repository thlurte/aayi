"""Base transport protocol and payload encoding helpers."""

from __future__ import annotations

import base64
from typing import List, Optional, Protocol, Sequence, runtime_checkable

from aayi.ssh.runner import SSHResult

DEFAULT_MAX_INLINE_BYTES = 180_000


@runtime_checkable
class CommandRunner(Protocol):
    """Protocol implemented by SSH and cloud CLI command transports."""

    def get_host_color(self, host: str) -> str:
        """Return a Rich color name for formatting output from ``host``."""
        ...

    async def run_on_host(
        self,
        host: str,
        command: str,
        user: Optional[str] = None,
        port: Optional[int] = None,
        key: Optional[str] = None,
        check: bool = False,
        echo: bool = True,
    ) -> SSHResult:
        """Execute a single shell command on ``host``."""
        ...

    async def run_on_hosts(
        self,
        hosts: Sequence[str],
        command: str,
        user: Optional[str] = None,
        port: Optional[int] = None,
        key: Optional[str] = None,
        check: bool = False,
        echo: bool = True,
    ) -> List[SSHResult]:
        """Execute a shell command concurrently across ``hosts``."""
        ...

    async def stream_logs(
        self,
        hosts: Sequence[str],
        command: str,
        user: Optional[str] = None,
        port: Optional[int] = None,
        key: Optional[str] = None,
    ) -> None:
        """Stream or fetch log output from ``hosts``."""
        ...


def encode_payload_b64(data: bytes, max_bytes: int = DEFAULT_MAX_INLINE_BYTES) -> str:
    """Base64-encode a small binary payload (e.g., tar archive) for inline execution.

    Raises ``ValueError`` if the encoded payload exceeds ``max_bytes``.
    """
    encoded = base64.b64encode(data).decode("ascii")
    if len(encoded) > max_bytes:
        raise ValueError(
            f"Encoded payload is {len(encoded)} bytes, exceeding inline limit of {max_bytes} bytes. "
            "Upload the archive to object storage (GCS/Blob/S3) and fetch via signed URL instead."
        )
    return encoded
