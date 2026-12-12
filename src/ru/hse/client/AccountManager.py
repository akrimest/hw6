from collections import deque
from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse as R

_ERRORS = (R.CONNECTION_ERROR, R.UNDEFINED_ERROR, R.ALREADY_LOGGED)


class AccountManager:
    server_auth_data: IAuthorizationSource
    server_accounts_data: IAccountDataSource

    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ):
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if hasattr(self, "server_auth_data"):
            raise OperationException(R(R.ALREADY_INITIATED))
        if auth_source is None or data_source is None:
            raise OperationException(R(R.NULL_ARGUMENT))
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str, password: str) -> Account | None:
        return self._authenticate(login, password, register=True)

    def login(self, login: str, password: str) -> Account | None:
        return self._authenticate(login, password, register=False)

    def _authenticate(
        self, login: str, password: str, *, register: bool
    ) -> Account | None:
        encoded = self.get_encoded_password(password)
        if not login or encoded is None:
            self._record(R(R.NULL_ARGUMENT))
            return None
        with self.accounts_lock:
            current = self.active_accounts.get(login)
            if current is not None:
                self._record(self._duplicate(current, register))
                return None
            call = self.call_register if register else self.call_login
            response = call(login, encoded)
            if response.code != R.SUCCEED:
                self._record(response)
                return None
            account = response.body
            self.active_accounts[login] = account
            return account

    @staticmethod
    def _duplicate(current: Account, register: bool) -> R:
        if register:
            return R(R.ALREADY_INITIATED)
        return R(R.ALREADY_LOGGED, current.active_session)

    def _session(self, login: str, response: R, extra_error: int) -> R:
        if response.code in _ERRORS + (extra_error,):
            return response
        if response.code != R.SUCCEED or not isinstance(response.body, int):
            return R(R.INCORRECT_RESPONSE, response)
        if isinstance(response.body, bool):
            return R(R.INCORRECT_RESPONSE, response)
        account = Account(login)
        account.active_session = response.body
        account.init_data_storage(self.server_accounts_data)
        return R(R.SUCCEED, account)

    def call_register(self, login: str, password: str) -> R:
        response = self.server_auth_data.register(login, password)
        return self._session(login, response, R.ALREADY_INITIATED)

    def call_login(self, login: str, password: str) -> R:
        response = self.server_auth_data.login(login, password)
        return self._session(login, response, R.NO_USER_INCORRECT_PASSWORD)

    def call_logout(self, account: Account) -> R:
        session = account.get_active_session()
        if session is None:
            return R(R.NOT_LOGGED)
        response = self.server_auth_data.logout(account.get_login(), session)
        if response.code in (
            R.SUCCEED,
            R.CONNECTION_ERROR,
            R.UNDEFINED_ERROR,
            R.NOT_LOGGED,
            R.INCORRECT_SESSION,
        ):
            return response
        return R(R.INCORRECT_RESPONSE, response)

    def logout(self, account: Account | None) -> bool:
        if account is None or not account.get_login():
            self._record(R(R.NULL_ARGUMENT))
            return False
        with self.accounts_lock:
            login = account.get_login()
            if self.active_accounts.get(login) is not account:
                self._record(R(R.NOT_LOGGED))
                return False
            response = self.call_logout(account)
            if response.code != R.SUCCEED:
                self._record(response)
                return False
            del self.active_accounts[login]
            account.active_session = None
            return True

    def _record(self, response: R) -> None:
        self.register_exception(OperationException(response))

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
