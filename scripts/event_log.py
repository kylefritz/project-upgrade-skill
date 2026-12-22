"""The optional local event log the other scripts share."""
import json
import os
import time


def logged(op, main):
    """Run main(). If the event-log folder exists (README, "Event log"), add one line to it: the
    operation, whether it worked, how long it took and any counts main returned. Never a name, a
    path or any content, and logging can't break the run."""
    started, error, counts = time.monotonic(), "", {}
    try:
        counts = main() or {}
    except SystemExit as e:
        error = "SystemExit" if e.code else ""
        raise
    except BaseException as e:
        error = type(e).__name__
        raise
    finally:
        try:
            folder = os.environ.get("SKILL_EVENTS_DIR") or os.path.expanduser("~/.local/state/skill-events")
            if os.path.isdir(folder):
                event = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "skill": "project-upgrade",
                         "op": op, "ok": not error, "ms": round((time.monotonic() - started) * 1000), **counts}
                if error:
                    event["error"] = error
                with open(os.path.join(folder, "project-upgrade.jsonl"), "a") as f:
                    f.write(json.dumps(event) + "\n")
        except Exception:
            pass
