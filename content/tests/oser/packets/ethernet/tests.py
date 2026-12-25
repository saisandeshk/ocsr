import struct

from serving import run


def mac(n):
    return bytes([2, 0, 0, 0, 0, n])


def arp(kind, sender, target):
    """A frame from the host 192.0.2.<sender>, whose hardware address ends with the same number, to 192.0.2.<target>."""
    asks = kind == "asks"
    head = (b"\xff" * 6 if asks else mac(target)) + mac(sender) + b"\x08\x06"
    ip = b"\xc0\0\2"
    to = b"\0" * 6 if asks else mac(target)
    return head + struct.pack(">HHBBH", 1, 0x0800, 6, 4, 1 if asks else 2) + mac(sender) + ip + bytes([sender]) + to + ip + bytes([target])


def record(frame):
    return struct.pack("<IIII", 0, 0, len(frame), len(frame)) + frame


def analyze(tmp_path, data):
    file = tmp_path / "saved.pcap"
    file.write_bytes(data)
    r = run(file)
    return r.returncode, r.stdout.decode(), r.stderr.decode()


def capture(*frames):
    return struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1) + b"".join(map(record, frames))


def test_a_question_and_its_answer(tmp_path):
    code, out, _ = analyze(tmp_path, capture(arp("asks", 1, 7), arp("answers", 7, 1)))
    assert out == "192.0.2.1 asks for 192.0.2.7\n192.0.2.7 is at 02:00:00:00:00:07\n"
    assert code == 0


def test_a_question_without_an_answer(tmp_path):
    frames = [arp("asks", 1, 7), arp("asks", 1, 9), arp("answers", 7, 1), arp("asks", 1, 9)]
    _, out, _ = analyze(tmp_path, capture(*frames))
    assert out.splitlines() == [
        "192.0.2.1 asks for 192.0.2.7",
        "192.0.2.1 asks for 192.0.2.9",
        "192.0.2.7 is at 02:00:00:00:00:07",
        "192.0.2.1 asks for 192.0.2.9",
        "no answer to 192.0.2.1 from 192.0.2.9",
    ]


def test_an_answer_to_one_host_does_not_answer_another(tmp_path):
    _, out, _ = analyze(tmp_path, capture(arp("asks", 1, 7), arp("asks", 2, 7), arp("answers", 7, 2)))
    assert out.splitlines()[3:] == ["no answer to 192.0.2.1 from 192.0.2.7"]


def test_a_reply_before_the_question_does_not_answer_it(tmp_path):
    _, out, _ = analyze(tmp_path, capture(arp("answers", 7, 1), arp("asks", 1, 7)))
    assert out.splitlines()[2:] == ["no answer to 192.0.2.1 from 192.0.2.7"]


def test_other_frames_are_passed_over(tmp_path):
    other = mac(1) + mac(2) + b"\x08\0" + b"E" * 46
    code, out, _ = analyze(tmp_path, capture(other, arp("answers", 7, 1), other[:3]))
    assert out == "192.0.2.7 is at 02:00:00:00:00:07\n"
    assert code == 0


def test_a_file_that_ends_inside_a_record_is_reported(tmp_path):
    code, out, err = analyze(tmp_path, capture(arp("answers", 7, 1), arp("asks", 1, 7))[:-1])
    assert out == "192.0.2.7 is at 02:00:00:00:00:07\n"
    assert err != ""
    assert code == 1


def test_what_is_no_capture_is_reported(tmp_path):
    code, out, err = analyze(tmp_path, b"This is a letter and no capture.\n")
    assert (code, out) == (1, "")
    assert err != ""
    r = run(tmp_path / "nothing.pcap")
    assert r.returncode == 1
    assert r.stderr != b""
