class RAGKartError(Exception):
    code = "RAGKART_ERROR"

    def __init__(self, message: str, field: str | None = None, retryable: bool = False):
        super().__init__(message)
        self.message = message
        self.field = field
        self.retryable = retryable


class SchemaValidationError(RAGKartError):
    code = "SCHEMA_VALIDATION_ERROR"


class SemanticValidationError(RAGKartError):
    code = "SEMANTIC_VALIDATION_ERROR"


class VersionConflictError(RAGKartError):
    code = "VERSION_CONFLICT_ERROR"


class NotFoundError(RAGKartError):
    code = "NOT_FOUND"


class ConflictError(RAGKartError):
    code = "CONFLICT"


class AuthorizationError(RAGKartError):
    code = "FORBIDDEN"


class UnauthorizedError(RAGKartError):
    code = "UNAUTHORIZED"