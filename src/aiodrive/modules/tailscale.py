from dataclasses import dataclass, field
from typing import Optional, override

import aiodrive
import tailscale

from .streams import AsyncReader, AsyncWriter


@dataclass(slots=True)
class AsyncReaderFromTailscaleStream(AsyncReader):
  _buffer: bytes = field(default=b'', init=False)
  _stream: tailscale.TcpStream

  @override
  async def read(self, n: Optional[int] = None):
    if not self._buffer:
      self._buffer = await self._stream.recv()

    if n is None:
      chunk, self._buffer = self._buffer, b''
    else:
      chunk, self._buffer = self._buffer[:n], self._buffer[n:]

    return chunk


@dataclass(slots=True)
class AsyncWriterFromTailscaleStream(AsyncWriter):
  stream: tailscale.TcpStream

  @override
  async def write(self, data: bytes, /):
    remaining = data

    while remaining:
      sent = await self.stream.send(remaining)
      remaining = remaining[sent:]


def tailscale_connection(stream: tailscale.TcpStream) -> aiodrive.Connection:
  """Wraps an established `tailscale.TcpStream` as an `aiodrive.Connection`."""

  client_host, client_port = stream.remote_addr()
  server_host, server_port = stream.local_addr()

  return aiodrive.Connection(
    client_name=aiodrive.SocketName(client_host, client_port),
    server_name=aiodrive.SocketName(server_host, server_port),
    reader=AsyncReaderFromTailscaleStream(stream),
    writer=AsyncWriterFromTailscaleStream(stream),
  )


__all__ = [
  'tailscale_connection',
]
