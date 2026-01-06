import asyncio
from bleak import BleakScanner, BleakClient

async def main():
    devises = await BleakScanner.discover(timeout=8)
    for d in devises:
        if d.name:
            print(f"{d.name:20} {d.address}")


asyncio.run(main())

