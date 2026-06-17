import asyncio
import signal

import aiodrive

async def main():
    with aiodrive.handle_signal(signal.SIGINT):
        await aiodrive.wait_forever()


asyncio.run(main())
