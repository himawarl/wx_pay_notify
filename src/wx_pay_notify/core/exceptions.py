class WxPayNotifyError(Exception):
    """Base application error."""


class ReceiverUnavailableError(WxPayNotifyError):
    """Raised when a message receiver cannot collect messages."""
