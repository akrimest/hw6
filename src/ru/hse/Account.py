from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse as R


class Account:
    def __init__(self, login: str):
        self.login = login
        self.storage: IAccountDataSource | None = None
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    def init_data_storage(self, accounts_data: IAccountDataSource) -> None:
        self.storage = accounts_data

    @staticmethod
    def _result(response: R, *, withdrawal: bool = False) -> R:
        if response.code in (R.CONNECTION_ERROR, R.NOT_LOGGED, R.INCORRECT_SESSION):
            return R(response.code)
        if response.code == R.UNDEFINED_ERROR:
            return response
        allowed = (R.SUCCEED, R.NO_MONEY) if withdrawal else (R.SUCCEED,)
        if response.code in allowed and isinstance(response.body, float):
            return response
        return R(R.INCORRECT_RESPONSE, response)

    def withdraw(self, amount: float) -> R:
        if self.storage is None:
            return R(R.CONNECTION_ERROR)
        if self.active_session is None:
            return R(R.NOT_LOGGED)
        response = self.storage.withdraw(self.login, self.active_session, amount)
        return self._result(response, withdrawal=True)

    def deposit(self, amount: float) -> R:
        if self.storage is None:
            return R(R.CONNECTION_ERROR)
        if self.active_session is None:
            return R(R.NOT_LOGGED)
        response = self.storage.deposit(self.login, self.active_session, amount)
        return self._result(response)

    def get_balance(self) -> R:
        if self.storage is None:
            return R(R.CONNECTION_ERROR)
        if self.active_session is None:
            return R(R.NOT_LOGGED)
        return self._result(self.storage.get_balance(self.login, self.active_session))
