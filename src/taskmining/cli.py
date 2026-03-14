from __future__ import annotations

import logging
import os
import signal
import time
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer(name="taskmining", help="Local, privacy-first task mining application")
console = Console()

record_app = typer.Typer(help="Control the desktop activity recorder")
app.add_typer(record_app, name="record")


@app.command()
def init_db():
    """Initialise the database (create tables if they don't exist)."""
    from taskmining.db.engine import init_db as _init_db
    _init_db()
    console.print("[green]Database initialised[/green]")


@record_app.command("start")
def record_start(background: bool = typer.Option(True, help="Run in background")):
    """Start the desktop activity recorder."""
    from taskmining.config import settings

    pid_path = settings.resolved_pid_file
    if pid_path.exists():
        try:
            pid = int(pid_path.read_text().strip())
            os.kill(pid, 0)
            console.print(f"[yellow]Recorder already running (PID {pid})[/yellow]")
            return
        except (OSError, ValueError):
            pid_path.unlink(missing_ok=True)

    if background:
        import subprocess
        import sys
        proc = subprocess.Popen(
            [sys.executable, "-m", "taskmining.recorder.daemon"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        time.sleep(1)
        if pid_path.exists():
            pid = int(pid_path.read_text().strip())
            console.print(f"[green]Recorder started in background (PID {pid})[/green]")
        else:
            console.print("[red]Failed to start recorder[/red]")
    else:
        from taskmining.recorder.daemon import run_recorder
        run_recorder()


@record_app.command("stop")
def record_stop():
    """Stop the desktop activity recorder."""
    from taskmining.config import settings

    pid_path = settings.resolved_pid_file
    if not pid_path.exists():
        console.print("[yellow]Recorder is not running[/yellow]")
        return

    try:
        pid = int(pid_path.read_text().strip())
        os.kill(pid, signal.SIGTERM)
        console.print(f"[green]Sent stop signal to recorder (PID {pid})[/green]")
        time.sleep(1)
        if pid_path.exists():
            pid_path.unlink(missing_ok=True)
    except (OSError, ValueError) as e:
        console.print(f"[red]Failed to stop recorder: {e}[/red]")
        pid_path.unlink(missing_ok=True)


@record_app.command("status")
def record_status():
    """Check recorder status."""
    from taskmining.config import settings

    pid_path = settings.resolved_pid_file
    if not pid_path.exists():
        console.print("[dim]Recorder is not running[/dim]")
        return

    try:
        pid = int(pid_path.read_text().strip())
        os.kill(pid, 0)
        console.print(f"[green]Recorder is running (PID {pid})[/green]")
    except (OSError, ValueError):
        console.print("[dim]Recorder is not running (stale PID file)[/dim]")
        pid_path.unlink(missing_ok=True)


@app.command()
def process(
    days_back: int = typer.Option(1, help="Number of days to process"),
    skip_embeddings: bool = typer.Option(False, help="Skip embedding computation"),
    skip_labelling: bool = typer.Option(False, help="Skip LLM labelling"),
):
    """Process raw events into task episodes."""
    from taskmining.db.engine import get_engine, get_session_factory
    from taskmining.processor.batch import run_processing

    logging.basicConfig(level=logging.INFO)
    engine = get_engine()
    session = get_session_factory(engine)()

    try:
        now = time.time()
        start_ts = now - (days_back * 86400)
        count = run_processing(session, start_ts, now, skip_embeddings, skip_labelling)
        console.print(f"[green]Created {count} episodes[/green]")
    finally:
        session.close()


@app.command()
def rank(lookback_days: int = typer.Option(30, help="Days to look back for ranking")):
    """Rank automation candidates by ROI."""
    from taskmining.db.engine import get_engine, get_session_factory
    from taskmining.ranking.roi import rank_automation_candidates

    logging.basicConfig(level=logging.INFO)
    engine = get_engine()
    session = get_session_factory(engine)()

    try:
        candidates = rank_automation_candidates(session, lookback_days)
        if not candidates:
            console.print("[yellow]No candidates found[/yellow]")
            return

        console.print(f"\n[bold]Top Automation Candidates[/bold] ({len(candidates)} total)\n")
        for c in candidates[:10]:
            console.print(
                f"  #{c.rank} [cyan]{c.episode_cluster}[/cyan] — "
                f"ROI: {c.roi_score:.1f}  "
                f"({c.frequency_week:.1f}/wk, {c.avg_duration_min:.1f}min avg, "
                f"complexity {c.complexity:.0f})"
            )
    finally:
        session.close()


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", help="Host to bind to"),
    port: int = typer.Option(8000, help="Port to bind to"),
    reload: bool = typer.Option(False, help="Enable auto-reload for development"),
):
    """Start the web dashboard."""
    import uvicorn
    console.print(f"[green]Starting dashboard at http://{host}:{port}[/green]")
    uvicorn.run(
        "taskmining.api.main:app",
        host=host,
        port=port,
        reload=reload,
    )


@app.command()
def prune(older_than_days: int = typer.Option(90, help="Delete data older than N days")):
    """Delete old events, episodes, and screenshots to reclaim storage."""
    import json

    from taskmining.config import settings
    from taskmining.db.engine import get_engine, get_session_factory
    from taskmining.db.models import Episode, EpisodeEvent, RawEvent

    engine = get_engine()
    session = get_session_factory(engine)()

    try:
        cutoff = time.time() - (older_than_days * 86400)

        # Find screenshot files to delete
        screenshot_events = (
            session.query(RawEvent)
            .filter(RawEvent.timestamp < cutoff, RawEvent.event_type == "screenshot")
            .all()
        )
        deleted_files = 0
        for evt in screenshot_events:
            if evt.meta:
                try:
                    meta = json.loads(evt.meta)
                    filename = meta.get("filename")
                    if filename:
                        filepath = settings.resolved_screenshot_dir / filename
                        if filepath.exists():
                            filepath.unlink()
                            deleted_files += 1
                except (json.JSONDecodeError, OSError):
                    pass

        # Delete old episode links and episodes
        old_episodes = session.query(Episode).filter(Episode.end_time < cutoff).all()
        ep_ids = [ep.id for ep in old_episodes]
        if ep_ids:
            session.query(EpisodeEvent).filter(EpisodeEvent.episode_id.in_(ep_ids)).delete(
                synchronize_session=False
            )
            session.query(Episode).filter(Episode.id.in_(ep_ids)).delete(
                synchronize_session=False
            )

        # Delete old raw events
        event_count = session.query(RawEvent).filter(RawEvent.timestamp < cutoff).delete()
        session.commit()

        console.print(
            f"[green]Pruned data older than {older_than_days} days:[/green]\n"
            f"  Events: {event_count}\n"
            f"  Episodes: {len(ep_ids)}\n"
            f"  Screenshots: {deleted_files}"
        )
    finally:
        session.close()


@app.command()
def check_permissions():
    """Check macOS permissions required by the recorder."""
    console.print("\n[bold]macOS Permission Check[/bold]\n")

    # 1. Input Monitoring (pynput)
    try:
        from pynput.keyboard import Listener
        listener = Listener(on_press=lambda k: None)
        listener.start()
        listener.stop()
        console.print("  [green]Input Monitoring[/green] — granted")
    except Exception:
        console.print(
            "  [red]Input Monitoring[/red] — not granted\n"
            "    Fix: System Settings > Privacy & Security > Input Monitoring\n"
            "    Add your terminal app (Terminal.app, iTerm2, etc.)"
        )

    # 2. Accessibility
    try:
        from ApplicationServices import AXIsProcessTrusted
        if AXIsProcessTrusted():
            console.print("  [green]Accessibility[/green] — granted")
        else:
            console.print(
                "  [yellow]Accessibility[/yellow] — not granted (UI element labels will be unavailable)\n"
                "    Fix: System Settings > Privacy & Security > Accessibility\n"
                "    Add your terminal app"
            )
    except ImportError:
        console.print("  [yellow]Accessibility[/yellow] — cannot check (pyobjc not available)")

    # 3. Screen Recording (mss)
    try:
        import mss
        with mss.mss() as sct:
            sct.grab(sct.monitors[1])
        console.print("  [green]Screen Recording[/green] — granted")
    except Exception:
        console.print(
            "  [yellow]Screen Recording[/yellow] — not granted (screenshots will be unavailable)\n"
            "    Fix: System Settings > Privacy & Security > Screen Recording\n"
            "    Add your terminal app"
        )

    # 4. Graphviz
    import shutil
    if shutil.which("dot"):
        console.print("  [green]Graphviz[/green] — installed")
    else:
        console.print(
            "  [red]Graphviz[/red] — not installed (process maps will be unavailable)\n"
            "    Fix: brew install graphviz"
        )

    # 5. Ollama
    try:
        import httpx
        from taskmining.config import settings
        res = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=3)
        models = [m["name"] for m in res.json().get("models", [])]
        console.print(f"  [green]Ollama[/green] — running ({len(models)} models)")
    except Exception:
        console.print(
            "  [yellow]Ollama[/yellow] — not running (task labels will use fallback)\n"
            "    Fix: Install from https://ollama.com, then run:\n"
            "    ollama pull llama3.2"
        )

    console.print()


@app.command()
def install():
    """Install the recorder as a LaunchAgent (auto-start on login)."""
    import shutil
    import sys

    plist_template = Path(__file__).parent.parent.parent / "scripts" / "com.taskmining.recorder.plist"
    if not plist_template.exists():
        # Try relative to working directory
        plist_template = Path("scripts/com.taskmining.recorder.plist")

    if not plist_template.exists():
        console.print("[red]Could not find plist template[/red]")
        return

    project_dir = Path.cwd().resolve()
    python_path = sys.executable
    src_path = str(project_dir / "src")

    content = plist_template.read_text()
    content = content.replace("__PYTHON_PATH__", python_path)
    content = content.replace("__WORKING_DIR__", str(project_dir))
    content = content.replace("__SRC_PATH__", src_path)

    dest = Path.home() / "Library" / "LaunchAgents" / "com.taskmining.recorder.plist"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content)

    console.print(f"[green]LaunchAgent installed at {dest}[/green]")
    console.print("The recorder will start automatically on next login.")
    console.print("To start now: launchctl load ~/Library/LaunchAgents/com.taskmining.recorder.plist")


@app.command()
def uninstall():
    """Remove the recorder LaunchAgent."""
    dest = Path.home() / "Library" / "LaunchAgents" / "com.taskmining.recorder.plist"
    if dest.exists():
        os.system(f"launchctl unload {dest} 2>/dev/null")
        dest.unlink()
        console.print("[green]LaunchAgent removed[/green]")
    else:
        console.print("[yellow]LaunchAgent not found[/yellow]")


if __name__ == "__main__":
    app()
