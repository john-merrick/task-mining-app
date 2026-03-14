from __future__ import annotations

import os
import signal
import subprocess
import sys

from fastapi import APIRouter

from taskmining.api.schemas import RecorderStatusOut
from taskmining.config import settings

router = APIRouter(prefix="/api/recorder", tags=["recorder"])


def _is_pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


def _get_recorder_status() -> RecorderStatusOut:
    pid_path = settings.resolved_pid_file
    if not pid_path.exists():
        return RecorderStatusOut(running=False)

    try:
        pid = int(pid_path.read_text().strip())
        if _is_pid_alive(pid):
            return RecorderStatusOut(running=True, pid=pid)
        else:
            pid_path.unlink(missing_ok=True)
            return RecorderStatusOut(running=False)
    except (ValueError, OSError):
        return RecorderStatusOut(running=False)


@router.get("/status", response_model=RecorderStatusOut)
def recorder_status():
    return _get_recorder_status()


@router.post("/start", response_model=RecorderStatusOut)
def start_recorder():
    status = _get_recorder_status()
    if status.running:
        return status

    subprocess.Popen(
        [sys.executable, "-m", "taskmining.recorder.daemon"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )

    import time
    time.sleep(1)
    return _get_recorder_status()


@router.post("/stop", response_model=RecorderStatusOut)
def stop_recorder():
    status = _get_recorder_status()
    if not status.running or not status.pid:
        return RecorderStatusOut(running=False)

    try:
        os.kill(status.pid, signal.SIGTERM)
        import time
        time.sleep(1)
    except OSError:
        pass

    return _get_recorder_status()
