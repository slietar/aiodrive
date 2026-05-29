from collections.abc import Awaitable, Callable
import contextlib

from .shield import ShieldContext


@contextlib.asynccontextmanager
async def cleaned_up[**P](callback: Callable[P, Awaitable[None]], /, *args: P.args, **kwargs: P.kwargs):
  """
  Create a context manager that calls the given asynchronous callback when
  exiting the context.

  The callback is shielded from exactly one cancellation with respect to when
  the context was entered.

  Parameters
  ----------
  callback
    An async function to be called when exiting the context.

  Returns
  -------
  AbstractAsyncContextManager[None]
  """

  context = ShieldContext()

  try:
    yield
  finally:
    await context.shield_wait(callback(*args, **kwargs))


__all__ = [
  'cleaned_up',
]
