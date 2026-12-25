import struct

import pytest
from packets import START, arp, ethernet, ipv4, mac, pcap, question, tcp, udp
from serving import fail, run

ME, GATE, NAMES, WEB = "192.0.2.7", "192.0.2.1", "198.51.100.53", "203.0.113.80"
MINE, ITS, ALL, NONE = "02:00:00:00:00:07", "02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", "00:00:00:00:00:00"
ROUTES = "0.0.0.0/0 192.0.2.1 eth0\n192.0.2.0/24 direct eth0\n"


def at(micros, frame):
    return micros, frame


def packet(source, to, protocol, payload, **more):
    return ethernet(MINE if source == ME else ITS, ITS if source == ME else MINE, 0x0800, ipv4(source, to, protocol, payload, **more))


def out(number, flags="A", data=b"", port=51000, **more):
    return packet(ME, WEB, 6, tcp(port, 80, number, flags, data, **more))


def back(number, flags="A", data=b"", port=51000):
    return packet(WEB, ME, 6, tcp(80, port, number, flags, data))


def ask(message, port=50000):
    return packet(ME, NAMES, 17, udp(port, 53, message))


OUT, BACK = "tcp 192.0.2.7:51000 > 203.0.113.80:80", "tcp 203.0.113.80:80 > 192.0.2.7:51000"
TOTAL_OUT, TOTAL_BACK = OUT.replace("tcp", "total"), BACK.replace("tcp", "total")
NOTHING_BACK = TOTAL_BACK + " 0 bytes, missing nothing"
VISIT = [
    at(0, ethernet(MINE, ALL, 0x0806, arp(1, MINE, ME, NONE, GATE))),
    at(420, ethernet(ITS, MINE, 0x0806, arp(2, ITS, GATE, MINE, ME))),
    at(1000, ask(question("example.org"))),
    at(21000, packet(NAMES, ME, 17, udp(53, 50000, question("example.org", flags=0x8180) + bytes(16)))),
    at(22000, out(1000, "S")),
    at(42000, back(5000, "SA")),
    at(42100, out(1001)),
    at(43000, out(1001, "PA", b"g" * 80)),
    at(63000, out(1061, "PA", b"g" * 20)),
]


@pytest.fixture
def shows(tmp_path):
    def shows(records, *want, routes=None, status=0, cut=0):
        """For these records, which are frames or pairs of a time and a frame, the program prints these lines."""
        file = pcap()
        for i, record in enumerate(records):
            time, frame = record if isinstance(record, tuple) and isinstance(record[0], int) else (i * 1000, record)
            captured, length = frame if isinstance(frame, tuple) else (frame, len(frame))
            file += struct.pack("<IIII", *divmod(START + time, 1000000), len(captured), length) + captured
        (tmp_path / "test.pcap").write_bytes(file[: len(file) - cut])
        args = [tmp_path / "test.pcap"]
        if routes is not None:
            (tmp_path / "routes.txt").write_text(routes)
            args.append(tmp_path / "routes.txt")
        r = run(*args)
        text = r.stdout.decode(errors="replace")
        got = text.splitlines()
        for i in range(max(len(want), len(got))):
            line, wanted = got[i] if i < len(got) else "(nothing)", want[i] if i < len(want) else "(nothing)"
            if line != wanted:
                fail(f"Line {i + 1} should be\n{wanted}\nbut it is\n{line}\nThe whole output:\n{text}")
        if r.returncode != status:
            fail(f"The program ended with status {r.returncode} instead of {status}. On standard error: {r.stderr.decode(errors='replace') or 'nothing'}")

    return shows


def test_asking_for_a_hardware_address(shows):
    shows(VISIT[:2], "0.000000 arp who has 192.0.2.1, tell 192.0.2.7", "0.000420 arp 192.0.2.1 is at 02:00:00:00:00:01")


def test_a_dns_question(shows):
    shows([ask(question("example.org"))], "0.000000 dns 192.0.2.7:50000 > 198.51.100.53:53 asks for example.org, type 1")
    shows([ask(question("a.b.Mail-1.example", kind=28), port=9)], "0.000000 dns 192.0.2.7:9 > 198.51.100.53:53 asks for a.b.Mail-1.example, type 28")


def test_other_datagrams(shows):
    shows(
        [packet(ME, WEB, 17, udp(50000, 9999, b"hello")), packet(NAMES, ME, 17, udp(53, 50000, question("example.org", flags=0x8180))), packet(ME, NAMES, 17, udp(50000, 53, question("example.org", flags=0x8000)))],
        "0.000000 udp 192.0.2.7:50000 > 203.0.113.80:9999 5 bytes",
        "0.001000 udp 198.51.100.53:53 > 192.0.2.7:50000 29 bytes",
        "0.002000 udp 192.0.2.7:50000 > 198.51.100.53:53 29 bytes",
    )


def test_the_opening_of_a_connection(shows):
    shows(
        [out(1000, "S"), back(5000, "SA"), out(1001)],
        f"0.000000 {OUT} SYN",
        f"0.001000 {BACK} SYN ACK",
        f"0.002000 {OUT} ACK",
        TOTAL_OUT + " 0 bytes, missing nothing",
        NOTHING_BACK,
    )


def test_the_visit_of_the_exercise(shows):
    shows(
        VISIT,
        "0.000000 arp who has 192.0.2.1, tell 192.0.2.7",
        "0.000420 arp 192.0.2.1 is at 02:00:00:00:00:01",
        "0.001000 dns 192.0.2.7:50000 > 198.51.100.53:53 asks for example.org, type 1",
        "0.021000 udp 198.51.100.53:53 > 192.0.2.7:50000 45 bytes",
        f"0.022000 {OUT} SYN",
        f"0.042000 {BACK} SYN ACK",
        f"0.042100 {OUT} ACK",
        f"0.043000 {OUT} ACK, 1001-1080 new",
        f"0.063000 {OUT} ACK, 1061-1080 again",
        TOTAL_OUT + " 80 bytes, missing nothing",
        NOTHING_BACK,
        "route 198.51.100.53 via 192.0.2.1 eth0",
        "route 192.0.2.7 direct eth0",
        "route 203.0.113.80 via 192.0.2.1 eth0",
        routes=ROUTES,
    )


def test_a_middle_segment_is_missing_and_another_comes_twice(shows):
    shows(
        [out(1000, "S"), out(1001, "A", b"a" * 50), out(1101, "A", b"c" * 50), out(1101, "A", b"c" * 50), out(1151, "FA")],
        f"0.000000 {OUT} SYN",
        f"0.001000 {OUT} ACK, 1001-1050 new",
        f"0.002000 {OUT} ACK, 1101-1150 new",
        f"0.003000 {OUT} ACK, 1101-1150 again",
        f"0.004000 {OUT} FIN ACK",
        TOTAL_OUT + " 100 bytes, missing 1051-1100",
        NOTHING_BACK,
    )


def test_the_first_and_the_last_data_are_missing(shows):
    shows(
        [out(1000, "S"), out(1011, "A", b"b" * 10), out(1031, "FA")],
        f"0.000000 {OUT} SYN",
        f"0.001000 {OUT} ACK, 1011-1020 new",
        f"0.002000 {OUT} FIN ACK",
        TOTAL_OUT + " 10 bytes, missing 1001-1010 1021-1030",
        NOTHING_BACK,
    )


def test_data_and_fin_in_one_segment(shows):
    shows(
        [out(4294967290, "FPA", b"x" * 10), out(0, "A", b"x" * 4)],
        f"0.000000 {OUT} FIN ACK, 4294967290-3 new",
        f"0.001000 {OUT} ACK, 0-3 again",
        TOTAL_OUT + " 10 bytes, missing nothing",
        NOTHING_BACK,
    )


def test_a_reset(shows):
    shows([back(0, "RA")], f"0.000000 {BACK} RST ACK", NOTHING_BACK, TOTAL_OUT + " 0 bytes, missing nothing")


def test_two_conversations_and_both_directions(shows):
    other = OUT.replace("51000", "51001"), BACK.replace("51000", "51001")
    shows(
        [back(500, "A", b"b" * 3), out(500, "A", b"a" * 2, port=51001), out(500, "A", b"o"), back(503, "A", b"b" * 4), back(500, "A", b"b" * 5, port=51001)],
        f"0.000000 {BACK} ACK, 500-502 new",
        f"0.001000 {other[0]} ACK, 500-501 new",
        f"0.002000 {OUT} ACK, 500-500 new",
        f"0.003000 {BACK} ACK, 503-506 new",
        f"0.004000 {other[1]} ACK, 500-504 new",
        TOTAL_BACK + " 7 bytes, missing nothing",
        TOTAL_OUT + " 1 bytes, missing nothing",
        other[0].replace("tcp", "total") + " 2 bytes, missing nothing",
        other[1].replace("tcp", "total") + " 5 bytes, missing nothing",
    )


def test_the_order_is_that_of_the_time(shows):
    shows(
        [at(2000100, out(1011, "A", b"b" * 10)), at(999999, out(1001, "A", b"a" * 10)), at(2000100, out(1011, "A", b"b" * 12)), at(1000001, out(1005, "A", b"a" * 10))],
        f"0.000000 {OUT} ACK, 1001-1010 new",
        f"0.000002 {OUT} ACK, 1005-1010 again, 1011-1014 new",
        f"1.000101 {OUT} ACK, 1011-1014 again, 1015-1020 new",
        f"1.000101 {OUT} ACK, 1011-1020 again, 1021-1022 new",
        TOTAL_OUT + " 22 bytes, missing nothing",
        NOTHING_BACK,
    )


def test_the_filling_of_a_short_frame_is_no_data(shows):
    shows([out(1001, "A", b"x")], f"0.000000 {OUT} ACK, 1001-1001 new", TOTAL_OUT + " 1 bytes, missing nothing", NOTHING_BACK)


def test_options_in_both_headers(shows):
    segment = tcp(51000, 80, 1001, "A", b"hello", options=b"\1" * 12)
    shows([packet(ME, WEB, 6, segment, options=b"\1" * 8)], f"0.000000 {OUT} ACK, 1001-1005 new", TOTAL_OUT + " 5 bytes, missing nothing", NOTHING_BACK)


def test_data_that_were_not_captured_to_the_end(shows):
    whole = out(1001, "A", b"x" * 1000)
    shows([(whole[:96], len(whole)), (whole[:54], len(whole))], f"0.000000 {OUT} ACK, 1001-2000 new", f"0.001000 {OUT} ACK, 1001-2000 again", TOTAL_OUT + " 1000 bytes, missing nothing", NOTHING_BACK)


def test_other_protocols_and_fragments(shows):
    shows(
        [packet(ME, WEB, 1, b"\x08\0\0\0ping"), packet(ME, WEB, 6, tcp(51000, 80, 1001, "A"), fragment=0x2000), packet(ME, WEB, 17, b"the last part", fragment=0x00B9)],
        "0.000000 ip 192.0.2.7 > 203.0.113.80 protocol 1",
        "0.001000 ip 192.0.2.7 > 203.0.113.80 fragment",
        "0.002000 ip 192.0.2.7 > 203.0.113.80 fragment",
    )


def test_other_frames_get_no_line_but_the_time_goes_on(shows):
    six = ethernet(MINE, ITS, 0x86DD, bytes(40))
    shows([out(1000, "S"), six, out(1000, "S")], f"0.000000 {OUT} SYN", f"0.002000 {OUT} SYN", TOTAL_OUT + " 0 bytes, missing nothing", NOTHING_BACK)


def test_layers_that_are_cut(shows):
    whole = out(1001, "A", b"x" * 1000)
    datagram = packet(ME, WEB, 17, udp(50000, 9999, b"x" * 100))
    ask = ethernet(MINE, ALL, 0x0806, arp(1, MINE, ME, NONE, GATE))
    shows(
        [(whole[:13], 1054), (ask[:41], 60), (whole[:33], 1054), (whole[:53], 1054), (datagram[:41], 142), (datagram[:141], 142)],
        "0.000000 frame cannot be read",
        "0.001000 arp cannot be read",
        "0.002000 ip cannot be read",
        "0.003000 tcp 192.0.2.7 > 203.0.113.80 cannot be read",
        "0.004000 udp 192.0.2.7 > 203.0.113.80 cannot be read",
        "0.005000 udp 192.0.2.7 > 203.0.113.80 cannot be read",
    )


def test_headers_that_make_no_sense(shows):
    segment = bytearray(tcp(51000, 80, 1001, "A", b"hello"))
    segment[12] = 0xF0
    shows(
        [ethernet(MINE, ALL, 0x0806, arp(1, MINE, ME, NONE, GATE, hardware=6)), packet(ME, WEB, 6, tcp(51000, 80, 1, "S"), broken=True), packet(ME, WEB, 6, bytes(segment)), packet(ME, WEB, 17, udp(50000, 9999, b"hi", length=7))],
        "0.000000 arp cannot be read",
        "0.001000 ip cannot be read",
        "0.002000 tcp 192.0.2.7 > 203.0.113.80 cannot be read",
        "0.003000 udp 192.0.2.7 > 203.0.113.80 cannot be read",
    )


def test_dns_questions_that_make_no_sense(shows):
    good = question("example.org")
    bad = [good[:11], good[:12], good[:20], good[:-1], good[:12] + b"\x3f" + good[13:], good[:12] + b"\xc0\x0c" + good[-4:], b"\0\1\1\0" + bytes(8) + good[12:]]
    shows([ask(message) for message in bad], *(f"0.{i * 1000:06d} dns 192.0.2.7:50000 > 198.51.100.53:53 cannot be read" for i in range(len(bad))))


def test_routes(shows):
    records = [packet(ME, to, 1, b"ping") for to in ("192.0.2.9", "10.1.2.3", "10.1.200.3", WEB, "192.0.2.9")] + [packet(ME, "10.9.9.9", 17, b"part", fragment=5), out(1, "S")]
    shows(
        records,
        *(f"0.{i * 1000:06d} ip 192.0.2.7 > {to} protocol 1" for i, to in enumerate(("192.0.2.9", "10.1.2.3", "10.1.200.3", WEB, "192.0.2.9"))),
        "0.005000 ip 192.0.2.7 > 10.9.9.9 fragment",
        f"0.006000 {OUT} SYN",
        TOTAL_OUT + " 0 bytes, missing nothing",
        NOTHING_BACK,
        "route 192.0.2.9 direct eth0",
        "route 10.1.2.3 via 192.0.2.2 eth0",
        "route 10.1.200.3 direct tun3",
        "route 203.0.113.80 nowhere",
        "route 10.9.9.9 via 192.0.2.2 eth0",
        routes="10.0.0.0/8 192.0.2.2 eth0\n10.1.128.0/17 direct tun3\n192.0.2.0/24 direct eth0\n",
    )


def test_a_file_that_ends_inside_a_record(shows):
    shows([out(1000, "S"), out(1001)], f"0.000000 {OUT} SYN", TOTAL_OUT + " 0 bytes, missing nothing", NOTHING_BACK, "route 203.0.113.80 via 192.0.2.1 eth0", routes=ROUTES, status=1, cut=1)


def test_a_capture_without_records(shows):
    shows([])


def test_files_that_are_no_capture_of_ethernet_frames(tmp_path):
    for i, file in enumerate((b"hello", pcap(mac(MINE), link=113), pcap(mac(MINE), magic=0x0A0D0D0A))):
        (tmp_path / f"{i}.pcap").write_bytes(file)
        r = run(tmp_path / f"{i}.pcap")
        assert (r.returncode, r.stdout) == (2, b"")
