"""Repeatable release checks for a fresh checkout. No live providers or hardware."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def check_bundle():
    with ZipFile(ROOT / "static" / "Devotion-Marinara.zip") as archive:
        names = ("manifest.json", "extension.css", "extension.js")
        if sorted(archive.namelist()) != sorted("Devotion/" + n for n in names):
            raise SystemExit("Unexpected companion ZIP layout.")
        for name in names:
            if (
                archive.read("Devotion/" + name)
                != (ROOT / "marinara" / name).read_bytes()
            ):
                raise SystemExit(
                    f"Companion differs at {name}. Rebuild with python marinara/build.py."
                )
    print("Companion ZIP matches the three source files.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--full",
        action="store_true",
        help="Add Node, Chromium and Git migration checks.",
    )
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        raise SystemExit("Use Python 3.11 or newer.")
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled.")
    check_bundle()
    with tempfile.TemporaryDirectory(prefix="devotion-check-") as folder:
        env = {k: v for k, v in os.environ.items() if not k.startswith("DEVOTION_")}
        env.update(DEVOTION_DATA=folder, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")

        def run(*cmd):
            print("Running", *cmd, flush=True)
            subprocess.run(cmd, cwd=ROOT, env=env, check=True)

        run(sys.executable, "-m", "unittest", "discover", "-s", "tests")
        run(sys.executable, "tests/decision_soak.py")
        if args.full:
            node = shutil.which("node")
            if not node:
                raise SystemExit("Install Node for --full. See docs/TESTING.md.")
            run(sys.executable, "tests/upgrade_p3.py")
            for source in sorted((ROOT / "static").glob("*.js")):
                run(node, "--check", str(source.relative_to(ROOT)))
            run(node, "tests/plans.mjs")
            run(node, "--test", "tests/composer.mjs", "tests/session_sequence.mjs",
                "tests/extension_contract.mjs", "tests/review_sequence.mjs",
                "tests/workshop_arrival.mjs", "tests/display_revision.mjs",
                "tests/portrait_upload.mjs")
            for suite in (
                "composer_browser",
                "browser",
                "house_browser",
                "life_browser",
                "decision_browser",
                "companion",
                "hybrid_browser",
            ):
                run(sys.executable, f"tests/{suite}.py")
    print("All requested checks passed.")


if __name__ == "__main__":
    main()
