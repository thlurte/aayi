"""Tests for pluggable command execution transports."""

import base64
import json

import pytest

from aayi.ssh.runner import SSHFleetRunner
from aayi.transports import (
    AzureRunCommandRunner,
    CommandRunner,
    GCloudRunCommandRunner,
    encode_payload_b64,
)


def test_runners_satisfy_command_runner_protocol():
    assert isinstance(SSHFleetRunner(), CommandRunner)
    assert isinstance(AzureRunCommandRunner(resource_group="rg-app"), CommandRunner)
    assert isinstance(GCloudRunCommandRunner(zone="us-central1-a"), CommandRunner)


def test_azure_build_cli_args_and_parse_output():
    runner = AzureRunCommandRunner(resource_group="rg-prod", subscription="sub-123")
    args = runner.build_cli_args("web-vm-1", "echo hello")
    assert args == [
        "az",
        "vm",
        "run-command",
        "invoke",
        "--resource-group",
        "rg-prod",
        "--name",
        "web-vm-1",
        "--command-id",
        "RunShellScript",
        "--scripts",
        "echo hello",
        "--output",
        "json",
        "--subscription",
        "sub-123",
    ]

    raw = json.dumps({"value": [{"message": "Enable succeeded:\n[stdout]\nhello\n"}]})
    stdout, stderr = runner.parse_output(raw)
    assert "hello" in stdout
    assert stderr == ""


def test_gcloud_build_cli_args():
    runner = GCloudRunCommandRunner(zone="us-central1-a", project="my-proj")
    args = runner.build_cli_args("web-vm-1", "docker ps")
    assert args == [
        "gcloud",
        "compute",
        "ssh",
        "web-vm-1",
        "--zone",
        "us-central1-a",
        "--project",
        "my-proj",
        "--tunnel-through-iap",
        "--command",
        "docker ps",
    ]


def test_encode_payload_b64_and_size_limit():
    raw = b"hello tar world"
    encoded = encode_payload_b64(raw, max_bytes=100)
    assert base64.b64decode(encoded) == raw

    with pytest.raises(ValueError, match="exceeding inline limit"):
        encode_payload_b64(b"x" * 100, max_bytes=20)
