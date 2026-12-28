"""Disposable ZIP metadata tests (no script execution)."""
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from tools.check_extension_packages import inspect, paired_packages


class PackagePreflight(unittest.TestCase):
    def package(self, **updates):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        path = Path(folder) / "fixture.zip"
        config = dict(name="Handy Adaptive", version="0.24.1", runtime="client",
                      capabilities=["full_page_access"], jsPath="extension.js",
                      cssPath="extension.css")
        config.update(updates)
        with ZipFile(path, "w") as archive:
            archive.writestr("Fixture/manifest.json", json.dumps({
                "kind": "marinara.personal-extension", "version": 1, "config": config
            }))
            archive.writestr("Fixture/extension.js", "throw Error('Never execute this');")
            archive.writestr("Fixture/extension.css", "")
        return path

    def test_version_and_digest(self):
        result = inspect(self.package(), "Handy Adaptive")
        self.assertEqual(result["version"], "0.24.1")
        self.assertRegex(result["sha256"], r"^[0-9a-f]{64}$")

    def test_unexpected_name_runtime_or_capability(self):
        for updates in ({"name": "Other"}, {"runtime": "server"},
                        {"capabilities": ["full_page_access", "other"]}):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                inspect(self.package(**updates), "Handy Adaptive")

    def test_missing_or_outside_assets(self):
        for asset in ("absent.js", "../outside.js", "/outside.js"):
            with self.subTest(asset=asset), self.assertRaises(ValueError):
                inspect(self.package(jsPath=asset), "Handy Adaptive")

    def test_duplicate_manifests_rejected(self):
        path = self.package()
        with ZipFile(path, "a") as archive:
            archive.writestr("Other/manifest.json", "{}")
        with self.assertRaises(ValueError):
            inspect(path, "Handy Adaptive")

    def test_partial_configuration_fails_closed(self):
        for env in ({"HANDY_ZIP": "missing"}, {"CHROMA_ZIP": "missing"}):
            with self.subTest(env=env), self.assertRaisesRegex(ValueError, "Set both"):
                paired_packages(env)
        self.assertEqual(paired_packages({}), [])

    def test_full_pair_validates_both_archives(self):
        handy = self.package()
        chroma = self.package(name="Chroma Likeness", version="4.5.1-server.44")
        result = paired_packages({"HANDY_ZIP": str(handy), "CHROMA_ZIP": str(chroma)})
        self.assertEqual([row["version"] for row in result], ["0.24.1", "4.5.1-server.44"])
        self.assertNotEqual(result[0]["sha256"], result[1]["sha256"])
        with self.assertRaises(ValueError):
            paired_packages({"HANDY_ZIP": str(handy), "CHROMA_ZIP": str(handy)})
