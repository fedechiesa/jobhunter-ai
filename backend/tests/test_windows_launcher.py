import importlib.util
from pathlib import Path
from unittest.mock import Mock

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


def test_start_recovers_database_without_duplicating_or_replacing_live_instance(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(launcher, "RUNTIME", tmp_path)
    monkeypatch.setattr(launcher, "STATE", tmp_path / "state.json")
    launcher.write_state("running", api_pid=123, worker_pid=456)
    previous = launcher.read_state()
    monkeypatch.setattr(launcher, "healthy", lambda: True)
    monkeypatch.setattr(launcher, "database_healthy", Mock(side_effect=[False, True]))
    docker = Mock(return_value="docker")
    setup = Mock()
    spawn = Mock(side_effect=AssertionError("Must retain the existing API and worker"))
    monkeypatch.setattr(launcher, "ensure_docker", docker)
    monkeypatch.setattr(launcher, "run_setup", setup)
    monkeypatch.setattr(launcher.subprocess, "Popen", spawn)
    launcher.start()
    docker.assert_called_once()
    assert docker.call_args.kwargs == {"report_progress": False}
    assert setup.call_args.args[0] == ["docker", "compose", "up", "-d", "--wait", "db"]
    assert setup.call_args.kwargs == {"report_progress": False}
    assert launcher.read_state() == previous
    spawn.assert_not_called()


def test_start_recovers_once_if_old_instance_disappears_during_database_repair(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(launcher, "RUNTIME", tmp_path)
    monkeypatch.setattr(launcher, "STATE", tmp_path / "state.json")
    launcher.write_state("running", api_pid=123, worker_pid=456)
    monkeypatch.setattr(launcher, "healthy", Mock(side_effect=[True, False, False, True]))
    monkeypatch.setattr(launcher, "database_healthy", Mock(side_effect=[False, True]))
    monkeypatch.setattr(launcher, "ensure_docker", Mock(return_value="docker"))
    monkeypatch.setattr(launcher, "run_setup", Mock())
    monkeypatch.setattr(launcher.time, "sleep", lambda _: None)

    def spawn_once(*_args, **_kwargs):
        launcher.write_state("running", api_pid=789, worker_pid=999)

    spawn = Mock(side_effect=spawn_once)
    monkeypatch.setattr(launcher.subprocess, "Popen", spawn)
    launcher.start()
    spawn.assert_called_once()
    assert launcher.read_state()["api_pid"] == 789
