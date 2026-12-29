import random
import time
from collections.abc import Callable


class ApiError(Exception):
    def __init__(self, status: int | None, retry_after: float | None = None):
        super().__init__(f"status {status}")
        self.status = status
        self.retry_after = retry_after


def is_temporary(error: ApiError) -> bool:
    return error.status is None or error.status in (408, 429) or error.status >= 500


def with_retry(fn: Callable, attempts: int = 3, sleep: Callable[[float], None] = time.sleep):
    for attempt in range(attempts):
        try:
            return fn()
        except ApiError as error:
            if not is_temporary(error) or attempt == attempts - 1:
                raise
            delay = 2 ** attempt * random.uniform(0.75, 1)
            sleep(max(delay, error.retry_after or 0))
