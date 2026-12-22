#!/usr/bin/env python3
"""Convert an Intel HEX firmware image to a Launchpad Pro bootloader sysex file.

A 1:1 port of tools/hextosyx.cpp so Windows builds don't need a host C++
compiler. Usage:  python hextosyx.py input.hex output.syx
"""

import sys

BYTE_WIDTH = 32
DEVICE_ID = 0x0051
FLASH_BASE = 0x08006400
FLASH_USER_AREA = 0x0801F800  # 1 KB HAL user flash starts here

RESET = bytes([0xF0, 0x00, 0x20, 0x29, 0x00, 0x71])


def load_hex(path):
    """Minimal Intel HEX parser -> {address: byte}."""
    data = {}
    base = 0

    with open(path, "r", encoding="ascii") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            if not line.startswith(":"):
                raise ValueError(f"{path}:{line_no}: missing record mark")

            raw = bytes.fromhex(line[1:])
            if len(raw) < 5:
                raise ValueError(f"{path}:{line_no}: record too short")
            count, rectype = raw[0], raw[3]
            if len(raw) != count + 5:
                raise ValueError(f"{path}:{line_no}: bad record length")
            payload = raw[4 : 4 + count]

            if sum(raw) & 0xFF:
                raise ValueError(f"{path}:{line_no}: bad checksum")

            if rectype == 0x00:  # data
                addr = base + (raw[1] << 8) + raw[2]
                for i, b in enumerate(payload):
                    data[addr + i] = b
            elif rectype == 0x01:  # end of file
                break
            elif rectype == 0x02:  # extended segment address
                if count != 2:
                    raise ValueError(f"{path}:{line_no}: bad type 0x02 length")
                base = ((payload[0] << 8) + payload[1]) << 4
            elif rectype == 0x04:  # extended linear address
                if count != 2:
                    raise ValueError(f"{path}:{line_no}: bad type 0x04 length")
                base = ((payload[0] << 8) + payload[1]) << 16
            elif rectype in (0x03, 0x05):  # start address records - ignored
                pass
            else:
                raise ValueError(f"{path}:{line_no}: record type {rectype:#04x}")

    return data


def eight_to_seven(chunk):
    """Pack 7 bytes of 8-bit data into 8 bytes of 7-bit data."""
    out = [
        chunk[0] >> 1,
        (chunk[0] << 6) + (chunk[1] >> 2),
        (chunk[1] << 5) + (chunk[2] >> 3),
        (chunk[2] << 4) + (chunk[3] >> 4),
        (chunk[3] << 3) + (chunk[4] >> 5),
        (chunk[4] << 2) + (chunk[5] >> 6),
        (chunk[5] << 1) + (chunk[6] >> 7),
        chunk[6],
    ]
    return bytes(b & 0x7F for b in out)


def write_block(out, data, addr, block_type):
    out += RESET[:5]
    out.append(block_type)

    payload = bytearray()
    for offset in range(0, BYTE_WIDTH, 7):
        chunk = [data.get(addr + offset + i, 0xFF) for i in range(7)]
        payload += eight_to_seven(chunk)

    outn = 1 + (BYTE_WIDTH * 8) // 7
    out += payload[:outn]
    out.append(0xF7)


def write_header(out, data, base):
    # human-readable version number, read from the image itself
    out += RESET
    out.append(DEVICE_ID >> 8)
    out.append(DEVICE_ID & 0x7F)

    for offset in (0x102, 0x101, 0x100):
        b = data.get(base + offset, 0xFF)
        out.append(b >> 4)
        out.append(b & 0x0F)

    out.append(0xF7)


def write_checksum(out):
    # the device ignores the checksum, but the block must be present
    out += RESET[:5]
    out += bytes([0x76, 0x00])
    out += b"Firmware"
    out += bytes(8)
    out.append(0xF7)


def main():
    if len(sys.argv) != 3:
        print("usage: hextosyx.py input.hex output.syx", file=sys.stderr)
        return 2

    hex_path, syx_path = sys.argv[1], sys.argv[2]
    print(f"converting {hex_path} to sysex file: {syx_path}")

    data = load_hex(hex_path)
    if not data:
        print("error: no data records found", file=sys.stderr)
        return 1

    base = min(data)
    max_addr = max(data)
    print(f"max addr: {max_addr:x} min_addr: {base:x}")

    if base != FLASH_BASE:
        print(f"error: expected base address {FLASH_BASE:#x}, got {base:#x}", file=sys.stderr)
        return 1
    if max_addr >= FLASH_USER_AREA:
        print(f"error: firmware ({max_addr:#x}) collides with user flash ({FLASH_USER_AREA:#x})", file=sys.stderr)
        return 1

    out = bytearray()
    write_header(out, data, base)

    # <= so the final block is emitted even when image size == 32*k + 1
    # (the upstream C++ tool drops the final byte in that case)
    addr = base + BYTE_WIDTH
    while addr <= max_addr:
        write_block(out, data, addr, 0x72)
        addr += BYTE_WIDTH

    # the first block is written last, marking the upload complete
    write_block(out, data, base, 0x73)
    write_checksum(out)

    with open(syx_path, "wb") as f:
        f.write(out)

    return 0


if __name__ == "__main__":
    sys.exit(main())
