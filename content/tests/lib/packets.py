"""What the tests about packets share: small functions that make each layer, and a capture file around them. It lies beside
every tests.py while that runs."""

import struct
from ipaddress import IPv4Address

START = 1700000000_000000  # microseconds: the time of the first record, unless a test says otherwise


def mac(text):
    return bytes.fromhex(text.replace(":", ""))


def ip(text):
    return IPv4Address(text).packed


def checksum(data):
    total = sum(struct.unpack(f">{len(data) // 2}H", data))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return ~total & 0xFFFF


def pcap(*frames, order="<", link=1, magic=0xA1B2C3D4, gap=1000):
    """A capture file. A frame is its bytes, or a pair of the captured bytes and the length it had on the wire."""
    file = struct.pack(order + "IHHiIII", magic, 2, 4, 0, 0, 65535, link)
    for i, frame in enumerate(frames):
        captured, length = frame if isinstance(frame, tuple) else (frame, len(frame))
        file += struct.pack(order + "IIII", *divmod(START + i * gap, 1000000), len(captured), length) + captured
    return file


def ethernet(source, to, kind, payload):
    """Short frames are filled up to 60 bytes, as on a real wire."""
    return (mac(to) + mac(source) + struct.pack(">H", kind) + payload).ljust(60, b"\0")


def arp(operation, sender, sender_ip, target, target_ip, hardware=1, protocol=0x0800, lengths=(6, 4)):
    return struct.pack(">HHBBH", hardware, protocol, *lengths, operation) + mac(sender) + ip(sender_ip) + mac(target) + ip(target_ip)


def ipv4(source, to, protocol, payload, options=b"", fragment=0, broken=False):
    header = struct.pack(">BBHHHBBH", 0x45 + len(options) // 4, 0, 20 + len(options) + len(payload), 7, fragment, 64, protocol, 0) + ip(source) + ip(to) + options
    return header[:10] + struct.pack(">H", checksum(header) ^ broken) + header[12:] + payload


def udp(source, to, data, length=None):
    return struct.pack(">HHHH", source, to, 8 + len(data) if length is None else length, 0) + data


def tcp(source, to, number, flags, data=b"", options=b""):
    """The flags are letters: S, A, F, R, P."""
    bits = sum({"F": 1, "S": 2, "R": 4, "P": 8, "A": 16}[f] for f in flags)
    return struct.pack(">HHIIBBHHH", source, to, number % 2**32, 1 if "A" in flags else 0, (5 + len(options) // 4) << 4, bits, 65535, 0, 0) + options + data


def question(name, kind=1, number=1, flags=0x0100):
    """A DNS message with one question."""
    return struct.pack(">HHHHHH", number, flags, 1, 0, 0, 0) + b"".join(bytes([len(part)]) + part.encode() for part in name.split(".")) + b"\0" + struct.pack(">HH", kind, 1)
