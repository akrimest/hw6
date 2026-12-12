import pytest
from unittest import mock
from ru.hse.OperationException import OperationException
from ru.hse.client.Client import Client
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse as R


class TestServerlessClientIntegrationData:
    def setup_method(self):
        self.data_source = mock.create_autospec(IAccountDataSource)
        self.auth_source = mock.create_autospec(IAuthorizationSource)

    def test_client_get_balance_correct_success(self):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        start_balance = 0.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.data_source.get_balance.return_value = R(R.SUCCEED, start_balance)
        client = Client(self.auth_source, self.data_source)
        a = client.login(correct_login, correct_password)
        ret_balance = Client.get_balance(a)
        assert start_balance == ret_balance

    def test_client_get_balance_local_not_logged_exceptions(self):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        start_balance = 0.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.auth_source.logout.return_value = R(R.SUCCEED, None)
        self.data_source.get_balance.return_value = R(R.NOT_LOGGED, start_balance)
        client = Client(self.auth_source, self.data_source)
        a = client.login(correct_login, correct_password)
        client.logout(a)
        with pytest.raises(OperationException) as excinfo:
            Client.get_balance(a)
        exc = excinfo.value
        assert exc.response is not None
        assert exc.response.code == R.NOT_LOGGED

    @pytest.mark.parametrize(
        "exception_code", [R.NOT_LOGGED, R.CONNECTION_ERROR, R.UNDEFINED_ERROR]
    )
    def test_client_get_balance_exceptions(self, exception_code):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        start_balance = 0.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.data_source.get_balance.return_value = R(exception_code, start_balance)
        client = Client(self.auth_source, self.data_source)
        a = client.login(correct_login, correct_password)
        with pytest.raises(OperationException) as excinfo:
            Client.get_balance(a)
        exc = excinfo.value
        assert exc.response is not None
        assert exc.response.code == exception_code

    def test_client_deposit_correct_success(self):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        delta_correct_deposit = 100.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.data_source.deposit.return_value = R(R.SUCCEED, delta_correct_deposit)
        client = Client(self.auth_source, self.data_source)
        a = client.login(correct_login, correct_password)
        ret_balance = client.deposit(a, delta_correct_deposit)
        assert ret_balance == delta_correct_deposit

    def test_client_deposit_correct_get_balance_test_success(self):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        delta_correct_deposit = 100.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.data_source.deposit.return_value = R(R.SUCCEED, delta_correct_deposit)
        self.data_source.get_balance.return_value = R(R.SUCCEED, delta_correct_deposit)
        client = Client(self.auth_source, self.data_source)
        a = client.login(correct_login, correct_password)
        client.deposit(a, delta_correct_deposit)
        ret_balance = client.get_balance(a)
        assert ret_balance == delta_correct_deposit

    def test_client_deposit_local_not_logged_exception(self):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        delta_correct_deposit = 100.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.auth_source.logout.return_value = R(R.SUCCEED, None)
        self.data_source.deposit.return_value = R(R.NOT_LOGGED, None)
        client = Client(self.auth_source, self.data_source)
        a = client.login(correct_login, correct_password)
        client.logout(a)
        with pytest.raises(OperationException) as excinfo:
            client.deposit(a, delta_correct_deposit)
        exc = excinfo.value
        assert exc.response is not None
        assert exc.response.code == R.NOT_LOGGED

    def test_client_deposit_not_logged_exception_get_balance(self):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        start_balance = 0.0
        delta_correct_deposit = 100.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.auth_source.logout.return_value = R(R.SUCCEED, None)
        self.data_source.deposit.return_value = R(R.NOT_LOGGED, None)
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.data_source.get_balance.return_value = R(R.SUCCEED, start_balance)
        client = Client(self.auth_source, self.data_source)
        a = client.login(correct_login, correct_password)
        client.logout(a)
        with pytest.raises(OperationException):
            Client.deposit(a, delta_correct_deposit)
        a = client.login(correct_login, correct_password)
        balance_after = Client.get_balance(a)
        assert start_balance == balance_after

    @pytest.mark.parametrize(
        "exception_code", [R.NOT_LOGGED, R.CONNECTION_ERROR, R.UNDEFINED_ERROR]
    )
    def test_client_deposit_exceptions(self, exception_code):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        delta_correct_deposit = 100.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.data_source.deposit.return_value = R(exception_code, None)
        client = Client(self.auth_source, self.data_source)
        a = client.login(correct_login, correct_password)
        with pytest.raises(OperationException) as excinfo:
            Client.deposit(a, delta_correct_deposit)
        exc = excinfo.value
        assert exception_code == exc.response.code

    @pytest.mark.parametrize(
        "exception_code", [R.NOT_LOGGED, R.CONNECTION_ERROR, R.UNDEFINED_ERROR]
    )
    def test_client_deposit_exceptions_get_balance(self, exception_code):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        start_balance = 0.0
        delta_correct_deposit = 100.0
        self.auth_source.login.side_effect = [R(R.SUCCEED, session_id)] * 2
        self.data_source.deposit.return_value = R(exception_code, None)
        self.auth_source.logout.return_value = R(R.SUCCEED, session_id)
        self.data_source.get_balance.return_value = R(R.SUCCEED, start_balance)
        client = Client(self.auth_source, self.data_source)
        a = client.login(correct_login, correct_password)
        with pytest.raises(OperationException) as exc:
            Client.deposit(a, delta_correct_deposit)
        assert exc.value.response.code == exception_code
        self.data_source.deposit.assert_called_once()
        assert client.logout(a)
        a = client.login(correct_login, correct_password)
        balance_after_deposit = Client.get_balance(a)
        assert start_balance == balance_after_deposit

    def test_withdraw_no_money(self):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        more_balance_withdraw = 100.0
        initial_balance = 50.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.data_source.withdraw.return_value = R(R.NO_MONEY, initial_balance)
        client = Client(self.auth_source, self.data_source)
        account = client.login(correct_login, correct_password)
        with pytest.raises(OperationException) as excinfo:
            Client.withdraw(account, more_balance_withdraw)
        exception = excinfo.value
        assert exception.response is not None
        assert exception.response.code == R.NO_MONEY
        assert exception.response.body == initial_balance

    def test_withdraw_successful(self):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        deposit_amount = 500.0
        withdraw_amount = 200.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.data_source.deposit.return_value = R(R.SUCCEED, deposit_amount)
        self.data_source.withdraw.return_value = R(
            R.SUCCEED, deposit_amount - withdraw_amount
        )
        client = Client(self.auth_source, self.data_source)
        account = client.login(correct_login, correct_password)
        Client.deposit(account, deposit_amount)
        actual_balance = Client.withdraw(account, withdraw_amount)
        assert actual_balance == deposit_amount - withdraw_amount

    def test_withdraw_correct_balance_success(self):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        delta_withdraw = 100.0
        delta_deposit = 100.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.data_source.deposit.return_value = R(R.SUCCEED, delta_deposit)
        self.data_source.withdraw.return_value = R(
            R.SUCCEED, delta_deposit - delta_withdraw
        )
        self.data_source.get_balance.return_value = R(
            R.SUCCEED, delta_deposit - delta_withdraw
        )
        client = Client(self.auth_source, self.data_source)
        account = client.login(correct_login, correct_password)
        Client.deposit(account, delta_deposit)
        Client.withdraw(account, delta_withdraw)
        ret_balance = Client.get_balance(account)
        assert ret_balance == delta_deposit - delta_withdraw

    def test_withdraw_not_logged_exception(self):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        delta_withdraw = 100.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.auth_source.logout.return_value = R(R.SUCCEED, None)
        self.data_source.withdraw.return_value = R(R.NOT_LOGGED, None)
        client = Client(self.auth_source, self.data_source)
        account = client.login(correct_login, correct_password)
        client.logout(account)
        with pytest.raises(OperationException) as excinfo:
            Client.withdraw(account, delta_withdraw)
        exc = excinfo.value
        assert exc.response is not None
        assert exc.response.code == R.NOT_LOGGED

    def test_withdraw_not_logged_get_balance(self):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        start_balance = 0.0
        delta_withdraw = 100.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.auth_source.logout.return_value = R(R.SUCCEED, None)
        self.data_source.withdraw.return_value = R(R.NOT_LOGGED, None)
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.data_source.get_balance.return_value = R(R.SUCCEED, start_balance)
        client = Client(self.auth_source, self.data_source)
        account = client.login(correct_login, correct_password)
        client.logout(account)
        with pytest.raises(OperationException):
            Client.withdraw(account, delta_withdraw)
        new_account = client.login(correct_login, correct_password)
        balance_after = Client.get_balance(new_account)
        assert balance_after == start_balance

    @pytest.mark.parametrize(
        "exception_code", [R.NOT_LOGGED, R.CONNECTION_ERROR, R.UNDEFINED_ERROR]
    )
    def test_client_withdraw_exceptions(self, exception_code):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        delta_correct_withdraw = 100.0
        self.auth_source.login.return_value = R(R.SUCCEED, session_id)
        self.data_source.withdraw.return_value = R(exception_code, None)
        client = Client(self.auth_source, self.data_source)
        a = client.login(correct_login, correct_password)
        with pytest.raises(OperationException) as excinfo:
            Client.withdraw(a, delta_correct_withdraw)
        exc = excinfo.value
        assert exc.response is not None
        assert exc.response.code == exception_code

    @pytest.mark.parametrize(
        "exception_code", [R.NOT_LOGGED, R.CONNECTION_ERROR, R.UNDEFINED_ERROR]
    )
    def test_client_withdraw_exceptions_get_balance(self, exception_code):
        correct_login = "someLogin"
        correct_password = "somePassword"
        session_id = 1
        start_balance = 0.0
        delta_correct_withdraw = 100.0
        self.auth_source.login.side_effect = [R(R.SUCCEED, session_id)] * 2
        self.auth_source.logout.return_value = R(R.SUCCEED, session_id)
        self.data_source.withdraw.return_value = R(exception_code, None)
        self.data_source.get_balance.return_value = R(R.SUCCEED, start_balance)
        client = Client(self.auth_source, self.data_source)
        a = client.login(correct_login, correct_password)
        with pytest.raises(OperationException) as exc:
            Client.withdraw(a, delta_correct_withdraw)
        assert exc.value.response.code == exception_code
        self.data_source.withdraw.assert_called_once()
        assert client.logout(a)
        a = client.login(correct_login, correct_password)
        balance_after_withdraw = Client.get_balance(a)
        assert balance_after_withdraw == start_balance
