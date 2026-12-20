import pytest

from vn_eport_kit.invoice_split import parse_vnd_int, split_by_weights


@pytest.mark.parametrize("value", [100001, "100001.00", "100001,00",
                                   "100.001,00", "100,001.00", "100.001"])
def test_parse(value):
    assert parse_vnd_int(value) == 100001


@pytest.mark.parametrize("value", ["1.01", "1,10", "1,234,00", "-1", "", 1.5, True])
def test_invalid(value):
    with pytest.raises(ValueError):
        parse_vnd_int(value)


def test_exact_split():
    assert split_by_weights(2, [1, 1, 1]) == [1, 1, 0]
    assert split_by_weights(1, [1, 2]) == [0, 1]
    for total in [0, 1, 100001, 10**30 + 1]:
        shares = split_by_weights(total, [0, 7, 11, 5])
        assert shares[0] == 0
        assert sum(shares) == total


@pytest.mark.parametrize("weights", [[], [0], [1, -1], [0.5]])
def test_invalid_weights(weights):
    with pytest.raises(ValueError):
        split_by_weights(10, weights)
