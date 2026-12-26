"""Create the importable client extension, reproducibly, from adjacent sources."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root = Path(__file__).resolve().parent
with ZipFile(root.parent / "static" / "Devotion-Marinara.zip", "w") as pack:
    for name in ("manifest.json", "extension.js", "extension.css"):
        info = ZipInfo("Devotion/" + name)
        info.external_attr = 0o644 << 16
        pack.writestr(info, (root / name).read_bytes(), compress_type=ZIP_DEFLATED)
