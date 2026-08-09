import asyncio
import sys
from asyncio import StreamReader, StreamWriter
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass, field
from ipaddress import IPv4Address, IPv6Address
from typing import TYPE_CHECKING, Optional, override

from .cancel import suppress
from .checkpoint import suspend
from .handle import using_pending_daemon_handle
from .shield import ShieldContext
from .streams import (
  AsyncReader,
  AsyncReaderFromStreamReader,
  AsyncWriter,
  AsyncWriterFromStreamWriter,
)
from .tailscale import AsyncReaderFromTailscaleStream, AsyncWriterFromTailscaleStream
from .task_group import volatile_task_group


if TYPE_CHECKING:
  from tailscale import Device as TailscaleDevice
  from tailscale import TcpStream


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

  reader: AsyncReader = field(repr=False)
  writer: AsyncWriter = field(repr=False)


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
    /,
    hostname: Sequence[str] | str,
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
    hostname
      The hostname or hostnames to bind to.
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
        await handler(
          Connection(
            SocketName.parse(writer.transport.get_extra_info('peername')),
            SocketName.parse(writer.transport.get_extra_info('sockname')),
            AsyncReaderFromStreamReader(reader),
            AsyncWriterFromStreamWriter(writer),
          ),
        )
      finally:
        writer.close()

        with suppress(ConnectionError):
          await context.shield_wait(writer.wait_closed())

    server = await asyncio.start_server(handle_connection_sync, hostname, port)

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

  @staticmethod
  @using_pending_daemon_handle
  async def listen_tailscale(
    handler: Callable[[Connection], Awaitable[None]],
    /,
    hostname: str,
    *,
    device: 'TailscaleDevice',
    port: Optional[int] = None,
  ):
    """
    Create a TCP server listening on a Tailscale device.

    Parameters
    ----------
    handler
      A function that is called for each new connection. The connection is
      closed, if not already closed, when the handler returns.
    hostname
      The hostname to bind to.
    device
      The Tailscale device to listen on.
    port
      The port to bind to. Defaults to delegating allocation to the operating
      system.

    Returns
    -------
    PendingDaemonHandle[TCPServer]
      A handle that yields the created TCP server. Graceful shutdown of the
      server is not currently supported by `tailscale-py`.
    """

    def handle_connection_sync(stream: 'TcpStream'):
      if sys.version_info >= (3, 14):
        group.create_task(handle_connection_async(stream), eager_start=True)
      else:
        group.create_task(handle_connection_async(stream))

    async def handle_connection_async(stream: 'TcpStream'):
      client_host, client_port = stream.remote_addr()
      server_host, server_port = stream.local_addr()

      await handler(
        Connection(
          SocketName(client_host, client_port),
          SocketName(server_host, server_port),
          AsyncReaderFromTailscaleStream(stream),
          AsyncWriterFromTailscaleStream(stream),
        ),
      )

    async def accept_loop():
      while True:
        stream = await server.accept()
        handle_connection_sync(stream)

    server = await device.tcp_listen((hostname, port if port is not None else 0))
    server_host, server_port = server.local_addr()

    async with volatile_task_group() as group:
      group.create_task(accept_loop())

      yield TCPServer(
        bindings=[SocketName(server_host, server_port)],
      )


__all__ = [
  'Connection',
  'SocketName',
  'TCPServer',
]
