"""Local production launcher. API, UI and periodic worker run independently of Codex."""

import argparse
import contextlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".local" / "runtime"
STATE = RUNTIME / "state.json"
STOP = RUNTIME / "stop.request"
PORT = 8013
URL = f"http://127.0.0.1:{PORT}"


def hidden_options():
    if os.name != "nt":
        return {"start_new_session": True}
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    return {"creationflags": subprocess.CREATE_NO_WINDOW, "startupinfo": startup}


def detached_options():
    options = hidden_options()
    if os.name == "nt":
        # A daily app must not inherit the calling terminal's disposable process job.
        # The OS permits breakaway only when that parent job explicitly allows it.
        options["creationflags"] = (
            subprocess.DETACHED_PROCESS
            | subprocess.CREATE_NEW_PROCESS_GROUP
            | subprocess.CREATE_BREAKAWAY_FROM_JOB
        )
    return options


def read_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_state(phase, **extra):
    temporary = RUNTIME / "state.tmp"
    temporary.write_text(
        json.dumps(
            {
                "application": "jobhunter-ai",
                "phase": phase,
                "supervisor_pid": os.getpid(),
                "heartbeat": time.time(),
                "url": URL,
                **extra,
            }
        ),
        encoding="utf-8",
    )
    temporary.replace(STATE)


def healthy():
    try:
        with urlopen(URL + "/operations/identity", timeout=2) as response:
            return json.load(response).get("application") == "jobhunter-ai"
    except (OSError, URLError, ValueError):
        return False


def database_healthy():
    try:
        with urlopen(URL + "/health/db", timeout=4) as response:
            return json.load(response).get("database") == "ok"
    except (OSError, URLError, ValueError):
        return False


@contextlib.contextmanager
def instance_lock():
    RUNTIME.mkdir(parents=True, exist_ok=True)
    with (RUNTIME / "instance.lock").open("a+b") as handle:
        handle.seek(0)
        handle.write(b"0")
        handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def docker_path():
    found = shutil.which("docker")
    if not found and os.name == "nt":
        candidate = Path(os.environ["LOCALAPPDATA"]) / (
            "Programs/DockerDesktop/resources/bin/docker.exe"
        )
        if candidate.is_file():
            found = str(candidate)
    if not found:
        raise RuntimeError("Docker Desktop no está instalado o no se encuentra su CLI.")
    return found


def ensure_docker(log, *, report_progress=True):
    docker = docker_path()

    def available():
        try:
            return (
                subprocess.run(
                    [docker, "info", "--format", "{{.ServerVersion}}"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                    check=False,
                    **hidden_options(),
                ).returncode
                == 0
            )
        except (OSError, subprocess.TimeoutExpired):
            return False

    if not available() and os.name == "nt":
        desktop = Path(docker).parents[2] / "Docker Desktop.exe"
        if desktop.is_file():
            subprocess.Popen(
                [str(desktop)], stdout=log, stderr=log, **detached_options()
            )
    deadline = time.monotonic() + 120
    while not available():
        if STOP.exists() or time.monotonic() > deadline:
            raise RuntimeError("Iniciá Docker Desktop y volvé a abrir JobHunter.")
        if report_progress:
            write_state("starting", step="docker")
        time.sleep(2)
    return docker


def run_setup(command, log, step, *, report_progress=True):
    process = subprocess.Popen(
        command, cwd=ROOT, stdout=log, stderr=log, **hidden_options()
    )
    deadline = time.monotonic() + 180
    while process.poll() is None:
        if report_progress:
            write_state("starting", step=step)
        if STOP.exists() or time.monotonic() > deadline:
            process.terminate()
            process.wait(timeout=10)
            raise RuntimeError(f"Inicio interrumpido en {step}; revisá el log local.")
        time.sleep(0.5)
    if process.returncode:
        raise RuntimeError(f"Falló {step}; revisá .local/runtime/launcher.log.")


def stop_child(process):
    if process and process.poll() is None:
        if os.name == "nt":
            # The Windows venv redirector spawns a second Python process. Kill only
            # this still-owned Popen process and its descendants, never a port owner.
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=15,
                check=False,
                **hidden_options(),
            )
            process.wait(timeout=5)
            return
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def contain_children():
    """An OS job releases our Python descendants even if the supervisor crashes."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    class Limits(ctypes.Structure):
        _fields_ = [
            ("process_time", ctypes.c_int64),
            ("job_time", ctypes.c_int64),
            ("flags", wintypes.DWORD),
            ("min_working_set", ctypes.c_size_t),
            ("max_working_set", ctypes.c_size_t),
            ("active_limit", wintypes.DWORD),
            ("affinity", ctypes.c_size_t),
            ("priority", wintypes.DWORD),
            ("scheduling", wintypes.DWORD),
        ]

    class ExtendedLimits(ctypes.Structure):
        _fields_ = [
            ("basic", Limits),
            ("io", ctypes.c_uint64 * 6),
            ("process_memory", ctypes.c_size_t),
            ("job_memory", ctypes.c_size_t),
            ("peak_process_memory", ctypes.c_size_t),
            ("peak_job_memory", ctypes.c_size_t),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.CreateJobObjectW(None, None)
    if not handle:
        raise RuntimeError("No se pudo crear el grupo de procesos local.")
    limits = ExtendedLimits()
    limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not kernel.SetInformationJobObject(
        handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)
    ):
        kernel.CloseHandle(handle)
        raise RuntimeError("No se pudo configurar el cierre de procesos propios.")
    return kernel, handle


def contain_process(job, process):
    if job and not job[0].AssignProcessToJobObject(job[1], int(process._handle)):
        raise RuntimeError("No se pudo contener un proceso propio de JobHunter.")


def serve():
    # The OS releases this lock on process exit. Never identify/kill unrelated processes.
    with instance_lock():
        STOP.unlink(missing_ok=True)
        api = worker = job = None
        with (RUNTIME / "launcher.log").open("ab") as log:
            try:
                write_state("starting", step="checks")
                if not (ROOT / "frontend/dist/index.html").is_file():
                    raise RuntimeError(
                        "Falta el build: ejecutá npm --prefix frontend run build."
                    )
                with socket.socket() as probe:
                    try:
                        probe.bind(("127.0.0.1", PORT))
                    except OSError:
                        raise RuntimeError(
                            f"El puerto {PORT} está ocupado por otra instancia."
                        ) from None
                docker = ensure_docker(log)
                run_setup(
                    [docker, "compose", "up", "-d", "--wait", "db"], log, "postgresql"
                )
                run_setup(
                    [
                        sys.executable,
                        "-m",
                        "alembic",
                        "-c",
                        "backend/alembic.ini",
                        "upgrade",
                        "head",
                    ],
                    log,
                    "migrations",
                )
                job = contain_children()
                env = {
                    **os.environ,
                    "PYTHONPATH": str(ROOT / "backend"),
                    "SERVE_FRONTEND": "true",
                    "CORS_ORIGINS": json.dumps([URL, f"http://localhost:{PORT}"]),
                }
                api = subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "uvicorn",
                        "app.main:app",
                        "--host",
                        "127.0.0.1",
                        "--port",
                        str(PORT),
                    ],
                    cwd=ROOT,
                    env=env,
                    stdout=log,
                    stderr=log,
                    **hidden_options(),
                )
                contain_process(job, api)
                deadline = time.monotonic() + 30
                while not healthy():
                    if (
                        api.poll() is not None
                        or time.monotonic() > deadline
                        or STOP.exists()
                    ):
                        raise RuntimeError("La API no respondió; revisá el log local.")
                    write_state("starting", step="api")
                    time.sleep(0.5)
                worker = subprocess.Popen(
                    [sys.executable, "-m", "app.worker"],
                    cwd=ROOT,
                    env=env,
                    stdout=log,
                    stderr=log,
                    **hidden_options(),
                )
                contain_process(job, worker)
                while not STOP.exists():
                    if api.poll() is not None or worker.poll() is not None:
                        raise RuntimeError(
                            "Un proceso terminó; volvé a iniciar JobHunter."
                        )
                    write_state("running", api_pid=api.pid, worker_pid=worker.pid)
                    time.sleep(2)
            except Exception as error:
                write_state(
                    "error",
                    message=str(error)
                    if isinstance(error, RuntimeError)
                    else "Error de inicio; revisá el log local.",
                )
                raise
            finally:
                stop_child(worker)
                stop_child(api)
                if STOP.exists():
                    write_state("stopped")
                    STOP.unlink(missing_ok=True)
                if job:
                    job[0].CloseHandle(job[1])


def start(open_browser=False, *, recover_lost_instance=True):
    RUNTIME.mkdir(parents=True, exist_ok=True)
    state = read_state()
    if not (
        state.get("phase") == "running"
        and time.time() - state.get("heartbeat", 0) < 15
        and healthy()
    ):
        started = time.time()
        with (RUNTIME / "launcher.log").open("ab") as log:
            subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "serve"],
                cwd=ROOT,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                **detached_options(),
            )
        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            time.sleep(0.5)
            state = read_state()
            if state.get("phase") == "running" and healthy():
                break
            if state.get("phase") == "error" and state.get("heartbeat", 0) >= started:
                raise RuntimeError(state["message"])
        else:
            raise RuntimeError("El inicio no terminó. Consultá Estado JobHunter.cmd.")
    if not database_healthy():
        # The API/worker may have survived a Docker Desktop restart. Repair only
        # their dependency; keep their process lock, IDs and heartbeat unchanged.
        with (RUNTIME / "launcher.log").open("ab") as log:
            docker = ensure_docker(log, report_progress=False)
            run_setup(
                [docker, "compose", "up", "-d", "--wait", "db"],
                log,
                "postgresql",
                report_progress=False,
            )
        if (
            not healthy()
            and recover_lost_instance
            and read_state().get("phase") == "running"
        ):
            # A host update can finish removing its old processes during Docker warmup.
            # Retry once; the OS instance lock still prevents a second live supervisor.
            return start(open_browser, recover_lost_instance=False)
        if not database_healthy():
            raise RuntimeError(
                "PostgreSQL todavía no responde; revisá el estado y el log local."
            )
    print(
        f"JobHunter activo: {URL} · API {state.get('api_pid')} · worker {state.get('worker_pid')}"
    )
    if open_browser:
        webbrowser.open(URL)


def autostart(enabled):
    if os.name != "nt":
        raise RuntimeError(
            "El autoarranque de usuario solo está disponible en Windows."
        )
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
        if enabled:
            pythonw = Path(sys.executable).with_name("pythonw.exe")
            command = subprocess.list2cmdline(
                [str(pythonw), str(Path(__file__).resolve()), "serve"]
            )
            winreg.SetValueEx(key, "JobHunterAI", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "JobHunterAI")
            except FileNotFoundError:
                pass
    print("Autoarranque de usuario " + ("habilitado" if enabled else "deshabilitado"))


def autostart_enabled():
    if os.name != "nt":
        return False
    import winreg

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"
        ) as key:
            value, _ = winreg.QueryValueEx(key, "JobHunterAI")
        return str(Path(__file__).resolve()) in value and "serve" in value
    except OSError:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=[
            "start",
            "serve",
            "stop",
            "status",
            "enable-autostart",
            "disable-autostart",
        ],
    )
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    try:
        if args.action == "serve":
            serve()
        elif args.action == "start":
            start(args.open)
        elif args.action == "stop":
            RUNTIME.mkdir(parents=True, exist_ok=True)
            STOP.touch()
            deadline = time.monotonic() + 25
            while time.monotonic() < deadline:
                state = read_state()
                if (
                    state.get("phase") in {"stopped", "error"}
                    or time.time() - state.get("heartbeat", 0) > 15
                ):
                    break
                time.sleep(0.5)
            if healthy():
                raise RuntimeError(
                    "El cierre sigue pendiente; revisá el estado antes de reiniciar."
                )
            print("JobHunter detenido. PostgreSQL y sus datos se conservan.")
        elif args.action == "status":
            state = read_state()
            state["autostart_enabled"] = autostart_enabled()
            state["api_healthy"] = healthy()
            state["database_healthy"] = database_healthy()
            state["heartbeat_fresh"] = time.time() - state.get("heartbeat", 0) < 15
            print(json.dumps(state, indent=2, ensure_ascii=False))
        else:
            autostart(args.action == "enable-autostart")
    except (RuntimeError, OSError) as error:
        if args.action != "serve":
            print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
