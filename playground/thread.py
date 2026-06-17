import asyncio
import threading
from contextvars import ContextVar
from signal import Signals

import aiodrive


# var = ContextVar[int]("C", default=0)


# async def a():
#     await asyncio.sleep(0.5)
#     print(f"Thread: {threading.current_thread().name}, var: {var.get()}")

# async def main():
#     with var.set(3):
#         async with aiodrive.ThreadManager() as manager:
#             with var.set(5):
#                 await manager.spawn(a())

#             await manager.spawn(a())


async def p():
    await aiodrive.shield_wait(asyncio.sleep(2), shield_count=2)

async def main():
    try:
        with aiodrive.handle_signal(Signals.SIGINT):
            with aiodrive.ThreadManager() as manager:
                # await manager.spawn(asyncio.sleep(2))
                # t = aiodrive.GuaranteedTask(manager.spawn(p()))
                # t.cancel()
                # await asyncio.sleep(1)
                await manager.spawn(p())
    except* aiodrive.SignalHandledException:
        print("\rSignal handled, exiting gracefully")

asyncio.run(main())
