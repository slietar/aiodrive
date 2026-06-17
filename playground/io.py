import asyncio

import aiodrive


async def main():
    with aiodrive.suppress(EOFError):
        print(f"You entered {await aiodrive.prompt("Enter something:")!r}")

    with aiodrive.suppress(EOFError):
        print(f"You entered {await aiodrive.prompt("Enter something:")!r}")


asyncio.run(main())
