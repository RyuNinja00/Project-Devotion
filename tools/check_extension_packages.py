"""Read-only manifest preflight for the two independently installed extensions.

Does not import or execute JavaScript, extract archives, call providers, or
inspect a live server. This checks the package contract, not browser coexistence.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile


def inspect(path, expected):
    path = Path(path)
    with ZipFile(path) as archive:
        names = [info.filename for info in archive.infolist() if not info.is_dir()]
        manifests = [name for name in names if PurePosixPath(name).name == "manifest.json"]
        if len(manifests) != 1 or len(names) != len(set(names)):
            raise ValueError("Expected one manifest and unique archive member names.")
        manifest = PurePosixPath(manifests[0])
        if manifest.is_absolute() or ".." in manifest.parts:
            raise ValueError("Invalid manifest path.")
        if archive.getinfo(str(manifest)).file_size > 64 * 1024:
            raise ValueError("Manifest is too large.")
        value = json.loads(archive.read(str(manifest)))
        cfg = value.get("config", {})
        if (value.get("kind") != "marinara.personal-extension" or value.get("version") != 1
                or cfg.get("name") != expected or cfg.get("runtime") != "client"
                or cfg.get("capabilities") != ["full_page_access"]
                or not isinstance(cfg.get("version"), str) or not cfg["version"].strip()):
            raise ValueError("Unexpected extension name, version, runtime or capability contract.")
        for key in ("jsPath", "cssPath"):
            member = cfg.get(key, "")
            if not isinstance(member, str) or not member or "\\" in member:
                raise ValueError("Missing or invalid manifest asset path.")
            asset = PurePosixPath(member)
            if asset.is_absolute() or ".." in asset.parts or str(manifest.parent / asset) not in names:
                raise ValueError("Manifest asset is absent or outside its package.")
        digest = hashlib.sha256()
        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(65536), b""):
                digest.update(chunk)
        return {"name": expected, "version": cfg["version"], "sha256": digest.hexdigest(),
                "runtime": cfg["runtime"], "capabilities": cfg["capabilities"]}


def paired_packages(env):
    """Validate both or neither before opening a fixture server/browser."""
    handy, chroma = env.get("HANDY_ZIP"), env.get("CHROMA_ZIP")
    if bool(handy) != bool(chroma):
        raise ValueError("Set both HANDY_ZIP and CHROMA_ZIP, or neither for Devotion-only.")
    if not handy:
        return []
    return [inspect(handy, "Handy Adaptive"), inspect(chroma, "Chroma Likeness")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--handy", type=Path, required=True)
    parser.add_argument("--chroma", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = [inspect(args.handy, "Handy Adaptive"), inspect(args.chroma, "Chroma Likeness")]
    except (OSError, ValueError, TypeError, AttributeError, BadZipFile) as err:
        parser.exit(1, f"Package preflight failed: {err}\n")
    print(json.dumps(result, indent=2))
    print("Package manifests verified only; browser coexistence remains a separate test.")


if __name__ == "__main__":
    main()
