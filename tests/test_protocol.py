from unittest.mock import Mock, patch

import pytest
import requests

from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse as R


@pytest.mark.parametrize("value", [0, -1, 1234567890123, 0.0, 3.25, "a|b", None])
def test_round_trip(value):
    result = R.from_string(R(0, value).to_result_string())
    assert result.code == 0
    assert result.body == value
    assert type(result.body) is type(value)


@pytest.mark.parametrize("raw", ["", "-1", "a", "0|1", "0|2|!", "0|2|AAAA", "0|9|a"])
def test_invalid_response(raw):
    result = R.from_string(raw)
    assert result.code == R.UNDEFINED_ERROR
    assert result.body == raw


def test_nested_exception():
    error = OperationException(R.from_string("4|3|5|1|detail"))
    assert error.to_result_string() == "4|3|5|1|detail"
    assert "detail" in str(error)


def test_zero_session():
    auth, data = Mock(), Mock()
    auth.register.return_value = R(R.SUCCEED, 0)
    auth.logout.return_value = R(R.SUCCEED)
    client = Client(auth, data)
    account = client.register("user", "sample")
    assert account.active_session == 0
    assert client.logout(account)
    auth.logout.assert_called_once_with("user", 0)
    assert account.get_balance().code == R.NOT_LOGGED
    data.get_balance.assert_not_called()
    assert client.get_account_manager().get_exceptions() == []


def test_timeout():
    with patch("requests.post", side_effect=requests.Timeout) as post:
        result = ApiClient("https://example.org").deposit("user", 0, 1.0)
    assert result.code == R.CONNECTION_ERROR
    post.assert_called_once_with(
        "https://example.org/account/deposit",
        json={"login": "user", "session": 0, "amount": 1.0},
        timeout=(3, 10),
    )


def test_ping_retries():
    with patch("socket.create_connection", side_effect=OSError) as connect:
        assert not ApiClient("http://localhost:7000").ping("localhost", 2)
    assert connect.call_count == 3
