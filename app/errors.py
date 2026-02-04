from __future__ import annotations

from typing import Any, Mapping


class AppError(Exception):
    # NOTE: do NOT make this exception `frozen` / `slots`.
    # Python/FastAPI attaches traceback/cause/context attributes to exceptions at runtime.
    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: Any | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        self.headers = headers

    def to_response(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"error": {"code": self.code, "message": self.message}}
        if self.details is not None:
            payload["error"]["details"] = self.details
        return payload


def bad_request(message: str, *, code: str = "bad_request", details: Any | None = None) -> AppError:
    return AppError(status_code=400, code=code, message=message, details=details)


def unauthorized(message: str = "Unauthorized", *, code: str = "unauthorized") -> AppError:
    return AppError(status_code=401, code=code, message=message)


def not_found(message: str, *, code: str = "not_found", details: Any | None = None) -> AppError:
    return AppError(status_code=404, code=code, message=message, details=details)
