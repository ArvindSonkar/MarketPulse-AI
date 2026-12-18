"""Keep configuration and network effects independent of the developer machine."""

import os
import socket

import pytest

from marketpulse_api.config import Settings


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    names = {name.upper() for name in Settings.model_fields} | {"MARKETPULSE_ENV_FILE"}
    for key in list(os.environ):
        if key.upper() in names:
            monkeypatch.delenv(key)


@pytest.fixture(autouse=True)
def no_external_network(monkeypatch: pytest.MonkeyPatch) -> None:
    # Windows asyncio uses a loopback socketpair internally; permit only loopback.
    original_connect = socket.socket.connect
    original_resolve = socket.getaddrinfo

    def connect(sock, address):
        if isinstance(address, tuple) and address[0] not in {"127.0.0.1", "::1"}:
            raise AssertionError("External network access is forbidden in backend tests")
        return original_connect(sock, address)

    def resolve(host, *args, **kwargs):
        if host not in {None, "localhost", "127.0.0.1", "::1", b"localhost"}:
            raise AssertionError("External DNS access is forbidden in backend tests")
        return original_resolve(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket, "getaddrinfo", resolve)
