import asyncio
import datetime as dt
from bleak import BleakClient

ADDRESS = "33:52:80:A9:82:0F"

PIPES = [
    # name, write_uuid, notify_uuid, write_with_response?
    ("FFFx", "0000fff2-0000-1000-8000-00805f9b34fb", "0000fff1-0000-1000-8000-00805f9b34fb", True),
    ("AExx", "0000ae01-0000-1000-8000-00805f9b34fb", "0000ae02-0000-1000-8000-00805f9b34fb", False),
]

def ts() -> str:
    return dt.datetime.now().strftime("%H:%M:%S.%f")[:-3]

async def try_pipe(client: BleakClient, name: str, w_uuid: str, n_uuid: str, with_resp: bool) -> bool:
    print(f"\n=== Trying pipe {name} ===")
    buf = bytearray()

    def on_notify(_, data: bytearray):
        buf.extend(data)
        # Raw bytes (hex) + best-effort decode
        hexs = data.hex(" ")
        text = data.decode(errors="ignore").replace("\r", "\\r").replace("\n", "\\n")
        print(f"{ts()}  <<  {hexs}    |{text}|")

    await client.start_notify(n_uuid, on_notify)

    async def send(cmd: str):
        nonlocal buf
        buf = bytearray()
        payload = (cmd + "\r").encode("ascii")
        print(f"{ts()}  >>  {cmd}")
        await client.write_gatt_char(w_uuid, payload, response=with_resp)
        await asyncio.sleep(1.2)
        return bytes(buf)

    # Basic ELM handshake
    out1 = await send("ATZ")
    out2 = await send("ATE0")
    out3 = await send("ATI")
    out4 = await send("0100")

    await client.stop_notify(n_uuid)

    # Heuristic: did we get anything non-empty back?
    got_any = any(len(x) > 0 for x in [out1, out2, out3, out4])
    # Stronger heuristic: does response contain OK / ELM / > / 41 ?
    text_all = (out1 + out2 + out3 + out4).decode(errors="ignore").upper()
    looks_right = any(token in text_all for token in ["OK", "ELM", ">", "41", "SEARCHING", "NO DATA"])

    print(f"Pipe {name} got_any={got_any}, looks_right={looks_right}")
    return got_any and looks_right

async def main():
    async with BleakClient(ADDRESS) as client:
        print("Connected:", client.is_connected)

        for name, w_uuid, n_uuid, with_resp in PIPES:
            ok = await try_pipe(client, name, w_uuid, n_uuid, with_resp)
            if ok:
                print(f"\n✅ Working pipe: {name} (write={w_uuid}, notify={n_uuid})")
                return

        print("\n❌ No pipe produced recognizable ELM/OBD responses.")
        print("If you saw *some* bytes but not text, we can adjust line endings, delays, or encoding.")

asyncio.run(main())
