import asyncio
from asyncio import Future
from collections.abc import Awaitable
from dataclasses import dataclass, field

from ..internal.future import ensure_future
from .future_state import FutureState


def shield[T](awaitable: Awaitable[T], /) -> Awaitable[T]:
  """
  Shield an awaitable from cancellation, raising a CancelledError exception
  immediately after it is cancelled.

  This function is identical to `asyncio.shield()` but does not display
  exceptions raised by the inner future after shielding occured in Python 3.14
  and later.

  Parameters
  ----------
  awaitable
    The future to shield.

  Returns
  -------
  T
    The future's result.
  """

  inner = ensure_future(awaitable)

  if inner.done():
    return inner

  outer = Future[T]()

  def inner_callback(_inner: Future[T]):
    if outer.cancelled():
      return

    FutureState.absorb_future(inner).transfer(outer)

  def outer_callback(_outer: Future[T]):
    inner.remove_done_callback(inner_callback)

  inner.add_done_callback(inner_callback)
  outer.add_done_callback(outer_callback)

  return outer


async def shield_wait[T](awaitable: Awaitable[T], /, *, shield_count: int = 1) -> T:
  """
  Shield an awaitable from cancellation, waiting for the underlying awaitable to
  complete even when it is cancelled.

  Parameters
  ----------
  awaitable
    The awaitable to shield and await.
  shield_count
    The number of times to shield the awaitable. A negative value is treated as
    zero.

  Returns
  -------
  T
    The awaitable's result.
  """

  if shield_count <= 0:
    return await awaitable

  cancelled = False
  task = ensure_future(awaitable)

  for _ in range(shield_count):
    try:
      result = await shield(task)
    except asyncio.CancelledError:
      cancelled = True
    else:
      break
  else:
    result = await task

  if cancelled:
    raise asyncio.CancelledError

  return result


async def shield_wait_forever[T](awaitable: Awaitable[T], /) -> T:
  """
  Shield and await the an awaitable indefinitely, ignoring all cancellation
  requests.

  Parameters
  ----------
  awaitable
    The awaitable to shield and await.

  Returns
  -------
  T
    The awaitable's result.
  """

  cancelled = False
  task = ensure_future(awaitable)

  while True:
    try:
      result = await shield(task)
    except asyncio.CancelledError:
      cancelled = True
    else:
      break

  if cancelled:
    raise asyncio.CancelledError

  return result


@dataclass(slots=True)
class ShieldContext:
  """
  A class for shielding awaitables from cancellation based on the cancellation
  request count at the time of instantiation.
  """

  _initial_cancellation_count: int = field(repr=False)

  def __init__(self):
    current_task = asyncio.current_task()
    assert current_task is not None

    self._initial_cancellation_count = current_task.cancelling()

  async def shield_wait[T](self, awaitable: Awaitable[T], /, *, shield_count: int = 1) -> T:
    """
    Shield and await a given awaitable, taking into account the existing
    cancellation request count at the time of instantiation.

    Parameters
    ----------
    awaitable
      The awaitable to shield and await.
    shield_count
      The number of times to shield the awaitable. A negative value is treated
      as zero.

    Returns
    -------
    T
      The awaitable's result.
    """

    return await shield_wait(
      awaitable,
      shield_count=(shield_count - self._initial_cancellation_count),
    )


__all__ = [
  'ShieldContext',
  'shield',
  'shield_wait',
  'shield_wait_forever',
]
