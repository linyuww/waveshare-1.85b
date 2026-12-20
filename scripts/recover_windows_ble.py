"""Reset the Windows Bluetooth radio without removing paired devices.

This is useful when Windows keeps a stale BLE discovery or pairing session.
It only toggles the Bluetooth radio and leaves Wi-Fi, device bonds, and the
firmware unchanged.

Requires the WinRT Python packages already used by the BLE verification tools.
"""
import argparse
import asyncio
import sys

from winrt.windows.devices.radios import Radio, RadioKind, RadioState


async def reset_bluetooth_radio(settle_seconds: float) -> int:
    radios = await Radio.get_radios_async()
    bluetooth = next((radio for radio in radios if radio.kind == RadioKind.BLUETOOTH), None)
    if bluetooth is None:
        print("Bluetooth radio not found", file=sys.stderr)
        return 2
    print(f"Bluetooth radio: {bluetooth.name!r}, state={bluetooth.state}")
    off = await bluetooth.set_state_async(RadioState.OFF)
    print(f"Bluetooth off: {off}")
    await asyncio.sleep(settle_seconds)
    on = await bluetooth.set_state_async(RadioState.ON)
    print(f"Bluetooth on: {on}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settle", type=float, default=2.0, help="seconds to keep the radio off")
    args = parser.parse_args()
    if args.settle < 0:
        parser.error("--settle must be non-negative")
    return asyncio.run(reset_bluetooth_radio(args.settle))


if __name__ == "__main__":
    raise SystemExit(main())
