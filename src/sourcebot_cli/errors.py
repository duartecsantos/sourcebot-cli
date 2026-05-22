"""Error types and exit-code mapping for the SourceBot CLI."""

from __future__ import annotations

# Exit codes ---------------------------------------------------------------

EXIT_SUCCESS = 0
EXIT_GENERAL_ERROR = 1
EXIT_USAGE_ERROR = 2
EXIT_AUTH_ERROR = 3
EXIT_NOT_FOUND = 4


# Exception hierarchy -------------------------------------------------------


class SourceBotError(Exception):
    """Base exception for all SourceBot CLI errors."""

    exit_code: int = EXIT_GENERAL_ERROR

    def __init__(self, message: str, *, exit_code: int | None = None) -> None:
        super().__init__(message)
        if exit_code is not None:
            self.exit_code = exit_code


class AuthError(SourceBotError):
    """Authentication failed (missing or invalid token)."""

    exit_code = EXIT_AUTH_ERROR


class NotFoundError(SourceBotError):
    """The requested resource was not found on the server."""

    exit_code = EXIT_NOT_FOUND


class ApiError(SourceBotError):
    """The SourceBot API returned a structured error response.

    Attributes:
        status_code: HTTP status code from the response.
        error_code:  Machine-readable error code from the API body.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        error_code: str = "",
    ) -> None:
        # Map HTTP status to exit code.
        if status_code in (401, 403):
            exit_code = EXIT_AUTH_ERROR
        elif status_code == 404:
            exit_code = EXIT_NOT_FOUND
        else:
            exit_code = EXIT_GENERAL_ERROR

        super().__init__(message, exit_code=exit_code)
        self.status_code = status_code
        self.error_code = error_code


class ServerConnectionError(SourceBotError):
    """Could not reach the SourceBot server."""

    exit_code = EXIT_GENERAL_ERROR
