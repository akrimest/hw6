import math
import pytest
from unittest import mock
from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse as R


class TestServerlessAccountModuleData:
    def setup_method(self):
        self.data_source = mock.create_autospec(IAccountDataSource)

    def test_deposit_no_source(self):
        correct_login = "user"
        correct_session = 1
        delta_correct = 100.0
        account = Account(correct_login)
        account.active_session = correct_session
        response = account.deposit(delta_correct)
        assert response is not None
        assert response.code == R.CONNECTION_ERROR
        assert response.body is None

    def test_deposit_success(self):
        correct_login = "user"
        correct_session = 1
        delta_correct = 100.0
        self.data_source.deposit.return_value = R(R.SUCCEED, delta_correct)
        account = Account(correct_login)
        account.init_data_storage(self.data_source)
        account.active_session = correct_session
        response = account.deposit(delta_correct)
        assert response is not None
        assert response.code == R.SUCCEED
        assert response.body is not None
        assert isinstance(response.body, float)
        assert math.isclose(response.body, delta_correct, rel_tol=0.001)

    @pytest.mark.parametrize(
        "exception_code", [R.NOT_LOGGED, R.CONNECTION_ERROR, R.UNDEFINED_ERROR]
    )
    def test_deposit_exceptions(self, exception_code):
        correct_login = "user"
        correct_session = 1
        delta_correct = 100.0
        self.data_source.deposit.return_value = R(exception_code, None)
        account = Account(correct_login)
        account.init_data_storage(self.data_source)
        account.active_session = correct_session
        response = account.deposit(delta_correct)
        assert response is not None
        assert response.code == exception_code
        assert response.body is None

    def test_withdraw_no_source(self):
        correct_login = "user"
        correct_session = 1
        delta_withdraw = 100.0
        account = Account(correct_login)
        account.active_session = correct_session
        response = account.withdraw(delta_withdraw)
        assert response is not None
        assert response.code == R.CONNECTION_ERROR
        assert response.body is None

    def test_withdraw_no_money(self):
        correct_login = "user"
        correct_session = 1
        init_balance = 50.0
        delta_too_much_withdraw = 100.0
        self.data_source.withdraw.return_value = R(R.NO_MONEY, init_balance)
        account = Account(correct_login)
        account.init_data_storage(self.data_source)
        account.active_session = correct_session
        response = account.withdraw(delta_too_much_withdraw)
        assert response is not None
        assert response.code == R.NO_MONEY
        assert math.isclose(response.body, init_balance, rel_tol=0.001)

    def test_withdraw_success(self):
        correct_login = "user"
        correct_session = 1
        delta_correct_deposit = 100.0
        delta_correct_withdraw = 100.0
        deposit_response = R(R.SUCCEED, delta_correct_deposit)
        withdraw_response = R(R.SUCCEED, delta_correct_deposit - delta_correct_withdraw)
        self.data_source.deposit.return_value = deposit_response
        self.data_source.withdraw.return_value = withdraw_response
        account = Account(correct_login)
        account.init_data_storage(self.data_source)
        account.active_session = correct_session
        account.deposit(delta_correct_deposit)
        response = account.withdraw(delta_correct_withdraw)
        assert response is not None
        assert response.code == R.SUCCEED
        assert response.body is not None
        assert isinstance(response.body, float)
        expected = delta_correct_deposit - delta_correct_withdraw
        assert math.isclose(response.body, expected, rel_tol=0.001)

    @pytest.mark.parametrize(
        "exception_code", [R.NOT_LOGGED, R.CONNECTION_ERROR, R.UNDEFINED_ERROR]
    )
    def test_withdraw_exceptions(self, exception_code):
        correct_login = "user"
        correct_session = 1
        delta_correct_withdraw = 100.0
        self.data_source.withdraw.return_value = R(exception_code, None)
        account = Account(correct_login)
        account.init_data_storage(self.data_source)
        account.active_session = correct_session
        response = account.withdraw(delta_correct_withdraw)
        assert response is not None
        assert response.code == exception_code
        assert response.body is None

    def test_get_balance_no_source(self):
        correct_login = "user"
        correct_session = 1
        account = Account(correct_login)
        account.active_session = correct_session
        response = account.get_balance()
        assert response is not None
        assert response.code == R.CONNECTION_ERROR
        assert response.body is None

    def test_get_balance_success(self):
        correct_login = "user"
        correct_session = 1
        init_balance = 50.0
        self.data_source.get_balance.return_value = R(R.SUCCEED, init_balance)
        account = Account(correct_login)
        account.init_data_storage(self.data_source)
        account.active_session = correct_session
        response = account.get_balance()
        assert response is not None
        assert response.code == R.SUCCEED
        assert response.body is not None
        assert isinstance(response.body, float)
        assert math.isclose(response.body, init_balance, rel_tol=0.001)

    @pytest.mark.parametrize(
        "exception_code", [R.NOT_LOGGED, R.CONNECTION_ERROR, R.UNDEFINED_ERROR]
    )
    def test_get_balance_exceptions(self, exception_code):
        correct_login = "user"
        correct_session = 1
        error_response = R(exception_code, None)
        self.data_source.get_balance.return_value = error_response
        account = Account(correct_login)
        account.init_data_storage(self.data_source)
        account.active_session = correct_session
        response = account.get_balance()
        assert response is not None
        assert response.code == exception_code
        assert response.body is None

    def test_account_get_login(self):
        correct_login = "user"
        account = Account(correct_login)
        assert correct_login == account.get_login()
