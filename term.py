import asyncio
import datetime as dt
from bleak import BleakClient

ADDRESS = "33:52:80:A9:82:0F"

WRITE_CHAR = "0000fff2-0000-1000-8000-00805f9b34fb"
NOTIFY_CHAR = "0000fff1-0000-1000-8000-00805f9b34fb"

LOG_PATH = "obd_ble_raw.log"

def ts() -> str:
    return dt.datetime.now().strftime("%H:%M:%S.%f")[:-3]

class BleElm:
    def __init__(self, client: BleakClient):
        self.client = client
        self.buf = bytearray()
        self._got_prompt = asyncio.Event()

    def on_notify(self, _, data: bytearray):
        self.buf.extend(data)
        # prompt usually ends response
        if b">" in self.buf:
            self._got_prompt.set()

        # log every RX chunk
        hexs = data.hex(" ")
        text = data.decode(errors="ignore").replace("\r", "\\r").replace("\n", "\\n")
        line = f"{ts()}  <<  {hexs}    |{text}|\n"
        print(line, end="")
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line)

    async def send(self, cmd: str, timeout_s: float = 3.0) -> str:
        # reset per-command buffer + prompt flag
        self.buf = bytearray()
        self._got_prompt = asyncio.Event()

        tx_line = f"{ts()}  >>  {cmd}\n"
        print(tx_line, end="")
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(tx_line)

        payload = (cmd + "\r").encode("ascii")
        await self.client.write_gatt_char(WRITE_CHAR, payload, response=True)

        try:
            await asyncio.wait_for(self._got_prompt.wait(), timeout=timeout_s)
        except asyncio.TimeoutError:
            pass  # we’ll still return whatever we got

        return self.buf.decode(errors="ignore")

async def main():
    # truncate log on each run
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        f.write(f"{ts()}  ** LOG START **\n")

    async with BleakClient(ADDRESS) as client:
        print("Connected:", client.is_connected)
        await client.start_notify(NOTIFY_CHAR, lambda h, d: elm.on_notify(h, d))

        # careful: need elm instance before callback uses it
        # so we create elm after connecting, then re-register notify properly
        await client.stop_notify(NOTIFY_CHAR)
        elm = BleElm(client)
        await client.start_notify(NOTIFY_CHAR, elm.on_notify)

        # Initialize ELM
        await elm.send("ATZ", timeout_s=4.0)
        await elm.send("ATE0")
        await elm.send("ATL0")
        await elm.send("ATS0")
        await elm.send("ATH1")
        await elm.send("ATSP0")

        # Ask what protocol it picked (useful debugging)
        await elm.send("ATDP")

        # First OBD query: give it more time
        await elm.send("0100", timeout_s=6.0)

        # Try a couple common PIDs
        await elm.send("010C", timeout_s=4.0)  # RPM
        await elm.send("010D", timeout_s=4.0)  # speed

        await client.stop_notify(NOTIFY_CHAR)

asyncio.run(main())
