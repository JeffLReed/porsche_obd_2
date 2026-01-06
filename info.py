ADDRESS="33:52:80:A9:82:0F"

import asyncio
from bleak import BleakScanner, BleakClient

async def main():

    async with BleakClient(ADDRESS) as client:
        print("Connected:", client.is_connected)
        services = client.services
        for s in services:
            print(f"\nService {s.uuid}")
            for c in s.characteristics:
                props = ",".join(c.properties)
                print(f"  Char {c.uuid}  ({props})")

asyncio.run(main())
