import asyncio

import aiodrive


async def a():
    try:
        await asyncio.sleep(1)
    finally:
        raise Exception("unhappy") from None

async def main():
    _ = asyncio.create_task(a())
    await asyncio.sleep(0.1)

if __name__ == '__main__':
    aiodrive.run(main(), enforce_structured_concurrency=True)
