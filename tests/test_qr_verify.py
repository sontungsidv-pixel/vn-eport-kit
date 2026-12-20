import pytest

from vn_eport_kit.qr_verify import crc16, verify_qr

REF = "DEMO1234567"
BODY = "0002015303704540610000162150511DEMO12345676304"


def test_crc_and_matching():
    assert crc16("123456789") == "29B1"
    qr = BODY + crc16(BODY)
    assert verify_qr(qr, 100001, REF)
    assert not verify_qr(qr, 100002, REF)
    assert not verify_qr(qr, 100001, "DEMO-OTHER")
    assert not verify_qr(BODY + "FFFF", 100001, REF)


@pytest.mark.parametrize("body", [
    BODY.replace("704", "840"), BODY.replace("6215", "6214"),
    BODY.replace("5406", "54061111115406"), BODY.replace("0511", "0510"),
    BODY.replace("06100001", "09100001.01"), "6304",
])
def test_reject_even_with_valid_crc(body):
    assert not verify_qr(body + crc16(body), 100001, REF)
