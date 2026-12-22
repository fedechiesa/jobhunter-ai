import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("windows_app", ROOT / "scripts/windows_app.py")
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def test_launcher_instance_lock_prevents_duplicate_processes(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher, "RUNTIME", tmp_path)
    with launcher.instance_lock(), pytest.raises(OSError), launcher.instance_lock():
        pass
    # A stopped/crashed process releases the OS lock; no stale PID blocks restart.
    with launcher.instance_lock():
        pass


def test_launcher_state_is_atomic_and_contains_no_configuration(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher, "RUNTIME", tmp_path)
    monkeypatch.setattr(launcher, "STATE", tmp_path / "state.json")
    launcher.write_state("running", api_pid=123, worker_pid=456)
    state = launcher.read_state()
    assert state["phase"] == "running" and state["worker_pid"] == 456
    assert "DATABASE_URL" not in launcher.STATE.read_text()
    assert not (tmp_path / "state.tmp").exists()
