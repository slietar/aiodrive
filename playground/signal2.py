import asyncio
import signal

import aiodrive


async def main():
    async def a():
        try:
            with aiodrive.handle_signal(signal.SIGINT):
                # __import__('pprint').pprint(LISTENERS_BY_SIGNAL_CODE)
                await aiodrive.wait_forever()
        except aiodrive.SignalHandledException as e:
            print(f"Handled signal: {e.signal}")


    async with asyncio.TaskGroup() as group:
        try:
            with aiodrive.handle_signal(signal.SIGINT):
                group.create_task(a())

        # async with aiodrive.contextualize(a()):
        #     try:
        #         with aiodrive.handle_signal(signal.SIGINT):
        #             await aiodrive.wait_forever()
        except aiodrive.SignalHandledException as e:
            print(f"Handled signal: {e.signal}")
            await asyncio.sleep(0.1)


if __name__ == "__main__":
    asyncio.run(main())
