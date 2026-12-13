
import asyncio
import websockets

browsers = set()

async def handler(ws):
    role = await ws.recv()

    if role == "AAC":
        browsers.add(ws)
        print("AAC browser connected")

        try:
            await ws.wait_closed()
        finally:
            browsers.discard(ws)

    elif role == "PYTHON":
        print("Facial recognition connected")

        async for gesture in ws:
            print("Gesture:", gesture)

            if browsers:
                await asyncio.gather(
                    *(browser.send(gesture) for browser in browsers),
                    return_exceptions=True
                )

async def main():
    async with websockets.serve(handler, "localhost", 8765):
        print("MIVO Gesture Server running")
        await asyncio.Future()

asyncio.run(main())
