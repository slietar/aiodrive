import asyncio
from collections.abc import Awaitable, Iterable
from typing import overload

from ..internal.future import ensure_future
from .future_state import FutureState


@overload
async def gather(
  *,
  sensitive: bool = ...,
  sequential: bool = ...,
) -> tuple[()]:
  ...

@overload
async def gather[T1](
  awaitable1: Awaitable[T1],
  /, *,
  sensitive: bool = ...,
  sequential: bool = ...,
) -> tuple[T1, ...]:
  ...

@overload
async def gather[T1, T2](
  awaitable1: Awaitable[T1],
  awaitable2: Awaitable[T2],
  /, *,
  sensitive: bool = ...,
  sequential: bool = ...,
) -> tuple[T1, T2]:
  ...

@overload
async def gather[T1, T2, T3](
  awaitable1: Awaitable[T1],
  awaitable2: Awaitable[T2],
  awaitable3: Awaitable[T3],
  /, *,
  sensitive: bool = ...,
  sequential: bool = ...,
) -> tuple[T1, T2, T3]:
  ...

@overload
async def gather[T](
  *awaitables: Awaitable[T],
  sensitive: bool = ...,
  sequential: bool = ...,
) -> tuple[T, ...]:
  ...

@overload
async def gather[T](
  awaitables: Iterable[Awaitable[T]],
  /, *,
  sensitive: bool = ...,
  sequential: bool = ...,
) -> tuple[T, ...]:
  ...


async def gather(
  *awaitables: Awaitable | Iterable[Awaitable],
  sensitive: bool = True,
  sequential: bool = False,
):
  """
  Concurrently collect results from multiple awaitables.

  Parameters
  ----------
  awaitables
    The awaitables to wait for, as multiple arguments or as an iterable. The
    function returns immediately if the iterable is empty.
  sequential
    Whether to run the awaitables sequentially instead of concurrently. If the
    current task is cancelled, the current awaitable is cancelled and the
    function raises immediately. If an exception is raised by the current
    awaitable, remaining awaitables are still executed and all exceptions are
    raised as a group.
  sensitive
    Whether to cancel other tasks as soon as a task raises an exception.

  Returns
  -------
  tuple[T, ...]
    Results from the provided tasks, in the same order as the awaitables.

  Raises
  ------
  BaseExceptionGroup
    If an awaitable raises an exception.
  """

  if awaitables and not isinstance(awaitables[0], Awaitable):
    assert len(awaitables) == 1
    effective_awaitables = awaitables[0]
  else:
    effective_awaitables: Iterable[Awaitable] = awaitables # type: ignore

  if sequential:
    states = list[FutureState]()

    for awaitable in effective_awaitables:
      state = await FutureState.absorb_awaitable(awaitable)
      states.append(state)

      if state.status == "cancelled":
        raise asyncio.CancelledError

    # The second condition is for the type checker
    exceptions = [state.exception for state in states if (state.status == "exception") and (state.exception is not None)]

    if exceptions:
      raise BaseExceptionGroup("", exceptions)

    return tuple(state.result for state in states)


  cancelled = False
  tasks = [ensure_future(awaitable) for awaitable in effective_awaitables]

  if not tasks:
    return ()

  if sensitive:
    try:
      done_tasks, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_EXCEPTION)
    except asyncio.CancelledError as e:
      cancelled = True
      failed = False

      for task in tasks:
        task.cancel(e.args[0] if e.args else None)
    else:
      failed = any(task.cancelled() or (task.exception() is not None) for task in done_tasks)

      if failed:
        for task in tasks:
          task.cancel('Exception raised in another task of gather()')
  else:
    failed = False

  while True:
    try:
      await asyncio.wait(tasks, return_when=asyncio.ALL_COMPLETED)
    except asyncio.CancelledError as e:
      cancelled = True

      # If tasks were already cancelled due to an exception, don't cancel them
      # again the first time
      if failed:
        failed = False
      else:
        for task in tasks:
          task.cancel(e.args[0] if e.args else None)
    else:
      break

  exceptions = [exc for task in tasks if not task.cancelled() and (exc := task.exception()) is not None]

  # This can potentially be added later on
  #
  # for e in exceptions:
  #   if isinstance(e, KeyboardInterrupt | SystemExit):
  #     raise e

  if exceptions:
    raise BaseExceptionGroup("", exceptions)

  # Still raise an asyncio.CancelledError if any task was externally cancelled
  # The check on "cancelled" is not redundant as tasks may have suppressed their
  # cancellation
  if cancelled or any(task.cancelled() for task in tasks):
    raise asyncio.CancelledError

  return tuple(task.result() for task in tasks)


__all__ = [
  'gather',
]
