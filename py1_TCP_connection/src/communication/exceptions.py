"""Custom exception hierarchy for the communication package."""


class CommunicationError(Exception):
    """Base class for all communication related errors."""


class ServerNotRunningError(CommunicationError):
    """Raised when a server operation is attempted before the server starts."""


class ServerAlreadyRunningError(CommunicationError):
    """Raised when attempting to start a server that is already running."""


class ConnectionClosedError(CommunicationError):
    """Raised when attempting to use a closed or unavailable connection."""
