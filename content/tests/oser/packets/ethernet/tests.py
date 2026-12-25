import pytest
from packets import arp, ethernet, ip, ipv4, pcap, udp
from serving import fail, run

A, B, C, ALL, NONE = "02:00:00:00:00:01", "02:00:00:00:00:07", "02:00:00:00:00:09", "ff:ff:ff:ff:ff:ff", "00:00:00:00:00:00"
ASK = ethernet(A, ALL, 0x0806, arp(1, A, "192.0.2.1", NONE, "192.0.2.7"))
REPLY = ethernet(B, A, 0x0806, arp(2, B, "192.0.2.7", A, "192.0.2.1"))
OTHER = ethernet(A, B, 0x0800, ipv4("192.0.2.1", "192.0.2.7", 17, udp(50000, 53, b"hello")))
ASKS = "who has 192.0.2.7, tell 192.0.2.1 at 02:00:00:00:00:01"
REPLIES = "192.0.2.7 is at 02:00:00:00:00:07, answer to"


@pytest.fixture
def shows(tmp_path):
    def shows(file, *lines, status=0):
        """For this capture, the program prints these lines. {t} is the time of the first record, and each has one ms more."""
        (tmp_path / "test.pcap").write_bytes(file)
        r = run(tmp_path / "test.pcap")
        want = "".join(f"{number} 1700000000.{(number - 1) * 1000:06d} {text}\n" for number, text in lines)
        got = r.stdout.decode(errors="replace")
        if got != want:
            fail(f"The program should print\n{want or '(nothing)'}\nbut it prints\n{got or '(nothing)'}")
        if r.returncode != status:
            fail(f"The program ended with status {r.returncode} instead of {status}. On standard error: {r.stderr.decode(errors='replace') or 'nothing'}")
        if status and not r.stderr:
            fail("There should be a message on standard error.")

    return shows


def test_a_request(shows):
    shows(pcap(ASK), (1, ASKS))


def test_a_request_and_its_reply(shows):
    shows(pcap(ASK, REPLY), (1, ASKS), (2, REPLIES + " 1"))


def test_a_capture_without_records(shows):
    shows(pcap())


def test_other_frames_get_no_line_but_count(shows):
    shows(pcap(OTHER, ASK, OTHER, OTHER, REPLY), (2, ASKS), (5, REPLIES + " 2"))


def test_a_reply_that_nobody_asked_for(shows):
    shows(pcap(REPLY, ASK), (1, REPLIES + " nothing"), (2, ASKS))


def test_a_reply_answers_the_last_request_for_its_address(shows):
    shows(pcap(ASK, ASK, REPLY), (1, ASKS), (2, ASKS), (3, REPLIES + " 2"))


def test_a_reply_does_not_answer_a_question_for_another_address(shows):
    ask = ethernet(A, ALL, 0x0806, arp(1, A, "192.0.2.1", NONE, "192.0.2.9"))
    shows(pcap(ASK, ask, REPLY), (1, ASKS), (2, ASKS.replace(".7", ".9")), (3, REPLIES + " 1"))


def test_a_reply_does_not_answer_the_question_of_another_host(shows):
    ask = ethernet(C, ALL, 0x0806, arp(1, C, "192.0.2.9", NONE, "192.0.2.7"))
    shows(pcap(ASK, ask, REPLY), (1, ASKS), (2, f"who has 192.0.2.7, tell 192.0.2.9 at {C}"), (3, REPLIES + " 1"))


def test_two_hosts_can_answer_one_request(shows):
    second = ethernet(C, A, 0x0806, arp(2, C, "192.0.2.7", A, "192.0.2.1"))
    shows(pcap(ASK, REPLY, second), (1, ASKS), (2, REPLIES + " 1"), (3, f"192.0.2.7 is at {C}, answer to 1"))


def test_the_addresses_are_those_inside_the_message(shows):
    ask = ethernet("02:aa:bb:cc:dd:ee", ALL, 0x0806, arp(1, "f0:9e:80:0a:00:ff", "10.0.200.255", NONE, "0.1.2.3"))
    shows(pcap(ask), (1, "who has 0.1.2.3, tell 10.0.200.255 at f0:9e:80:0a:00:ff"))


def test_a_file_from_a_machine_with_the_other_byte_order(shows):
    shows(pcap(ASK, REPLY, order=">"), (1, ASKS), (2, REPLIES + " 1"))


def test_a_message_without_the_filling_behind_it(shows):
    shows(pcap(ASK[:42], REPLY[:42]), (1, ASKS), (2, REPLIES + " 1"))


def test_a_frame_that_was_captured_in_part(shows):
    for size in (41, 30, 14):
        shows(pcap((ASK[:size], 60), REPLY), (1, "incomplete"), (2, REPLIES + " nothing"))


def test_a_frame_that_ends_in_its_ethernet_header(shows):
    for size in (13, 12, 1, 0):
        shows(pcap((ASK[:size], 60), ASK), (1, "incomplete"), (2, ASKS))


def test_all_that_matters_of_a_long_frame_was_captured(shows):
    shows(pcap((ASK[:42], 60), (OTHER[:14], 1500)), (1, ASKS))


def test_arp_for_other_addresses_or_operations(shows):
    other = [arp(1, A, "192.0.2.1", NONE, "192.0.2.7", **change) for change in ({"hardware": 6}, {"protocol": 0x86DD}, {"lengths": (8, 4)}, {"lengths": (6, 5)})]
    other += [arp(operation, A, "192.0.2.1", NONE, "192.0.2.7") for operation in (0, 3, 257)]
    shows(pcap(*(ethernet(A, ALL, 0x0806, message) for message in other)), *((i, "other ARP") for i in range(1, 8)))


def test_a_file_that_ends_inside_a_record(shows):
    file = pcap(ASK, REPLY)
    for missing in (1, 59, 60, 61, 75):
        shows(file[:-missing], (1, ASKS), status=1)


def test_a_record_with_a_length_that_makes_no_sense(shows):
    file = pcap(ASK, REPLY)
    shows(file[: 24 + 76 + 8] + b"\xff\xff\xff\xff" + file[24 + 76 + 12 :], (1, ASKS), status=1)


def test_a_file_that_is_no_classic_capture(shows):
    for file in (b"", b"hello\n", pcap(ASK)[:23], pcap(ASK, magic=0x0A0D0D0A), pcap(ASK, magic=0xA1B2C3D5), bytes(100)):
        shows(file, status=2)


def test_a_capture_without_ethernet(shows):
    shows(pcap(ip("127.0.0.1") * 20, link=0), status=2)
    shows(pcap(ASK, link=101, order=">"), status=2)


def test_a_file_that_is_not_there(tmp_path):
    r = run(tmp_path / "nothing.pcap")
    assert (r.returncode, r.stdout) == (2, b"")
