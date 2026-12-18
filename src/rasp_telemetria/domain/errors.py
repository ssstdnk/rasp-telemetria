"""Domain exceptions. The bot middleware and the UI bridge show their message to the user."""


class TelemetriaError(Exception):
    """Base class for expected, user-explainable errors.

    The message (``str(error)``) is safe to show to the user.
    """
