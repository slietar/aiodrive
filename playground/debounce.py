import asyncio

import aiodrive
from aiodrive.modules.debounce import debounce


async def main():
    x = debounce(lambda: asyncio.sleep(1, result="Hello, World!"), delay=1)

    await x()

asyncio.run(main())
