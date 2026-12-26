"""Compare resolved Compose /data with the existing container or a staged bind.

Run from the intended Compose project folder. Read only; never start a container.
Requires Docker Compose v2 JSON config output; no credentials are printed.
"""
import argparse
import json
import os
import subprocess
import sys


def docker(*args):
    try:
        return subprocess.run(["docker", *args], check=True, capture_output=True, text=True).stdout
    except (OSError, subprocess.CalledProcessError):
        raise ValueError("Docker command failed; check the Compose project and Docker access.") from None


def single_data_mount(mounts, target_key):
    selected = [m for m in mounts if m.get(target_key) == "/data"]
    if len(selected) != 1:
        raise ValueError("Expected exactly one /data mount.")
    return selected[0]


def bind_identity(path):
    if not isinstance(path, str) or not os.path.isabs(path):
        raise ValueError("Expected an absolute bind source path.")
    return ("bind", os.path.normpath(path))


def planned_identity(config):
    mount = single_data_mount(config["services"]["devotion"].get("volumes", []), "target")
    if mount.get("read_only"):
        raise ValueError("Planned /data mount is read-only.")
    if mount.get("type") == "bind":
        return bind_identity(mount.get("source"))
    if mount.get("type") == "volume":
        name = config.get("volumes", {}).get(mount.get("source"), {}).get("name")
        if name:
            return ("volume", name)
    raise ValueError("Cannot resolve planned /data bind source or named volume.")


def running_identity(mounts):
    mount = single_data_mount(mounts, "Destination")
    if not mount.get("RW"):
        raise ValueError("Existing /data mount is read-only.")
    if mount.get("Type") == "bind":
        return bind_identity(mount.get("Source"))
    if mount.get("Type") == "volume" and mount.get("Name"):
        return ("volume", mount["Name"])
    raise ValueError("Cannot resolve existing /data bind source or named volume.")


def verify(expected, planned):
    if expected != planned:
        raise ValueError(f"/data mount mismatch: expected {expected[0]} {expected[1]}, "
                         f"planned {planned[0]} {planned[1]}. Not safe to start.")
    return f"/data mount matches: {planned[0]} {planned[1]}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--container", help="Existing container ID/name if project folder changed")
    choice.add_argument("--expect-bind", help="Absolute destination for an intentional staged-copy upgrade")
    args = parser.parse_args(argv)
    try:
        planned = planned_identity(json.loads(docker("compose", "config", "--format", "json")))
        if args.expect_bind:
            expected = bind_identity(args.expect_bind)
        else:
            ids = [args.container] if args.container else docker("compose", "ps", "-aq", "devotion").split()
            if len(ids) != 1:
                raise ValueError("Expected one existing Devotion container; specify --container or --expect-bind.")
            expected = running_identity(json.loads(docker("inspect", "--format", "{{json .Mounts}}", "--", ids[0])))
        print(verify(expected, planned))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        # Do not surface raw config or exceptions containing configuration values.
        message = str(error) if type(error) is ValueError else "Unexpected Docker mount configuration."
        print(f"Upgrade mount check failed: {message}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
