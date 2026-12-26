"""Use only disposable SQLite databases and injected publication failures."""
import sqlite3
from datetime import datetime
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import backup


class BackupPublication(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.db = self.root / "estate.sqlite3"
        with sqlite3.connect(self.db) as conn:
            conn.execute("create table sample(value text)")
            conn.execute("insert into sample values('original')")
        conn.close()
        self.out = self.root / "backups"
        self.out.mkdir()
        self.prior = self.out / "devotion-prior.sqlite3"
        self.prior.write_bytes(b"prior")
        data_patch = patch.object(backup, "DATA", self.root)
        data_patch.start()
        self.addCleanup(data_patch.stop)

    def assert_prior_only(self):
        self.assertEqual(list(self.out.iterdir()), [self.prior])
        self.assertEqual(self.prior.read_bytes(), b"prior")

    def test_failed_copy_does_not_publish(self):
        class FailedCopy(sqlite3.Connection):
            def backup(self, target, *args, **kwargs):
                target.execute("create table unfinished(value text)")
                raise sqlite3.OperationalError("injected copy failure")
        connect = sqlite3.connect
        with patch.object(backup.sqlite3, "connect", side_effect=lambda *a, **kw: connect(*a, **kw, factory=FailedCopy)):
            with self.assertRaisesRegex(sqlite3.OperationalError, "injected copy failure"):
                backup.backup()
        self.assert_prior_only()

    def test_failed_integrity_check_does_not_publish(self):
        class FailedIntegrity(sqlite3.Connection):
            def execute(self, sql, *args, **kwargs):
                if sql == "pragma integrity_check":
                    return super().execute("select 'injected corruption'")
                return super().execute(sql, *args, **kwargs)
        connect = sqlite3.connect
        with patch.object(backup.sqlite3, "connect", side_effect=lambda *a, **kw: connect(*a, **kw, factory=FailedIntegrity)):
            with self.assertRaisesRegex(RuntimeError, "Integrity check failed"):
                backup.backup()
        self.assert_prior_only()

    def test_existing_backup_name_is_not_overwritten(self):
        now = datetime(2026, 1, 1)
        path = self.out / ("devotion-" + now.strftime("%Y%m%d-%H%M%S-%f") + ".sqlite3")
        path.write_bytes(b"preexisting")
        with patch.object(backup, "datetime") as clock:
            clock.now.return_value = now
            with self.assertRaises(FileExistsError):
                backup.backup()
        self.assertEqual(path.read_bytes(), b"preexisting")
        self.assertEqual(set(self.out.iterdir()), {path, self.prior})

    def test_success_publishes_valid_backup_only(self):
        path = backup.backup()
        self.assertEqual(set(self.out.iterdir()), {self.prior, path})
        self.assertEqual(self.prior.read_bytes(), b"prior")
        with sqlite3.connect(path) as conn:
            self.assertEqual(conn.execute("select value from sample").fetchone(), ("original",))
        conn.close()
