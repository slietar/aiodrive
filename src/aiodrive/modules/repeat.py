import asyncio
from collections.abc import AsyncIterator
from time import time


async def repeat_periodically(min_interval: float, /) -> AsyncIterator[None]:
    """
    Create an iterator that yields periodically.

    The first iteration happens immediately.

    Parameters
    ----------
    min_interval
        The minimum interval between yields, in seconds.

    Returns
    -------
    AsyncIterator[None]
    """

    while True:
        last_yield_time = time()
        yield
        wait_time = min_interval - (time() - last_yield_time)

        if wait_time > 0:
            await asyncio.sleep(wait_time)


__all__ = [
    'repeat_periodically',
]
