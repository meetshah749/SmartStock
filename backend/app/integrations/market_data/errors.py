class ProviderUnavailable(Exception):
    """Safe domain error; contains no provider response body or credential."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
