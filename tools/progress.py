"""How far is the film? One film at a time is made in this folder, also in the background.

The program that makes it holds a lock and writes out/progress.json. The system gives the lock back when that program
ends for any reason, a restart included. So `uv run film.py status` can always tell a working film from one that was cut off."""

import contextlib
import json
import os
import subprocess
import sys
import time

FILE, LOCK, LOG = "out/progress.json", "out/film.lock", "out/film.log"
_now, _lock = {}, None


def _grab(f):
    if sys.platform == "win32":
        import msvcrt

        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)


def busy():
    """Is a film being made in this folder right now?"""
    if _lock:
        return False
    os.makedirs("out", exist_ok=True)
    with open(LOCK, "a+", encoding="utf-8") as f:
        try:
            _grab(f)
        except OSError:
            return True
    return False


def note(**facts):
    """Remember something about the film that is being made here. Nothing happens for other commands."""
    if not _lock:
        return
    _now.update(facts, when=time.time())
    with open(FILE + ".new", "w", encoding="utf-8") as f:
        json.dump(_now, f, ensure_ascii=False)
    for _ in range(5):  # Windows refuses while somebody reads the old file
        with contextlib.suppress(PermissionError):
            os.replace(FILE + ".new", FILE)
            return
        time.sleep(0.05)


@contextlib.contextmanager
def working(command):
    """Hold the lock while a film is made and write down how it ends."""
    global _lock
    if busy():
        raise SystemExit("A film is being made in this folder already. How far it is: uv run film.py status")
    _lock = open(LOCK, "a+", encoding="utf-8")  # noqa: SIM115
    _grab(_lock)
    note(command=command, started=time.time(), state="working", step="getting ready")
    try:
        yield
        note(state="done")
    except BaseException as e:
        text = str(e) if isinstance(e, SystemExit) and isinstance(e.code, str) else ""
        note(state="stopped" if isinstance(e, KeyboardInterrupt) else "failed", why=text)
        raise
    finally:
        _lock.close()
        _lock = None


def in_background(args):
    """Start the same command on its own. It goes on when this window or the agent's command ends."""
    if busy():
        raise SystemExit("A film is being made in this folder already. How far it is: uv run film.py status")
    if os.path.exists(FILE):
        os.remove(FILE)
    alone = {"start_new_session": True}
    if sys.platform == "win32":
        alone = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}
    with open(LOG, "w", encoding="utf-8") as log:
        job = subprocess.Popen([sys.executable, "film.py", *args], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, **alone)
    for _ in range(100):  # until it has written its first word, or ended
        if os.path.exists(FILE) or job.poll() is not None:
            break
        time.sleep(0.1)
    print("The film is being made in the background.\nHow far it is: uv run film.py status")


def last_words(lines=12):
    if not os.path.exists(LOG):
        return ""
    with open(LOG, encoding="utf-8", errors="replace") as f:
        return "".join(f.readlines()[-lines:]).strip()


def status():
    """Print how far the film is. Returns the state: working, done, failed, stopped or none."""
    if not os.path.exists(FILE):
        print("No film has been started here yet. Next step: uv run film.py")
        return "none"
    with open(FILE, encoding="utf-8") as f:
        now = json.load(f)
    again = f"uv run film.py {now['command']}"
    state = now["state"]
    if state == "working" and not busy():
        state = "stopped"
    if state == "working":
        minutes = (time.time() - now["started"]) / 60
        far = f" {now['percent']}%" if "percent" in now else ""
        left = f", about {max(1, round(now['left'] / 60))} minutes left for this step" if now.get("left") else ""
        print(f"Working for {minutes:.0f} minutes: {now['step']}{far}{left}")
    elif state == "done":
        print("Done:")
        for path in now.get("films", []):
            print(f"  {path}" + ("" if os.path.exists(path) else "  (moved or deleted)"))
        if now.get("credit"):
            print(f"When you post it, write: {now['credit']}")
    elif state == "stopped":
        print(f"It was cut off while {now['step']}. Run the same command again, finished pieces are kept:\n  {again}")
    else:
        print(f"It did not work, while {now['step']}. {now.get('why', '')}".strip())
        if "--background" in now["command"] and last_words():
            print(f"The last lines of {LOG}:\n{last_words()}")
    return state
