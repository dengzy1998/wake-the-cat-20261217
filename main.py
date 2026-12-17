"""Emit the shipped picture as the competition entry image.

The artwork travels inside this repository as cat.png. A run copies
those bytes, unchanged, to entry.png inside the output directory the
grader names, after checking the PNG header really describes a
1024x1024 picture within the size cap.
"""

import os
import struct
import sys
import zlib
from pathlib import Path

SPEC = {
    "asset": "cat.png",
    "entry_name": "entry.png",
    "width": 1024,
    "height": 1024,
    "byte_cap": 1_048_576,
    "png_magic": b"\x89PNG\r\n\x1a\n",
}


def read_asset() -> bytes:
    here = Path(__file__).resolve().parent
    return (here / SPEC["asset"]).read_bytes()


def inspect_png(blob: bytes) -> tuple[int, int]:
    if not blob.startswith(SPEC["png_magic"]):
        raise ValueError("asset does not start with the PNG signature")
    cursor = len(SPEC["png_magic"])
    width = height = None
    saw_end = False
    while cursor + 8 <= len(blob):
        (length,) = struct.unpack(">I", blob[cursor : cursor + 4])
        kind = blob[cursor + 4 : cursor + 8]
        body = blob[cursor + 8 : cursor + 8 + length]
        (stored_crc,) = struct.unpack(
            ">I", blob[cursor + 8 + length : cursor + 12 + length]
        )
        if zlib.crc32(kind + body) & 0xFFFFFFFF != stored_crc:
            raise ValueError(f"chunk {kind!r} fails its CRC check")
        if kind == b"IHDR":
            width, height = struct.unpack(">II", body[:8])
        if kind == b"IEND":
            saw_end = True
            break
        cursor += 12 + length
    if not saw_end or width is None:
        raise ValueError("asset is a truncated PNG")
    return width, height


def check(blob: bytes) -> None:
    if len(blob) > SPEC["byte_cap"]:
        raise ValueError(f"asset is {len(blob)} bytes, over the cap")
    width, height = inspect_png(blob)
    if (width, height) != (SPEC["width"], SPEC["height"]):
        raise ValueError(f"asset is {width}x{height}, want 1024x1024")


def destination() -> Path:
    folder = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return Path(folder) / SPEC["entry_name"]


def emit(blob: bytes, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = target.with_name(target.name + ".part")
    staging.write_bytes(blob)
    os.chmod(staging, 0o644)
    os.replace(staging, target)


def run() -> int:
    picture = read_asset()
    check(picture)
    emit(picture, destination())
    return 0


if __name__ == "__main__":
    sys.exit(run())
