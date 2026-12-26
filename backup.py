"""Create a consistent local backup. Never overwrite an existing file."""

import contextlib
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from app import DATA


def backup(folder=None):
    db = DATA / "estate.sqlite3"
    if not db.is_file():
        raise SystemExit("Start the estate before making a backup.")
    output = Path(folder or DATA / "backups")
    output.mkdir(exist_ok=True, parents=True)
    path = output / (
        "devotion-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".sqlite3"
    )
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    os.close(os.open(path, flags, 0o600))
    with (
        contextlib.closing(sqlite3.connect(db)) as conn,
        contextlib.closing(sqlite3.connect(path)) as new,
    ):
        conn.backup(new, pages=128)
        if new.execute("pragma integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Integrity check failed.")
    return path


if __name__ == "__main__":
    print("Verified backup:", backup())
