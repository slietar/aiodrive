# Sync Entry, Async eXit

import asyncio
import contextlib

def a():
    print("Entry")

    async def exit():
        print("Exit")

    return exit


@contextlib.asynccontextmanager
async def seax():
    try:
        yield
    finally:
        print("Exit from context manager")


async def main():
    async with seax(a()):
        ...

    exit = await a()
    await exit()


if __name__ == "__main__":
    asyncio.run(main())
