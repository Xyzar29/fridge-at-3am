#!/usr/bin/env python3
"""Fridge at 3 A.M. — entry program for make.fun's One Image bounty.

Writes one PNG, the inside of a fridge at 3 a.m. where the leftovers
are holding a secret midnight meeting, to <output>/entry.png.

The picture itself ships in this repository as fridge.png (1024x1024,
under the 1 MiB gate). This program's job is to place it where the
grader looks for it, and to refuse to write anything that would fail
the gate: it checks the PNG signature, reads the real pixel size out
of the IHDR chunk, and checks the byte size before writing.

Run it locally with:

    python3 main.py

which writes ./entry.png next to the repository when MAKEFUN_OUTPUT_DIR
is not set, or to $MAKEFUN_OUTPUT_DIR/entry.png when it is.
"""

import os
import struct
import sys

# The gate the sealed scorer holds every entry to.
MAX_BYTES = 1_048_576
MAX_SIDE_PX = 1024

ASSET_NAME = "fridge.png"
OUTPUT_NAME = "entry.png"

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _png_dimensions(data: bytes) -> tuple[int, int]:
    """Read (width, height) from a PNG's IHDR chunk, stdlib only."""
    if len(data) < 33 or data[:8] != _PNG_SIGNATURE:
        raise ValueError("asset is not a PNG file")
    # After the 8-byte signature: 4-byte length, 4-byte type "IHDR",
    # then width and height as big-endian uint32.
    length, chunk_type = struct.unpack(">I4s", data[8:16])
    if chunk_type != b"IHDR" or length != 13:
        raise ValueError("asset has no IHDR chunk where one belongs")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    asset_path = os.path.join(here, ASSET_NAME)

    with open(asset_path, "rb") as handle:
        data = handle.read()

    width, height = _png_dimensions(data)
    if width > MAX_SIDE_PX or height > MAX_SIDE_PX:
        print(
            f"refusing: image is {width}x{height}, over the "
            f"{MAX_SIDE_PX}x{MAX_SIDE_PX} gate",
            file=sys.stderr,
        )
        return 1
    if len(data) > MAX_BYTES:
        print(
            f"refusing: image is {len(data)} bytes, over the "
            f"{MAX_BYTES}-byte gate",
            file=sys.stderr,
        )
        return 1

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, OUTPUT_NAME)
        with open(out_path, "wb") as handle:
            handle.write(data)
    except OSError:
        # No writable /output on a local run (or no permission to make
        # one): fall back to writing beside this program so a local
        # `python3 main.py` still produces a checkable entry.png.
        if os.environ.get("MAKEFUN_OUTPUT_DIR"):
            raise
        out_path = os.path.join(here, OUTPUT_NAME)
        with open(out_path, "wb") as handle:
            handle.write(data)

    # Read the file back and make sure what landed is exactly the asset.
    with open(out_path, "rb") as handle:
        written = handle.read()
    if written != data:
        print(f"refusing: {out_path} did not round-trip cleanly",
              file=sys.stderr)
        return 1

    print(f"wrote {out_path} ({width}x{height}, {len(data)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
