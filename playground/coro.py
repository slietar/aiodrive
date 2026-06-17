import asyncio
import inspect


async def main():
    async def a():
        print("a: start")

        try:
            await asyncio.sleep(1)
        finally:
            print("a: finally")

    x = a()
    await x

    print(x.close())


asyncio.run(main())
