import asyncio
from bleak import BleakScanner, BleakClient

UUID_NOTIFY = "0000ffe4-0000-1000-8000-00805f9a34fb"
UUID_WRITE  = "0000ffe9-0000-1000-8000-00805f9a34fb"
last_states = {}
rx_buffer = bytearray()

def on_receive(sender, data: bytearray):
    global rx_buffer
    rx_buffer.extend(data)
    while len(rx_buffer) >= 11:
        if rx_buffer[0] != 0x55:
            del rx_buffer[0]
            continue

        if rx_buffer[1] == 0x55:
            frame = bytes(rx_buffer[:11])
            del rx_buffer[:11]
            for port in range(4):
                offset = 2 + port * 2
                raw = (frame[offset + 1] << 8) | frame[offset]
                signed = raw - 65536 if raw >= 32768 else raw
                logical = 1 if signed > 0 else 0
                if last_states.get(port) != logical:
                    last_states[port] = logical
                    print(
                        f"FLUX D{port}: raw={raw} signed={signed} "
                        f"logique={logical}"
                    )
            continue

        if rx_buffer[1] == 0x71:
            if len(rx_buffer) < 20:
                break
            frame = bytes(rx_buffer[:20])
            del rx_buffer[:20]
            if len(frame) >= 6 and 0x41 <= frame[2] <= 0x44:
                raw = (frame[5] << 8) | frame[4]
                signed = raw - 65536 if raw >= 32768 else raw
                port = frame[2] - 0x41
                logical = 1 if signed > 0 else 0
                if last_states.get(port) != logical:
                    last_states[port] = logical
                    print(
                        f"LECTURE D{port}: raw={raw} signed={signed} "
                        f"logique={logical}"
                    )
            continue

        del rx_buffer[0]

async def main():
    device = await BleakScanner.find_device_by_filter(
        lambda d, ad: d.name and (
            "WT901" in d.name
            or "WTWT" in d.name
            or "HC-06" in d.name
        )
    )
    if not device:
        print("Capteur introuvable.")
        return

    async with BleakClient(device) as client:
        await client.start_notify(UUID_NOTIFY, on_receive)

        # 1. DÉVERROUILLAGE OBLIGATOIRE
        print("1. Déverrouillage...")
        await client.write_gatt_char(UUID_WRITE, bytes.fromhex("FF AA 69 88 B5"))
        await asyncio.sleep(0.1)

        # 2. Configuration D0, D1, D2, D3 en Entrée Numérique (0x01) pour tester
        print("2. Configuration des ports...")
        for reg in ["0E", "0F", "10", "11"]:
            await client.write_gatt_char(UUID_WRITE, bytes.fromhex(f"FF AA {reg} 01 00"))
            await asyncio.sleep(0.1)

        # 3. Activer la sortie continue des ports
        print("3. Activation du masque Port...")
        await client.write_gatt_char(UUID_WRITE, bytes.fromhex("FF AA 02 3E 00"))
        await asyncio.sleep(0.1)

        # 4. Sauvegarde
        print("4. Sauvegarde...")
        await client.write_gatt_char(UUID_WRITE, bytes.fromhex("FF AA 00 00 00"))
        await asyncio.sleep(0.2)

        # 5. Flux continu
        print("5. Flux continu actif (manipulez les boutons et potentiometres)...")
        try:
            while True:
                for reg in (0x41, 0x42, 0x43, 0x44):
                    cmd = bytes([0xFF, 0xAA, 0x27, reg, 0x00])
                    await client.write_gatt_char(UUID_WRITE, cmd)
                    await asyncio.sleep(0.05)
        except asyncio.CancelledError:
            pass

if __name__ == "__main__":
    asyncio.run(main())
