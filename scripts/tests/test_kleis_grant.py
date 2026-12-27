"""Offline-Tests für die Panel-Anmeldung über Kleis.
Aufruf: python -m pytest scripts/tests/test_kleis_grant.py"""
import hashlib
import hmac
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.auth.kleis_grant import valid_grant  # noqa: E402

KEY = "ab" * 32


def make(app="pallas", seconds=60, key=KEY):
    body = f"v1.{int(time.time()) + seconds}.0011223344556677"
    mac = hmac.new(bytes.fromhex(key), f"kleis-grant:{app}:{body}".encode(), hashlib.sha256)
    return f"{body}.{mac.hexdigest()}"


@pytest.fixture
def key_file(tmp_path):
    file = tmp_path / "grant.key"
    file.write_text(KEY)
    return file


def test_valid_grant(key_file):
    assert valid_grant(make(), "pallas", key_file)


@pytest.mark.parametrize("grant", [
    make("nous"), make(seconds=-5), make(seconds=9999), make(key="cd" * 32),
    None, "", "v1.x.y", "....", "ä" * 10,
])
def test_bad_grants_are_refused(key_file, grant):
    assert not valid_grant(grant, "pallas", key_file)


def test_missing_or_short_key_is_refused(key_file):
    key_file.write_text("ab")
    assert not valid_grant(make(key="ab"), "pallas", key_file)
    key_file.unlink()
    assert not valid_grant(make(), "pallas", key_file)
