"""Application-level errors that map cleanly to HTTP responses."""


class ApiError(Exception):
    """An error with an HTTP status code and a message safe to show to users."""

    def __init__(self, message: str, status: int = 400, code: str = "bad_request"):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
