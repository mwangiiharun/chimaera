from typing import Callable, TypeVar

T = TypeVar("T")

def safe_call(fn: Callable[[], T]) -> T | None:
    try:
        return fn()
    except Exception:
        return None