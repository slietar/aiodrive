import asyncio
import os
import pickle
import signal
from types import TracebackType

from aiodrive import MultiprocessingProcess
import aiodrive
from aiodrive.modules.shield import shield_wait


async def x():
    pass

class A(Exception):
    def __init__(self):
        super().__init__("This is an exception of type A")
        self.x = x()


async def a():
    # try:
    #     raise Exception("This is an exception")
    # except Exception as e:
    #     print("Exception:", pickle.dumps(e.__traceback__))
    #     raise

    # await asyncio.sleep(3)
    # return 24

    try:
        # await shield_wait(asyncio.sleep(2), shield_count=1)
        await asyncio.sleep(2)
    finally:
        # await asyncio.sleep(1)
        pass

    # raise RuntimeError("This is an exception raised in the child process")
    os._exit(0)

    # await asyncio.sleep(3)

    # loop = asyncio.get_running_loop()
    # loop.call_soon(os._exit, 0)
    # os._exit(0)
    # sys.exit(1)


    # try:
    #     return 3 + "a"
    # except Exception as e:
    #     print("Exception:", e.__traceback__)

    # await asyncio.sleep(1)
    return 25


def serialize_tb(start_tb: TracebackType):
    current_tb = start_tb
    tbs = list[TracebackType]()

    while current_tb:
        tbs.append(current_tb)
        current_tb = current_tb.tb_next

        for tb_index, tb in enumerate(tbs):
            frame = tb.tb_frame
            frame_code = frame.f_code

            print("->", pickle.loads(pickle.dumps(frame_code)))

            # positions = next(
            #     itertools.islice(frame_code.co_positions(), tb.tb_lasti // 2, None)
            # ) if tb.tb_lasti >= 0 else None


async def main():
    try:
        with aiodrive.handle_signal(signal.SIGINT):
            async with MultiprocessingProcess() as mp:
                # print(
                #     await aiodrive.gather(
                #         mp.spawn(a),
                #         # mp.spawn(a),
                #     ),
                # )

                # await asyncio.create_task(mp.spawn(a))
                await mp.spawn(a)

                return

                try:
                    print("!", await mp.spawn(a))
                except BaseException as e:
                    print("Done", repr(e))
    except aiodrive.SignalHandledException:
        print("Signal handled, exiting gracefully")

    # try:
    #     raise Exception
    # except Exception as e:
    #     v = e

    # print(serialize_tb(v.__traceback__))
    # print(sys._getframe())

    # raise v

    # raise v.with_traceback(
    #     TracebackType(
    #         TracebackType(
    #             None, sys._getframe(), 0, 3,
    #         ), sys._getframe(), 0, 1,
    #     ),
    # )

    # raise pickle.loads(pickle.dumps(v))
    # # raise v


if __name__ == "__main__":
    asyncio.run(main())
