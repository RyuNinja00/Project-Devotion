"""Create a consistent local backup. Never overwrite an existing file."""

import contextlib
import os
import sqlite3
import tempfile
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
    # Hide an incomplete copy (including SQLite sidecars) in a private
    # work directory on the same filesystem as the final backup.
    with tempfile.TemporaryDirectory(prefix=".devotion-backup-", dir=output) as work:
        pending = Path(work) / "pending"
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
        os.close(os.open(pending, flags, 0o600))
        with (
            contextlib.closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as conn,
            contextlib.closing(sqlite3.connect(pending)) as new,
        ):
            conn.backup(new, pages=128)
            if new.execute("pragma integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("Integrity check failed.")
        with pending.open("r+b") as verified:
            os.fsync(verified.fileno())
        # Link is atomic and fails if another backup already owns this name.
        # Never use replace() here: that could destroy a prior backup.
        os.link(pending, path)
    return path


if __name__ == "__main__":
    print("Verified backup:", backup())
