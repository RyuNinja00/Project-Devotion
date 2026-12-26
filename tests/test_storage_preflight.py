"""Storage checks use real child processes and disposable directories only."""

import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class StoragePreflight(unittest.TestCase):
    def run_app(self, data, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("DEVOTION_")}
        env.update(DEVOTION_DATA=str(data), DEVOTION_HOST="127.0.0.1")
        return subprocess.run(
            [sys.executable, str(ROOT / "app.py"), *args],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=15
        )

    def test_empty_folder_passes_without_creating_estate(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_app(folder, "--check-storage")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("SQLite storage writable", result.stdout)
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_upgrade_requires_existing_nonempty_database(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            result = self.run_app(root, "--check-storage", "--expect-existing")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Expected existing estate", result.stderr)
            self.assertEqual(list(root.iterdir()), [])
            database = root / "estate.sqlite3"
            database.touch()
            result = self.run_app(root, "--check-storage", "--expect-existing")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(database.read_bytes(), b"")
            self.assertEqual(list(root.iterdir()), [database])
            result = self.run_app(root, "--expect-existing")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(database.read_bytes(), b"")

    def test_existing_database_is_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / "estate.sqlite3"
            connection = sqlite3.connect(database)
            with connection:
                connection.execute("create table original(value text)")
                connection.execute("insert into original values('keep')")
            connection.close()
            digest = hashlib.sha256(database.read_bytes()).digest()
            for args in (("--check-storage",), ("--check-storage", "--expect-existing")):
                result = self.run_app(folder, *args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(hashlib.sha256(database.read_bytes()).digest(), digest)
            self.assertEqual(list(Path(folder).iterdir()), [database])

    def test_missing_directory_is_not_created(self):
        with tempfile.TemporaryDirectory() as parent:
            folder = Path(parent) / "missing"
            result = self.run_app(folder, "--check-storage")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Data directory does not exist", result.stderr)
            self.assertFalse(folder.exists())

    def test_data_path_is_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "not-a-directory"
            path.write_bytes(b"keep")
            for args in (("--check-storage",), ()):
                with self.subTest(args=args):
                    result = self.run_app(path, *args)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Storage check failed", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(path.read_bytes(), b"keep")

    def test_database_name_collision_has_actionable_startup_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / "estate.sqlite3"
            database.mkdir()
            for args in (("--check-storage",), ()):
                with self.subTest(args=args):
                    result = self.run_app(folder, *args)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Storage check failed", result.stderr)
                    self.assertIn("DEVOTION_DATA", result.stderr)
                    self.assertIn("Do not replace", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
            self.assertTrue(database.is_dir())

    @unittest.skipIf(os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() == 0,
                     "POSIX permissions require a non-root account")
    def test_unwritable_directory_and_database(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            root.chmod(0o500)
            try:
                result = self.run_app(root, "--check-storage")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("permissions", result.stderr)
                self.assertEqual(list(root.iterdir()), [])
            finally:
                root.chmod(0o700)
            database = root / "estate.sqlite3"
            database.write_bytes(b"preserve")
            database.chmod(0o400)
            try:
                for args in (("--check-storage",), ("--check-storage", "--expect-existing")):
                    result = self.run_app(root, *args)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("permissions", result.stderr)
                    self.assertEqual(database.read_bytes(), b"preserve")
            finally:
                database.chmod(0o600)


if __name__ == "__main__":
    unittest.main()
