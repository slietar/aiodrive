import asyncio
import sys
from asyncio import StreamReader, StreamWriter
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass, field
from ipaddress import IPv4Address, IPv6Address
from typing import Optional, override

from .cancel import suppress
from .checkpoint import suspend
from .handle import using_pending_daemon_handle
from .shield import ShieldContext
from .task_group import volatile_task_group


@dataclass(frozen=True, slots=True)
class SocketName:
  address: IPv4Address | IPv6Address
  port: int

  @override
  def __str__(self):
    match self.address:
      case IPv4Address():
        return f'{self.address}:{self.port}'
      case IPv6Address():
        return f'[{self.address}]:{self.port}'

  @classmethod
  def parse(cls, name: tuple, /):
    match name:
      case host, port:
        addr = IPv4Address(host)
      case host, port, _flowinfo, _scopeid:
        addr = IPv6Address(host)
      case _:
        raise ValueError(f'Invalid peername: {name}')

    return cls(addr, port)


@dataclass(slots=True)
class Connection:
  client_name: SocketName
  server_name: SocketName

  reader: StreamReader = field(repr=False)
  writer: StreamWriter = field(repr=False)


@dataclass(slots=True)
class TCPServer:
  """
  A TCP server.
  """

  bindings: Iterable[SocketName]

  @staticmethod
  @using_pending_daemon_handle
  async def listen(
    handler: Callable[[Connection], Awaitable[None]],
    host: Sequence[str] | str,
    *,
    port: Optional[int] = None,
  ):
    """
    Create a TCP server.

    Parameters
    ----------
    handler
      A function that is called for each new connection. The connection is
      closed, if not already closed, when the handler returns.
    host
      The host or hosts to bind to.
    port
      The port to bind to. Defaults to delegating allocation to the operating
      system.

    Returns
    -------
    PendingDaemonHandle[TCPServer]
      A handle that yields the created TCP server. Closing of the server is done
      in two steps:

      1. The server stops accepting new connections.
      1. Existing connection handlers are cancelled, leading to the closure of
         their connections once they return.
    """

    context = ShieldContext()

    def handle_connection_sync(reader: StreamReader, writer: StreamWriter):
      if sys.version_info >= (3, 14):
        group.create_task(handle_connection_async(reader, writer), eager_start=True)
      else:
        group.create_task(handle_connection_async(reader, writer))

    async def handle_connection_async(reader: StreamReader, writer: StreamWriter):
      context = ShieldContext()

      try:
        await handler(Connection(
          SocketName.parse(writer.transport.get_extra_info('peername')),
          SocketName.parse(writer.transport.get_extra_info('sockname')),
          reader,
          writer,
        ))
      finally:
        writer.close()

        with suppress(ConnectionError):
          await context.shield_wait(writer.wait_closed())

    server = await asyncio.start_server(handle_connection_sync, host, port)

    try:
      async with volatile_task_group() as group:
        try:
          yield TCPServer(
            bindings=[SocketName.parse(sock.getsockname()) for sock in server.sockets],
          )
        finally:
          # Necessary to avoid an exception from asyncio internals
          await suspend()

          server.close()
    finally:
      await context.shield_wait(server.wait_closed())


__all__ = [
  'Connection',
  'SocketName',
  'TCPServer',
]
