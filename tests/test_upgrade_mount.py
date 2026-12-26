"""Exercise Compose JSON/inspect parsing without a live Docker daemon."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch

from tools import check_upgrade_mount as check


def config(source, kind="bind", **options):
    return {"services": {"devotion": {"volumes": [
                {"type": kind, "source": source, "target": "/data", **options}]}},
            "volumes": {"state": {"name": "example_state"}}}


def mount(source, kind="bind", **options):
    return [{"Type": kind, "Source": source, "Destination": "/data", "RW": True, **options}]


class UpgradeMount(unittest.TestCase):
    def run_check(self, planned, existing=None, args=(), ids="abc123\n"):
        values = [json.dumps(planned)]
        if "--expect-bind" not in args:
            if "--container" not in args:
                values.append(ids)
            if existing is not None:
                values.append(json.dumps(existing))
        with patch.object(check, "docker", side_effect=values) as docker, \
                contextlib.redirect_stdout(io.StringIO()) as out, \
                contextlib.redirect_stderr(io.StringIO()) as err:
            code = check.main(args)
        return code, out.getvalue(), err.getvalue(), docker.call_args_list

    def test_matches_existing_bind(self):
        code, out, _, _ = self.run_check(config("/data/estate"), mount("/data/estate"))
        self.assertEqual(code, 0)
        self.assertIn("matches", out)

    def test_different_existing_valid_bind_is_rejected(self):
        code, _, err, _ = self.run_check(config("/data/other"), mount("/data/estate"))
        self.assertEqual(code, 1)
        self.assertIn("mount mismatch", err)

    def test_named_volume_identity(self):
        code, _, _, _ = self.run_check(config("state", "volume"),
                                      mount("/var/lib/docker/volumes/example_state/_data", "volume", Name="example_state"))
        self.assertEqual(code, 0)
        code, _, err, _ = self.run_check(config("state", "volume"),
                                        mount("/var/lib/docker/volumes/other/_data", "volume", Name="other"))
        self.assertEqual(code, 1)
        self.assertIn("mount mismatch", err)

    def test_explicit_staged_destination(self):
        code, _, _, calls = self.run_check(config("/data/copy"), args=("--expect-bind", "/data/copy"))
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 1)
        code, _, err, _ = self.run_check(config("/data/wrong"), args=("--expect-bind", "/data/copy"))
        self.assertEqual(code, 1)
        self.assertIn("mount mismatch", err)

    def test_explicit_container(self):
        code, _, _, calls = self.run_check(config("/data/estate"), mount("/data/estate"),
                                            args=("--container", "old-container"))
        self.assertEqual(code, 0)
        self.assertEqual(calls[-1].args[-1], "old-container")

    def test_missing_or_multiple_containers_are_rejected(self):
        for ids in ("", "first\nsecond\n"):
            code, _, err, calls = self.run_check(config("/data/estate"), ids=ids)
            self.assertEqual(code, 1)
            self.assertIn("Expected one", err)
            self.assertEqual(len(calls), 2)

    def test_read_only_and_missing_mount_are_rejected(self):
        for cfg in (config("/data/estate", read_only=True), {"services": {"devotion": {}}}):
            code, _, _, calls = self.run_check(cfg)
            self.assertEqual(code, 1)
            self.assertEqual(len(calls), 1)

    def test_existing_read_only_mount_is_rejected(self):
        old = mount("/data/estate")
        old[0]["RW"] = False
        code, _, err, _ = self.run_check(config("/data/estate"), old)
        self.assertEqual(code, 1)
        self.assertIn("read-only", err)
