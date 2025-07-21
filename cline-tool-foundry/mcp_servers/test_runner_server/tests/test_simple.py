import pytest


def test_addition():
    assert 1 + 1 == 2


def test_subtraction():
    assert 5 - 3 == 2


@pytest.mark.xfail
def test_failing():
    assert 5 * 5 == 20


@pytest.mark.skip(reason="Not implemented yet")
def test_skipped():
    pass
