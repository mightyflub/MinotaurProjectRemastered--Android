#!/usr/bin/env python3
"""Pull the nine game IPAs out of the Windows release's per-game exes.

The Windows build (touchHLE's `embedded_game` feature) builds each game's
IPA into its exe with include_bytes!, so each exe contains one complete zip.
This finds it by its end-of-central-directory record and writes it out.

Usage: extract_games.py OUT_DIR EXE [EXE ...]
"""
import io
import os
import re
import struct
import sys
import zipfile


def find_ipa(data: bytes) -> bytes | None:
    for match in re.finditer(rb"PK\x05\x06", data):
        pos = match.start()
        if pos + 22 > len(data):
            continue
        (_, _, _, _, _, cd_size, cd_offset, comment_len) = struct.unpack(
            "<IHHHHIIH", data[pos : pos + 22]
        )
        start = pos - cd_size - cd_offset
        if start < 0 or data[start : start + 4] != b"PK\x03\x04":
            continue
        candidate = data[start : pos + 22 + comment_len]
        try:
            archive = zipfile.ZipFile(io.BytesIO(candidate))
            names = archive.namelist()
        except zipfile.BadZipFile:
            continue
        if any(n.startswith("Payload/") and ".app/" in n for n in names):
            if archive.testzip() is not None:
                raise SystemExit("corrupt IPA found")
            return candidate
    return None


def main() -> None:
    out_dir, exes = sys.argv[1], sys.argv[2:]
    os.makedirs(out_dir, exist_ok=True)
    for exe in exes:
        with open(exe, "rb") as f:
            ipa = find_ipa(f.read())
        if ipa is None:
            raise SystemExit(f"no IPA found in {exe}")
        name = os.path.splitext(os.path.basename(exe))[0] + ".ipa"
        with open(os.path.join(out_dir, name), "wb") as f:
            f.write(ipa)
        print(f"{name}: {len(ipa)} bytes")


if __name__ == "__main__":
    main()
