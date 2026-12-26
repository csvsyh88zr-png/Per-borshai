"""Kjør etablert simulator på Pi med uforanderlige versjoner av porteføljen."""
import fcntl
import json
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

from simulator import OSLO, archive, close, fetch, update


def cycle(root, original, now, run=update):
    os.umask(0o077)
    end = close(now.date())
    minute = now.hour*60 + now.minute
    if not end or minute < 525 or end+15 <= minute < 1050:
        return False
    if shutil.disk_usage(root).free < 2**30 or Path(root, "pause").exists():
        raise RuntimeError("Ressursgrense")
    with (root/"cycle.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        latest = root/"current"
        source = latest if latest.is_file() else original
        state = json.loads(source.read_bytes())
        history = state["handler"].copy()
        reports = root/"rapporter"
        started = time.monotonic()
        def get(url):
            if time.monotonic()-started > 115:
                raise TimeoutError("Kildebudsjett")
            return fetch(url)
        if not run(state, now, get=get, archive_dir=reports, fund=False):
            return False
        if state["handler"][:len(history)] != history or state["kontanter"] < 0:
            raise ValueError("Kontroll av historikk eller kapital feilet")
        if any(x["antall"] < 0 for x in state["beholdning"]):
            raise ValueError("Negativ posisjon")
        archive(state, reports)
        target = root/now.strftime("oslo-%Y%m%dT%H%M%S-%f.json")
        with target.open("x") as f:
            json.dump(state, f, ensure_ascii=False, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        link = root/(target.name+".link")
        link.symlink_to(target.name)
        os.replace(link, latest)
        print(now.isoformat(), "sekunder", round(time.monotonic()-started, 2),
              "handler", len(state["handler"])-len(history), "feil", state.get("feil"))
        return True


if __name__ == "__main__":
    cycle(Path(sys.argv[1]), Path(sys.argv[2]), datetime.now(OSLO))
