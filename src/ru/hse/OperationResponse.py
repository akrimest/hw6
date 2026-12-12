from __future__ import annotations

import base64
import struct
from typing import Any

# Дескрипторы ObjectOutputStream для Long, Double и Integer.
_NUMBER = "787200106a6176612e6c616e672e4e756d62657286ac951d0b94e08b0200007870"
_HEADERS = {
    ">q": bytes.fromhex(
        "aced00057372000e6a6176612e6c616e672e4c6f6e673b8be490cc8f23df"
        "0200014a000576616c7565" + _NUMBER
    ),
    ">d": bytes.fromhex(
        "aced0005737200106a6176612e6c616e672e446f75626c6580b3c24a296bfb04"
        "02000144000576616c7565" + _NUMBER
    ),
    ">i": bytes.fromhex(
        "aced0005737200116a6176612e6c616e672e496e746567657212e2a0a4f7818738"
        "02000149000576616c7565" + _NUMBER
    ),
}


def _encode(value: int | float) -> str:
    fmt = ">d" if isinstance(value, float) else ">q"
    data = _HEADERS[fmt] + struct.pack(fmt, value)
    return base64.b64encode(data).decode("ascii")


def _decode(text: str) -> int | float:
    data = base64.b64decode(text, validate=True)
    for fmt, header in _HEADERS.items():
        if data.startswith(header) and len(data) == len(header) + struct.calcsize(fmt):
            return struct.unpack_from(fmt, data, len(header))[0]
    raise ValueError("Invalid Java number")


class OperationResponse:
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    def __init__(self, code: int, body: Any = None):
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        if self.body is None:
            return str(self.code)
        if isinstance(self.body, OperationResponse):
            return f"{self.code}|3|{self.body.to_result_string()}"
        if isinstance(self.body, str):
            return f"{self.code}|1|{self.body}"
        return f"{self.code}|2|{_encode(self.body)}"

    @classmethod
    def from_string(cls, string: str) -> OperationResponse:
        try:
            return cls._parse(string)
        except (ValueError, RecursionError):
            return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def _parse(cls, text: str) -> OperationResponse:
        parts = text.split("|", 2)
        code = int(parts[0])
        if code < 0:
            raise ValueError("Negative response code")
        if len(parts) == 1:
            return cls(code)
        _, mode, body = parts
        if mode == "1":
            return cls(code, body)
        if mode == "2":
            return cls(code, _decode(body))
        if mode == "3":
            return cls(code, cls._parse(body))
        raise ValueError("Unknown response mode")

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        sb = self.code_to_error_message(self.code)
        if self.body is not None:
            sb += f"[{str(self.body)}]"
        return sb
