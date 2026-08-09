import contextlib
from asyncio import TaskGroup
from collections.abc import AsyncGenerator

from .cancel import suppress


@contextlib.asynccontextmanager
async def structured_task_group() -> AsyncGenerator[TaskGroup]:
  """
  Create a `TaskGroup` that raises an exception if there are unfinished tasks
  when exiting the context.

  Returns
  -------
  AbstractAsyncContextManager[TaskGroup]

  Raises
  ------
  RuntimeError
    If there are unfinished tasks when exiting the context.
  """
  async with TaskGroup() as group:
    yield group

    if group._tasks:
      raise RuntimeError('Structured task group has unfinished tasks')


class TaskGroupTerminatedException(Exception):
  pass

@contextlib.asynccontextmanager
async def volatile_task_group() -> AsyncGenerator[TaskGroup]:
  """
  Create a `TaskGroup` that automatically terminates when exiting the context.

  Returns
  -------
  AbstractAsyncContextManager[TaskGroup]
  """

  with suppress(TaskGroupTerminatedException):
    async with TaskGroup() as group:
      yield group
      raise TaskGroupTerminatedException


__all__ = [
  'structured_task_group',
  'volatile_task_group',
]
