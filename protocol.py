async def protocol_sweep(elm):
    for p in ["6", "7", "8", "9", "A"]:  # common CAN variants
        await elm.send("ATDPN")          # protocol number (may show 'A0' etc)
        await elm.send(f"ATSP{p}")
        await elm.send("ATDP")
        r = await elm.send("0100", timeout_s=12.0)
        if "41" in r or "UNABLE" not in r:
            print(f"*** Candidate protocol ATSP{p} ***")
            print(r)


