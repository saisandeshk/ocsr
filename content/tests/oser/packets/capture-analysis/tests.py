import struct

import pytest

from serving import run

HOME, ROUTER, NAMES, SERVER = "192.0.2.10", "192.0.2.1", "192.0.2.53", "203.0.113.7"
SYN, FIN, ACK, PSH = 2, 1, 16, 8


def ip4(address):
    return bytes(map(int, address.split(".")))


def ether(kind, data):
    return b"\2\0\0\0\0\1" + b"\2\0\0\0\0\x0a" + struct.pack(">H", kind) + data


def arp(operation, sender_mac, sender, target):
    mac = bytes.fromhex(sender_mac.replace(":", ""))
    return ether(0x0806, struct.pack(">HHBBH", 1, 0x0800, 6, 4, operation) + mac + ip4(sender) + b"\0" * 6 + ip4(target))


def ipv4(protocol, sender, target, data, options=b"", field=0x4000, total=None, broken=False):
    size = 20 + len(options)
    total = size + len(data) if total is None else total
    head = struct.pack(">BBHHHBBH", 0x40 | size // 4, 0, total, 1, field, 64, protocol, 0) + ip4(sender) + ip4(target) + options
    sum = -sum_of(head) % 0xFFFF ^ broken
    return ether(0x0800, head[:10] + struct.pack(">H", sum) + head[12:] + data)


def sum_of(data):
    return sum(struct.unpack(f">{len(data) // 2}H", data))


def udp(sender, target, data, length=None):
    (a, p), (b, q) = sender, target
    return ipv4(17, a, b, struct.pack(">HHHH", p, q, 8 + len(data) if length is None else length, 0) + data)


def dns(name, flags=0x0100, sender=(HOME, 40000), target=(NAMES, 53)):
    labels = b"".join(bytes([len(part)]) + part.encode() for part in name.split("."))
    return udp(sender, target, struct.pack(">HHHHHH", 7, flags, 1, 0, 0, 0) + labels + b"\0\0\1\0\1")


def tcp(sender, target, sequence, flags=ACK, size=0, options=b"", offset=None, **more):
    (a, p), (b, q) = sender, target
    offset = 5 + len(options) // 4 if offset is None else offset
    head = struct.pack(">HHIIBBHHH", p, q, sequence % 2**32, 0, offset << 4, flags, 65535, 0, 0)
    return ipv4(6, a, b, head + options + b"x" * size, **more)


CLIENT, WEB = (HOME, 51000), (SERVER, 80)
THERE, BACK = f"{HOME}:51000 > {SERVER}:80", f"{SERVER}:80 > {HOME}:51000"


def there(sequence, flags=ACK, size=0, **more):
    return tcp(CLIENT, WEB, sequence, flags, size, **more)


def back(sequence, flags=ACK, size=0, **more):
    return tcp(WEB, CLIENT, sequence, flags, size, **more)


OPENING = [there(1000, SYN), back(5000, SYN | ACK), there(1001)]


def capture(frames, order="<", times=None):
    """The file with these frames, one a millisecond after the other."""
    data = struct.pack(order + "IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
    for i, frame in enumerate(frames):
        seconds, micros = times[i] if times else (1700000000, 1000 * i)
        data += struct.pack(order + "IIII", seconds, micros, len(frame), len(frame)) + frame
    return data


@pytest.fixture
def analyze(tmp_path):
    """Runs the program on these frames, or on the bytes of a file, and returns its lines."""

    def analyze(frames, routes=None, code=0):
        file = tmp_path / "saved.pcap"
        file.write_bytes(frames if isinstance(frames, bytes) else capture(frames))
        args = [file]
        if routes is not None:
            table = tmp_path / "routes.txt"
            table.write_text(routes)
            args.append(table)
        r = run(*args)
        assert r.returncode == code, r.stderr.decode()
        assert code == 0 or r.stderr != b"", "nothing was said on standard error"
        return r.stdout.decode().splitlines()

    return analyze


@pytest.fixture
def carried(analyze):
    """What the lines of these frames say, without the times."""
    return lambda *frames: [line.partition(" ")[2] for line in analyze(list(frames))[: len(frames)]]


def test_an_address_is_found(carried):
    asked, answered = arp(1, "02:00:00:00:00:0a", HOME, ROUTER), arp(2, "02:00:00:00:00:01", ROUTER, HOME)
    assert carried(asked, answered) == [
        "arp 192.0.2.10 asks for 192.0.2.1",
        "arp 192.0.2.1 is at 02:00:00:00:00:01",
    ]


def test_a_name_is_asked_for(carried):
    assert carried(dns("demo.test"), dns("a.long-name.example.com")) == [
        "dns 192.0.2.10 asks 192.0.2.53 for demo.test",
        "dns 192.0.2.10 asks 192.0.2.53 for a.long-name.example.com",
    ]


def test_a_connection_is_opened(analyze):
    assert analyze(OPENING) == [
        f"0.000000 tcp {THERE} SYN",
        f"0.001000 tcp {BACK} SYN-ACK",
        f"0.002000 tcp {THERE} ACK",
        f"{THERE} 0 bytes",
        f"{BACK} 0 bytes",
    ]


def test_twenty_bytes_that_come_twice_count_once(analyze):
    lines = analyze([*OPENING, there(1001, size=60), there(1041, size=40)])
    assert lines[3:] == [
        f"0.003000 tcp {THERE} ACK new 1001-1060",
        f"0.004000 tcp {THERE} ACK again 1041-1060 new 1061-1080",
        f"{THERE} 80 bytes",
        f"{BACK} 0 bytes",
    ]


def test_a_missing_segment_is_marked(analyze):
    whole = [*OPENING, back(5001, size=50), back(5051, size=50), back(5101, size=50), back(5101, size=50), back(5151, FIN | ACK)]
    assert analyze(whole)[-1] == f"{BACK} 150 bytes"
    del whole[4]
    assert analyze(whole)[-1] == f"{BACK} 100 bytes, missing 5051-5100"


def test_a_late_segment_closes_the_gap(analyze):
    lines = analyze([*OPENING, there(1011, size=10), there(1001, size=10), there(1031, size=10)])
    assert lines[4].endswith("ACK new 1001-1010")
    assert lines[-2] == f"{THERE} 30 bytes, missing 1021-1030"


def test_what_is_missing_at_the_start_and_before_the_end(analyze):
    lines = analyze([there(1000, SYN), there(1011, size=10), there(1041, FIN | ACK)])
    assert lines[2] == f"0.002000 tcp {THERE} FIN-ACK"
    assert lines[-2] == f"{THERE} 10 bytes, missing 1001-1010 1021-1040"


def test_syn_and_fin_with_data(analyze):
    lines = analyze([there(1000, SYN | FIN | ACK, 5)])
    assert lines == [f"0.000000 tcp {THERE} SYN-FIN-ACK new 1001-1005", f"{THERE} 5 bytes", f"{BACK} 0 bytes"]


def test_the_sequence_numbers_begin_again_at_zero(analyze):
    lines = analyze([there(2**32 - 6, SYN), there(2**32 - 5, size=10), there(3, size=10)])
    assert lines[1:4] == [
        f"0.001000 tcp {THERE} ACK new 4294967291-4",
        f"0.002000 tcp {THERE} ACK again 3-4 new 5-12",
        f"{THERE} 18 bytes",
    ]


def test_two_connections_at_the_same_time(analyze):
    second = (HOME, 51001)
    lines = analyze([there(1000, size=5), tcp(second, WEB, 1000, size=7), back(9, size=3), tcp(WEB, second, 9, size=4)])
    assert lines[1] == f"0.001000 tcp {HOME}:51001 > {SERVER}:80 ACK new 1000-1006"
    assert lines[4:] == [
        f"{THERE} 5 bytes",
        f"{BACK} 3 bytes",
        f"{HOME}:51001 > {SERVER}:80 7 bytes",
        f"{SERVER}:80 > {HOME}:51001 4 bytes",
    ]


def test_filling_and_options_are_no_data(analyze):
    stamps = b"\1\1\x08\x0a" + b"\0" * 8
    lines = analyze([there(1001) + b"\0" * 6, there(1001, size=5, options=stamps), there(1006, size=5, options=stamps) + b"\0" * 6])
    assert lines[0] == f"0.000000 tcp {THERE} ACK"
    assert lines[3] == f"{THERE} 10 bytes"
    with_ip_options = ipv4(6, HOME, SERVER, struct.pack(">HHIIBBHHH", 51000, 80, 1, 0, 0x50, PSH | ACK, 0, 0, 0) + b"abc", b"\1\1\1\0")
    assert analyze([with_ip_options])[0] == f"0.000000 tcp {THERE} ACK new 1-3"


def test_everything_else_is_other(carried):
    assert carried(
        ether(0x86DD, b"\x60" + b"\0" * 45),  # IPv6
        ipv4(1, HOME, SERVER, b"\x08\0\xf7\xff\0\0\0\0"),  # a ping
        udp((HOME, 40000), (SERVER, 123), b"\x23" + b"\0" * 47),
        dns("demo.test", flags=0x8180, sender=(NAMES, 53), target=(HOME, 40000)),
        there(1001, size=8, field=0x2000),  # the first fragment
        ipv4(17, HOME, NAMES, b"a later fragment", field=0x0002),
        arp(3, "02:00:00:00:00:0a", HOME, ROUTER),
    ) == ["other"] * 7


def test_a_fragment_belongs_to_no_connection(analyze):
    assert analyze([there(1001, size=8, field=0x2000)]) == ["0.000000 other"]


def test_a_frame_that_is_cut_off_is_unreadable(carried):
    whole = there(1001, size=5)
    question = dns("demo.test")
    assert carried(whole[:-1], whole[:33], whole[:20], whole[:13], b"", question[:-1], arp(1, "02:00:00:00:00:0a", HOME, ROUTER)[:41], whole) == [
        *["unreadable"] * 7,
        f"tcp {THERE} ACK new 1001-1005",
    ]


def test_a_part_that_contradicts_itself_is_unreadable(carried):
    long_name = struct.pack(">HHHHHH", 7, 0x0100, 1, 0, 0, 0) + b"\4demo\x3ftest"
    assert carried(
        there(1001, size=5, broken=True),  # the checksum of IPv4
        there(1001, size=5, total=19),
        there(1001, size=5, total=1500),
        there(1001, size=5, offset=4),
        there(1001, size=5, offset=15),
        udp((HOME, 40000), (NAMES, 53), b"", length=7),
        udp((HOME, 40000), (NAMES, 53), b"abc", length=12),
        udp((HOME, 40000), (NAMES, 53), long_name),
    ) == ["unreadable"] * 8


def test_unreadable_segments_do_not_count(analyze):
    lines = analyze([there(1000, size=10), there(1010, size=10, broken=True), there(1020, size=10)])
    assert lines[-2] == f"{THERE} 20 bytes, missing 1010-1019"


def test_time_begins_with_the_first_record(analyze):
    other = ether(0x86DD, b"")
    data = capture([other] * 4, times=[(99, 999990), (99, 999999), (100, 5), (3700, 0)])
    assert analyze(data) == ["0.000000 other", "0.000009 other", "0.000015 other", "3600.000010 other"]


def test_a_file_from_a_machine_with_the_other_byte_order(analyze):
    lines = analyze(capture(OPENING, ">"))
    assert lines[1] == f"0.001000 tcp {BACK} SYN-ACK"
    assert lines == analyze(capture(OPENING, "<"))


def test_the_table_of_routes_explains_the_next_hop(analyze):
    routes = f"0.0.0.0/0 via {ROUTER}\n192.0.2.0/24 direct\n"
    frames = [dns("demo.test"), *OPENING, dns("demo.test"), tcp((HOME, 51001), WEB, 1, SYN)]
    assert analyze(frames, routes)[-2:] == ["192.0.2.53 directly", "203.0.113.7 through 192.0.2.1"]
    assert len(analyze(frames, routes)) == len(frames) + 4 + 2
    assert analyze(frames, "192.0.2.0/24 direct\n")[-1] == "no route to 203.0.113.7"


def test_a_file_that_ends_inside_a_record(analyze):
    data = capture([*OPENING, there(1001, size=60)])
    lines = analyze(data[:-1], code=1)
    assert len(lines) == 5
    assert lines[-2] == f"{THERE} 0 bytes"


def test_an_empty_capture_and_none(analyze):
    assert analyze([]) == []
    assert analyze(b"\x0a\x0d\x0d\x0a" + b"\0" * 60, code=1) == []
