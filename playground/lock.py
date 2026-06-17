import asyncio

import aiodrive


async def a():
    async with aiodrive.flock_kqueue("foo.lock", exclusive=True):
        print("Locked")
        await asyncio.sleep(1)

async def main():
    await aiodrive.gather(a(), a(), a())


asyncio.run(main())
