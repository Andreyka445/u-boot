#!/usr/bin/env python3
"""Build a flashable Nothing Phone (3a) Lite (Galaxian) LK image from u-boot.bin."""

import argparse
from pathlib import Path
import struct

LK_HEADER_SIZE = 0x200
LK_MAGIC = 0x58881688


def parse_byte(value: str) -> int:
    byte = int(value, 0)
    if not 0 <= byte <= 0xFF:
        raise argparse.ArgumentTypeError("byte value must be in range 0..255")
    return byte


def trim_trailing(data: bytes, fill: int, align: int) -> bytes:
    end = len(data)
    while end and data[end - 1] == fill:
        end -= 1
    if align:
        end = (end + align - 1) // align * align
    return data[:end]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", required=True, type=Path, help="Stock lk.img template")
    parser.add_argument("--payload", required=True, type=Path, help="Built u-boot.bin")
    parser.add_argument("--output", required=True, type=Path, help="Output u-boot-galaxian-lk.img")
    parser.add_argument("--trim-fill", type=parse_byte, default=0xFF)
    parser.add_argument("--payload-align", type=int, default=16)
    parser.add_argument("--align", type=int, default=512)
    args = parser.parse_args()

    template = args.template.read_bytes()
    payload = args.payload.read_bytes()

    if args.payload_align <= 0:
        raise SystemExit("payload alignment must be positive")
    padding = (-len(payload)) % args.payload_align
    if padding:
        payload += bytes(padding)

    if len(template) < LK_HEADER_SIZE:
        raise SystemExit("template is shorter than the LK header")

    magic, old_size = struct.unpack_from("<II", template, 0)
    if magic != LK_MAGIC:
        raise SystemExit(f"template is not an LK image: magic={magic:#x}")
    if len(template) < LK_HEADER_SIZE + old_size:
        raise SystemExit("template is shorter than its LK payload size")

    # Preserve stock LK header fields (maddr/mode/ext_magic) and update payload size.
    header = bytearray(template[:LK_HEADER_SIZE])
    struct.pack_into("<I", header, 4, len(payload))

    # Original template stores cert1/cert2/bl2_ext/aee/lk_main_dtb/lk_dtbo after aligned old payload.
    tail_offset = LK_HEADER_SIZE + ((old_size + args.payload_align - 1) // args.payload_align) * args.payload_align
    tail = template[tail_offset:]

    image = bytes(header) + payload + tail
    if args.trim_fill is not None:
        image = trim_trailing(image, args.trim_fill, args.align)

    args.output.write_bytes(image)

    print(f"template_size={len(template)}")
    print(f"old_payload_size={old_size} (aligned_tail_offset={tail_offset:#x})")
    print(f"new_payload_size={len(payload)} (padding={padding})")
    print(f"tail_size={len(tail)}")
    print(f"output_size={len(image)}")


if __name__ == "__main__":
    main()
