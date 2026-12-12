import pytest
from unittest import mock
from ru.hse.OperationException import OperationException
from ru.hse.client.AccountManager import AccountManager
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse as R


class TestServerlessAccountManagerAuth:
    def setup_method(self):
        self.data_source = mock.create_autospec(IAccountDataSource)
        self.auth_source = mock.create_autospec(IAuthorizationSource)

    def test_login_success(self):
        correct_login = "user"
        correct_password = "somePassword"
        correct_session = 1
        self.auth_source.login.return_value = R(R.SUCCEED, correct_session)
        account_manager = AccountManager(self.auth_source, self.data_source)
        account = account_manager.login(correct_login, correct_password)
        assert account is not None
        assert account.active_session == correct_session
        assert len(account_manager.get_exceptions()) == 0

    def test_call_login_invalid_credentials(self):
        correct_login = "user"
        incorrect_password = "wrongPassword"
        self.auth_source.login.return_value = R(R.NO_USER_INCORRECT_PASSWORD, None)
        account_manager = AccountManager(self.auth_source, self.data_source)
        account = account_manager.login(correct_login, incorrect_password)
        exceptions = account_manager.get_exceptions()
        if exceptions:
            exc = exceptions[0]
        else:
            exc = None
        assert account is None
        assert len(exceptions) == 1
        if exc and isinstance(exc, OperationException):
            response = exc.response
            assert response.code == R.NO_USER_INCORRECT_PASSWORD
            assert response.body is None
        else:
            raise AssertionError("Missing login error")

    def test_call_login_already_logged_remote(self):
        correct_login = "user"
        incorrect_password = "somePassword"
        correct_session = 1
        self.auth_source.login.return_value = R(R.ALREADY_LOGGED, correct_session)
        account_manager = AccountManager(self.auth_source, self.data_source)
        account = account_manager.login(correct_login, incorrect_password)
        exceptions = account_manager.get_exceptions()
        exc = exceptions[0] if exceptions else None
        assert account is None
        assert len(exceptions) == 1
        assert isinstance(exc, OperationException)
        assert exc.response.body == correct_session
        assert exc.response.code == R.ALREADY_LOGGED

    def test_call_login_already_logged_local(self):
        correct_login = "user"
        incorrect_password = "somePassword"
        correct_session = 1
        self.auth_source.login.side_effect = [
            R(R.SUCCEED, correct_session),
            R(R.ALREADY_LOGGED, correct_session),
        ]
        account_manager = AccountManager(self.auth_source, self.data_source)
        account_manager.login(correct_login, incorrect_password)
        account = account_manager.login(correct_login, incorrect_password)
        exceptions = account_manager.get_exceptions()
        exc = exceptions[-1] if exceptions else None
        assert account is None
        assert len(exceptions) == 1
        assert isinstance(exc, OperationException)
        assert exc.response.body == correct_session
        assert exc.response.code == R.ALREADY_LOGGED

    def test_logout_success(self):
        correct_login = "user"
        correct_password = "somePassword"
        correct_session = 1
        self.auth_source.login.return_value = R(R.SUCCEED, correct_session)
        self.auth_source.logout.return_value = R(R.SUCCEED, None)
        account_manager = AccountManager(self.auth_source, self.data_source)
        account = account_manager.login(correct_login, correct_password)
        logout_result = account_manager.logout(account)
        assert logout_result is True
        assert len(account_manager.get_exceptions()) == 0

    def test_logout_not_logged_remote(self):
        correct_login = "user"
        correct_password = "somePassword"
        correct_session = 1
        self.auth_source.login.return_value = R(R.SUCCEED, correct_session)
        self.auth_source.logout.return_value = R(R.NOT_LOGGED, None)
        account_manager = AccountManager(self.auth_source, self.data_source)
        account = account_manager.login(correct_login, correct_password)
        logout_result = account_manager.logout(account)
        exc = account_manager.get_exceptions()[0]
        assert logout_result is False
        assert len(account_manager.get_exceptions()) == 1
        assert exc.response is not None
        assert exc.response.body is None
        assert exc.response.code == R.NOT_LOGGED

    def test_logout_not_logged_local(self):
        correct_login = "user"
        correct_password = "somePassword"
        correct_session = 1
        self.auth_source.login.return_value = R(R.SUCCEED, correct_session)
        self.auth_source.logout.return_value = R(R.SUCCEED, None)
        account_manager = AccountManager(self.auth_source, self.data_source)
        account = account_manager.login(correct_login, correct_password)
        account_manager.logout(account)
        logout_result = account_manager.logout(account)
        exc = account_manager.get_exceptions()[0]
        assert logout_result is False
        assert len(account_manager.get_exceptions()) == 1
        assert exc.response is not None
        assert exc.response.body is None
        assert exc.response.code == R.NOT_LOGGED

    def test_account_manager_init_null_argument_first(self):
        with pytest.raises(OperationException) as excinfo:
            AccountManager(None, self.data_source)
        exc = excinfo.value
        assert exc is not None
        assert exc.response is not None
        assert exc.response.code == R.NULL_ARGUMENT
        assert exc.response.body is None

    def test_account_manager_init_null_argument_second(self):
        with pytest.raises(OperationException) as excinfo:
            AccountManager(self.auth_source, None)
        exc = excinfo.value
        assert exc is not None
        assert exc.response is not None
        assert exc.response.code == R.NULL_ARGUMENT
        assert exc.response.body is None

    def test_account_manager_init_null_argument_both(self):
        with pytest.raises(OperationException) as excinfo:
            AccountManager(None, None)
        exc = excinfo.value
        assert exc is not None
        assert exc.response is not None
        assert exc.response.code == R.NULL_ARGUMENT
        assert exc.response.body is None

    def test_login_null_argument_first(self):
        account_manager = AccountManager(self.auth_source, self.data_source)
        account = account_manager.login(None, "password")
        exceptions = account_manager.get_exceptions()
        exc = exceptions[0] if exceptions else None
        assert account is None
        assert len(exceptions) == 1
        assert exc.response is not None
        assert exc.response.code == R.NULL_ARGUMENT
        assert exc.response.body is None

    def test_login_null_argument_second(self):
        account_manager = AccountManager(self.auth_source, self.data_source)
        account = account_manager.login("user1", None)
        exceptions = account_manager.get_exceptions()
        exc = exceptions[0] if exceptions else None
        assert account is None
        assert len(exceptions) == 1
        assert exc.response is not None
        assert exc.response.code == R.NULL_ARGUMENT
        assert exc.response.body is None

    def test_logout_null_account(self):
        account_manager = AccountManager(self.auth_source, self.data_source)
        logout_result = account_manager.logout(None)
        exceptions = account_manager.get_exceptions()
        exc = exceptions[0] if exceptions else None
        assert not logout_result
        assert len(exceptions) == 1
        assert exc.response is not None
        assert exc.response.code == R.NULL_ARGUMENT
        assert exc.response.body is None

    def test_logout_incorrect_session(self):
        correct_login = "user"
        correct_password = "somePassword"
        correct_session = 1
        incorrect_session = 9
        self.auth_source.login.return_value = R(R.SUCCEED, correct_session)
        self.auth_source.logout.return_value = R(R.INCORRECT_SESSION, None)
        account_manager = AccountManager(self.auth_source, self.data_source)
        account = account_manager.login(correct_login, correct_password)
        account.active_session = incorrect_session
        logout_result = account_manager.logout(account)
        exceptions = account_manager.get_exceptions()
        exc = exceptions[0] if exceptions else None
        assert not logout_result
        assert len(exceptions) == 1
        assert exc.response is not None
        assert exc.response.code == R.INCORRECT_SESSION
        assert exc.response.body is None
