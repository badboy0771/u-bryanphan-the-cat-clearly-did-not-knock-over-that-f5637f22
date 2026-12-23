"""Served tableside: your house blend, by a cat who did nothing.

One square illustration carries the entire entry. A round grey tabby
perches bolt-upright on a wooden breakfast table, right beside a
coral-red mug lying on its side, its coffee spreading in a glossy
puddle toward the viewer with beans scattered through it. Rather
than fleeing the scene, the cat presents it like a waiter: a spotless
white napkin hangs over one lifted foreleg, the opposite paw rests
over its heart, and its enormous round eyes plus a small courteous
smile swear it was never within reach of that mug. The saucer, spoon
and croissant beside it remain pointedly undisturbed.

All this script has to do is prove the bundled JPEG is exactly the
1024x1024 frame the gate demands and copy it, byte for byte, to
/output/entry.png, where the gate accepts a complete PNG or JPEG of
at most 1 MiB. Standard library only; nothing is fetched, timed or
randomised, so every run emits the identical picture.
"""

import os
import struct
import sys

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
PICTURE_PATH = os.path.join(REPO_DIR, "picture.jpg")
OUTPUT_PATH = "/output/entry.png"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
SIZE_LIMIT = 1024 * 1024
SOI = b"\xff\xd8"
EOI = b"\xff\xd9"
FRAME_MARKERS = frozenset((0xC0, 0xC1, 0xC2))  # SOF0, SOF1, SOF2
SCAN_MARKER = 0xDA


def read_frame_size(data):
    """Scan JPEG segments until a start-of-frame header reveals the size."""
    if not data.startswith(SOI):
        raise ValueError("picture.jpg lacks the JPEG start-of-image marker")
    if not data.endswith(EOI):
        raise ValueError("picture.jpg lacks the JPEG end-of-image marker")
    offset = len(SOI)
    while offset + 4 <= len(data):
        if data[offset] != 0xFF:
            raise ValueError("missing 0xFF marker prefix at byte %d" % offset)
        kind = data[offset + 1]
        if kind in (0xD8, 0xD9) or 0xD0 <= kind <= 0xD7:
            offset += 2  # standalone markers carry no payload segment
            continue
        segment_bytes = struct.unpack(">H", data[offset + 2 : offset + 4])[0]
        if kind in FRAME_MARKERS:
            frame_h, frame_w = struct.unpack(">HH", data[offset + 5 : offset + 9])
            return frame_w, frame_h
        if kind == SCAN_MARKER:
            break  # entropy data begins; no frame header was present
        offset += 2 + segment_bytes
    raise ValueError("picture.jpg contains no start-of-frame segment")


def deliver():
    """Validate the bundled picture, then hand it to the gate unchanged."""
    with open(PICTURE_PATH, "rb") as handle:
        payload = handle.read()
    if len(payload) == 0:
        sys.exit("picture.jpg holds zero bytes")
    if len(payload) > SIZE_LIMIT:
        sys.exit(
            "picture.jpg weighs %d bytes, beyond the 1 MiB gate limit"
            % len(payload)
        )
    try:
        got_width, got_height = read_frame_size(payload)
    except ValueError as problem:
        sys.exit(str(problem))
    if got_width != EXPECTED_WIDTH or got_height != EXPECTED_HEIGHT:
        sys.exit(
            "picture.jpg measures %dx%d; the gate requires %dx%d"
            % (got_width, got_height, EXPECTED_WIDTH, EXPECTED_HEIGHT)
        )
    # The bytes go directly into the destination file. A tempfile would
    # be created mode 0600, which the grader (running as another user)
    # could not read; writing in place plus chmod keeps it readable.
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "wb") as destination:
        destination.write(payload)
    os.chmod(OUTPUT_PATH, 0o644)
    print(
        "delivered %s: %dx%d JPEG, %d bytes"
        % (OUTPUT_PATH, got_width, got_height, len(payload))
    )


if __name__ == "__main__":
    deliver()
