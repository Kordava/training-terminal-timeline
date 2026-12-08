"""Replay timestamped ttyrec frames on stdout."""
import argparse
import math
import struct
import sys
import time
from pathlib import Path

FRAME = struct.Struct("<III")


def frames(stream):
    """Yield validated timestamps and payloads from a ttyrec stream."""
    previous = -1
    while header := stream.read(FRAME.size):
        if len(header) != FRAME.size:
            raise ValueError("truncated ttyrec header")
        seconds, micros, size = FRAME.unpack(header)
        stamp = seconds * 1_000_000 + micros
        if micros >= 1_000_000 or stamp < previous or size > 1_048_576:
            raise ValueError("invalid ttyrec timestamp or frame length")
        payload = stream.read(size)
        if len(payload) != size:
            raise ValueError("truncated ttyrec payload")
        yield stamp, payload
        previous = stamp


def main():
    """Play one local recording at the selected speed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    parser.add_argument("--speed", type=float, default=1)
    parser.add_argument("--timing", action="store_true")
    args = parser.parse_args()
    if not math.isfinite(args.speed) or args.speed < 0.01:
        parser.error("speed must be finite and at least 0.01")
    try:
        with args.recording.open("rb") as stream:
            first = previous = None
            for stamp, payload in frames(stream):
                if first is None:
                    first = previous = stamp
                    started = time.monotonic()
                offset = (stamp - first) / 1_000_000 / args.speed
                time.sleep(max(0, started + offset - time.monotonic()))
                sys.stdout.buffer.write(payload)
                sys.stdout.buffer.flush()
                if args.timing:
                    print(f"{(stamp - previous) / 1_000_000 / args.speed:.6f}", file=sys.stderr)
                previous = stamp
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")
    return 0
