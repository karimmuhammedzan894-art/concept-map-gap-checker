"""Прикладные ошибки. API превращает их в HTTP-ответы с понятным текстом."""
from __future__ import annotations


class AppError(Exception):
    status_code = 400

    def __init__(self, message: str, **extra) -> None:
        super().__init__(message)
        self.message = message
        self.extra = extra          # дополнительные поля ответа (например, cycle)


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class InvalidDataError(AppError):
    status_code = 422
