import asyncio
import contextlib
import random

import aiodrive


async def main():
    async def create_task(index: int):
        print(f"[{index}] Starting task")

        try:
            await asyncio.sleep(random.random() * 3)
        except asyncio.CancelledError:
            print(f"[{index}] Cancelled task")
            raise
        else:
            print(f"[{index}] Finishing task")

    # objs_coro = [asyncio.sleep(random.random() * 2, result=index) for index in range(10)]
    objs_coro = [create_task(index) for index in range(10)]

    async with contextlib.aclosing(aiodrive.amass(objs_coro, max_concurrent_count=3)) as objs:
        async for obj in objs:
            pass


asyncio.run(main())
