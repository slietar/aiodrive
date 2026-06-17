import asyncio

import aiodrive


async def main():
    def generator():
        try:
            yield 3
            yield 4
        finally:
            print("Generator done")

    g = generator()
    i = aiodrive.ensure_aiter(g)

    async with aiodrive.auto_aclosing(i):
        await anext(i)
        await anext(i)

    # with aiodrive.suppress(StopAsyncIteration):
    #     await anext(i)

    # async for item in aiodrive.ensure_aiter(g):
    #     print(item)

    print("Done")


asyncio.run(main())
