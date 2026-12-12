from ru.hse.Account import Account
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse as R

_COMMON = (R.NULL_ARGUMENT, R.UNDEFINED_ERROR, R.CONNECTION_ERROR)


class Client:
    def __init__(
        self,
        auth_source: str | IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ):
        if isinstance(auth_source, str):
            api = ApiClient(auth_source)
            self.account_manager = AccountManager(api, api)
        else:
            self.account_manager = AccountManager(auth_source, data_source)

    def get_account_manager(self) -> AccountManager:
        return self.account_manager

    def _check(self, start: int, *codes: int) -> None:
        for error in self.account_manager.get_exceptions()[start:]:
            if error.response.code in _COMMON + codes:
                raise error
            print(error)

    def register(self, login: str, password: str) -> Account | None:
        start = len(self.account_manager.get_exceptions())
        account = self.account_manager.register(login, password)
        if account is None:
            self._check(start, R.ALREADY_INITIATED)
        return account

    def login(self, login: str, password: str) -> Account | None:
        start = len(self.account_manager.get_exceptions())
        account = self.account_manager.login(login, password)
        if account is None:
            self._check(start, R.ALREADY_LOGGED, R.NO_USER_INCORRECT_PASSWORD)
        return account

    def logout(self, account: Account | None) -> bool:
        start = len(self.account_manager.get_exceptions())
        result = self.account_manager.logout(account)
        if not result:
            self._check(start, R.NOT_LOGGED, R.INCORRECT_SESSION)
        return result

    @staticmethod
    def _balance(response: R) -> float:
        if response.code == R.SUCCEED:
            return response.body
        if response.code != R.INCORRECT_RESPONSE:
            raise OperationException(response)
        print(response)
        return float("nan")

    @staticmethod
    def get_balance(account: Account) -> float:
        return Client._balance(account.get_balance())

    @staticmethod
    def withdraw(account: Account, amount: float) -> float:
        return Client._balance(account.withdraw(amount))

    @staticmethod
    def deposit(account: Account, amount: float) -> float:
        return Client._balance(account.deposit(amount))
