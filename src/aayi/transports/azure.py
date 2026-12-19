"""Azure VM Run Command transport (no SSH required)."""

from __future__ import annotations

import asyncio
import json
from typing import Dict, List, Optional, Sequence

from rich.console import Console

from aayi.ssh.runner import HOST_COLORS, SSHResult

console = Console()


class AzureRunCommandRunner:
    """Executes shell commands on Azure VMs via ``az vm run-command invoke``."""

    def __init__(
        self,
        resource_group: str,
        subscription: Optional[str] = None,
    ) -> None:
        self.resource_group = resource_group
        self.subscription = subscription
        self._host_color_map: Dict[str, str] = {}

    def get_host_color(self, host: str) -> str:
        if host not in self._host_color_map:
            self._host_color_map[host] = HOST_COLORS[len(self._host_color_map) % len(HOST_COLORS)]
        return self._host_color_map[host]

    def build_cli_args(self, host: str, command: str) -> List[str]:
        """Build the ``az vm run-command invoke`` argument list."""
        args = [
            "az",
            "vm",
            "run-command",
            "invoke",
            "--resource-group",
            self.resource_group,
            "--name",
            host,
            "--command-id",
            "RunShellScript",
            "--scripts",
            command,
            "--output",
            "json",
        ]
        if self.subscription:
            args.extend(["--subscription", self.subscription])
        return args

    @staticmethod
    def parse_output(raw_json: str) -> tuple[str, str]:
        """Extract stdout/stderr message text from Azure Run Command JSON output."""
        try:
            data = json.loads(raw_json)
            values = data.get("value", [])
            if values and isinstance(values, list):
                message = str(values[0].get("message", ""))
                return message, ""
        except json.JSONDecodeError:
            pass
        return raw_json, ""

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
            console.print(f"[{color}][{host}][/{color}] [dim]$ az run-command: {command}[/dim]")

        args = self.build_cli_args(host, command)
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout_bytes, stderr_bytes = await proc.communicate()
        exit_status = proc.returncode or 0
        raw_stdout = stdout_bytes.decode("utf-8", errors="replace")
        stderr = stderr_bytes.decode("utf-8", errors="replace")
        stdout, parse_err = self.parse_output(raw_stdout) if exit_status == 0 else (raw_stdout, "")
        stderr = stderr or parse_err

        res = SSHResult(
            host=host,
            command=command,
            exit_status=exit_status,
            stdout=stdout,
            stderr=stderr,
        )
        if check and not res.success:
            raise RuntimeError(f"Azure run-command failed on {host} with code {exit_status}: {stderr.strip() or stdout.strip()}")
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
        """Fetch log output once (Azure Run Command does not support live streaming)."""
        await self.run_on_hosts(hosts, command, user=user, port=port, key=key, echo=True)
