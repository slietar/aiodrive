import asyncio

import aiodrive


async def main():
    async def gen():
        for i in range(5):
            print(f"yielding {i}")
            yield i
            await asyncio.sleep(0.1)

    it = aiodrive.shield_aiter(gen())

    async for item in it:
        print(f"received {item}")


asyncio.run(main())
