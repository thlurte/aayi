"""Factory for building the configured CommandRunner transport."""

from __future__ import annotations

from aayi.config.models import ServerConfig
from aayi.ssh.runner import SSHFleetRunner
from aayi.transports.azure import AzureRunCommandRunner
from aayi.transports.base import CommandRunner
from aayi.transports.gcloud import GCloudRunCommandRunner


def create_runner(servers: ServerConfig) -> CommandRunner:
    """Instantiate the transport runner configured in ``servers.transport``."""
    transport = servers.transport.lower().strip()
    if transport == "ssh":
        return SSHFleetRunner(
            default_user=servers.user,
            default_port=servers.ssh_port,
            default_key=servers.ssh_key,
            default_keys=servers.ssh_keys,
            password=servers.ssh_password,
            passphrase=servers.passphrase,
        )
    if transport == "azure":
        if not servers.azure_resource_group:
            raise ValueError("servers.azure_resource_group is required when transport='azure'.")
        return AzureRunCommandRunner(
            resource_group=servers.azure_resource_group,
            subscription=servers.azure_subscription,
        )
    if transport == "gcloud":
        if not servers.gcp_zone:
            raise ValueError("servers.gcp_zone is required when transport='gcloud'.")
        return GCloudRunCommandRunner(
            zone=servers.gcp_zone,
            project=servers.gcp_project,
            tunnel_through_iap=servers.gcp_tunnel_through_iap,
        )
    raise ValueError(f"Unsupported transport '{servers.transport}'. Expected 'ssh', 'azure', or 'gcloud'.")
