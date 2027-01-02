class DomainError(Exception):
    """A rule was broken. The message is safe to show to the user."""

    def __init__(self, public_message):
        super().__init__(public_message)
        self.public_message = public_message


class NotFound(DomainError):
    pass


class PermissionDenied(DomainError):
    pass


class ValidationFailed(DomainError):
    pass


class Conflict(DomainError):
    pass
