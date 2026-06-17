import asyncio

import aiodrive


async def main():
    await aiodrive.wait_for_process(12480)
    print("Done")


asyncio.run(main())
