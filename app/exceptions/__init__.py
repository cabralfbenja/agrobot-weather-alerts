class AppException(Exception):  # noqa: N818
    def __init__(self, status_code: int, detail: str, error_code: str) -> None:
        self.status_code = status_code
        self.detail = detail
        self.error_code = error_code
        super().__init__(detail)


class NotFoundException(AppException):  # noqa: N818
    def __init__(self, resource: str, resource_id: str) -> None:
        super().__init__(404, f"{resource} with id {resource_id} not found", "NOT_FOUND")


class DuplicateException(AppException):  # noqa: N818
    def __init__(self, detail: str) -> None:
        super().__init__(409, detail, "DUPLICATE")


class ValidationException(AppException):  # noqa: N818
    def __init__(self, detail: str) -> None:
        super().__init__(422, detail, "VALIDATION_ERROR")
