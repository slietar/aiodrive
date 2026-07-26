import asyncio
import contextlib
from asyncio import Task
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(slots=True)
class Scope:
  """
  A class that manages the cancellation of a task within a context.
  """

  cancellation_count: int = field(default=0, init=False)
  task: Optional[Task] = field(repr=False)

  @property
  def exited(self):
    return self.task is None

  def cancel(self, message: Optional[Any] = None):
    """
    Cancel the current task.

    The current task is uncancelled once the scope is exited.

    Returns
    -------
    bool
      True if the task was cancelled, False if the scope has already been
      exited.

    Raises
    ------
    RuntimeError
      If the scope has already been exited.
    """

    if self.task is None:
      return False

    self.task.cancel(message)
    self.cancellation_count += 1

    return True


@contextlib.contextmanager
def use_scope():
  """
  Create a context that locally manages the cancellation of the current task.

  Returns
  -------
  AbstractContextManager[Scope]
  """

  task = asyncio.current_task()
  assert task is not None

  scope = Scope(task)

  try:
    yield scope
  except asyncio.CancelledError:
    for _ in range(scope.cancellation_count):
      task.uncancel()

    if task.cancelling() != 0:
      raise
  finally:
    scope.task = None


__all__ = [
  'Scope',
  'use_scope',
]
