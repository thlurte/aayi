"""Google Cloud transport using ``gcloud compute ssh --tunnel-through-iap``."""

from __future__ import annotations

import asyncio
from typing import Dict, List, Optional, Sequence

from rich.console import Console

from aayi.ssh.runner import HOST_COLORS, SSHResult

console = Console()


class GCloudRunCommandRunner:
    """Executes shell commands on GCE VMs via ``gcloud compute ssh`` (IAP-tunneled by default)."""

    def __init__(
        self,
        zone: str,
        project: Optional[str] = None,
        tunnel_through_iap: bool = True,
    ) -> None:
        self.zone = zone
        self.project = project
        self.tunnel_through_iap = tunnel_through_iap
        self._host_color_map: Dict[str, str] = {}

    def get_host_color(self, host: str) -> str:
        if host not in self._host_color_map:
            self._host_color_map[host] = HOST_COLORS[len(self._host_color_map) % len(HOST_COLORS)]
        return self._host_color_map[host]

    def build_cli_args(self, host: str, command: str) -> List[str]:
        """Build the ``gcloud compute ssh`` argument list."""
        args = ["gcloud", "compute", "ssh", host, "--zone", self.zone]
        if self.project:
            args.extend(["--project", self.project])
        if self.tunnel_through_iap:
            args.append("--tunnel-through-iap")
        args.extend(["--command", command])
        return args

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
        color = self.get_host_color(host)
        if echo:
            console.print(f"[{color}][{host}][/{color}] [dim]$ gcloud: {command}[/dim]")

        args = self.build_cli_args(host, command)
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout_bytes, stderr_bytes = await proc.communicate()
        exit_status = proc.returncode or 0
        stdout = stdout_bytes.decode("utf-8", errors="replace")
        stderr = stderr_bytes.decode("utf-8", errors="replace")

        res = SSHResult(
            host=host,
            command=command,
            exit_status=exit_status,
            stdout=stdout,
            stderr=stderr,
        )
        if check and not res.success:
            raise RuntimeError(f"gcloud command failed on {host} with code {exit_status}: {stderr.strip() or stdout.strip()}")
        return res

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
        if not hosts:
            return []
        return await asyncio.gather(
            *[self.run_on_host(h, command, user=user, port=port, key=key, check=check, echo=echo) for h in hosts]
        )

    async def stream_logs(
        self,
        hosts: Sequence[str],
        command: str,
        user: Optional[str] = None,
        port: Optional[int] = None,
        key: Optional[str] = None,
    ) -> None:
        """Fetch log output across hosts via ``gcloud``."""
        await self.run_on_hosts(hosts, command, user=user, port=port, key=key, echo=True)
