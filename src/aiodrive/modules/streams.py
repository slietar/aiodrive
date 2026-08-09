from asyncio import StreamReader, StreamWriter
from dataclasses import dataclass
from typing import Protocol, override


class AsyncReader(Protocol):
    async def read(self, n: int = ..., /) -> bytes:
        ...

class AsyncWriter(Protocol):
    async def write(self, data: bytes, /) -> None:
        ...


class AsyncReadWriter(AsyncReader, AsyncWriter, Protocol):
    pass


def AsyncReaderFromStreamReader(reader: StreamReader, /) -> AsyncReader:
    return reader

@dataclass(slots=True)
class AsyncWriterFromStreamWriter(AsyncWriter):
    _inner: StreamWriter

    @override
    async def write(self, data: bytes, /) -> None:
        self._inner.write(data)
        await self._inner.drain()
