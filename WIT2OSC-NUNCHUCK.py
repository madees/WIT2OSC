import argparse
import asyncio
import datetime
import socket

from assets import device_model
from pythonosc.udp_client import SimpleUDPClient
import bleak

import WT_Nunchuck

# Bluetooth 5.0 client package
# see https://github.com/hbldh/bleak
#
# 扫描到的设备 Scanned devices
devices = []
# 蓝牙设备 BLEDevice
BLEDevice = None

#####################
# Function from WITMOTION SDK
# see https://github.com/WITMOTION/WitBluetooth_BWT901BLE5_0/tree/main/Python/BWT901BLE5.0_python_sdk
#
# 扫描蓝牙设备并过滤名称
# Scan Bluetooth devices and filter names
async def scan():
    global devices
    global BLEDevice
    find = []
    print(str(datetime.datetime.now()), "Scanning Bluetooth devices for 10 seconds...")
    try:
        devices = await bleak.BleakScanner.discover(timeout=10.0)
        n = 0
        print(str(datetime.datetime.now()), "Search ended")
        for d in devices:
            if d.name is not None and "WT" in d.name:
                n += 1
                find.append(d)
                print(n, ">", d)
        if len(find) == 0:
            print("No devices found in this search!")
        else:
            n = int(input("Choose one device number to connect (0 to quit): "))
            # quit if 0, set selected device address else
            if n == 0:
                print("Aborted.")
                return
            if 1 <= n <= len(find):
                BLEDevice = find[n - 1]
            else:
                print("Invalid device number.")
    except Exception as ex:
        print(str(datetime.datetime.now()), "Bluetooth search failed to start")
        print(ex)


# 指定MAC地址搜索并连接设备
# Specify MAC address to search and connect devices
async def scanByMac(device_mac):
    global BLEDevice
    print(str(datetime.datetime.now()), "Searching for", device_mac, "Bluetooth device to connect...")
    BLEDevice = await bleak.BleakScanner.find_device_by_address(device_mac, timeout=20)


# 数据更新时会调用此方法 This method will be called when data is updated
def updateData(DeviceModel):
    global client
    # 直接打印出设备数据字典 Directly print out the device data dictionary
    # AccX, AccY, AccZ, AsX, AsY, AsZ, AngX, AngY, AngZ, HX, HY, HZ, Q0, Q1, Q2, Q3
    # print(DeviceModel.deviceData)

    messages = {
        "/WT/angX": "AngX",
        "/WT/angY": "AngY",
        "/WT/angZ": "AngZ",
        "/WT/temp": "Temp",
        "/WT/joyX": "D0",
        "/WT/joyY": "D1",
        "/WT/joyC": "D2",
        "/WT/joyZ": "D3",
    }
    for address, key in messages.items():
        value = DeviceModel.get(key)
        if value is not None:
            client.send_message(address, value)


def parse_args():
    parser = argparse.ArgumentParser(description="Send WITMOTION sensor data over OSC.")
    parser.add_argument("--ip", default="127.0.0.1", help="OSC destination IP")
    parser.add_argument("--port", type=int, default=50061, help="OSC destination port")
    parser.add_argument("--mac", default="38:1E:C7:E4:EA:BB", help="Bluetooth device MAC address")
    parser.add_argument(
        "--mode",
        choices=("mac", "scan"),
        default="scan",
        help="Select the device by fixed MAC address or interactive discovery",
    )
    parser.add_argument(
        "--module",
        choices=("nunchuck", "standard"),
        default="standard",
        help="Use the standard WT9011DCL model or the historical Nunchuck model",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Print raw BLE notification frames",
    )
    return parser.parse_args()


#####################
# MAIN
if __name__ == '__main__':
    args = parse_args()
    # Network parameters for OSC connection
    localIP = socket.gethostbyname(socket.gethostname())
    
    # Start the bluetooth sensor system.
    try:
        if args.mode == "scan":
            asyncio.run(scan())
        else:
            asyncio.run(scanByMac(args.mac))
    except KeyboardInterrupt:
        print("Bluetooth scan interrupted.")
    
    # Start the OSC system.
    client = SimpleUDPClient(args.ip, args.port)
    print(
        str(datetime.datetime.now()),
        "OSC UDP client up and running on "
        + localIP
        + ":"
        + str(args.port)
        + " >> "
        + args.ip,
    )
    
    if BLEDevice is not None:
        # 创建设备 Create device
        if args.module == "nunchuck":
            device = WT_Nunchuck.DeviceModel(
                "WIT2OSC-Nunchuck",
                BLEDevice,
                updateData,
                debug=args.debug,
            )
        else:
            device = device_model.DeviceModel(
                "WIT2OSC-Standard",
                BLEDevice,
                updateData,
                debug=args.debug,
            )
        # 开始连接设备 Start connecting devices
        print(str(datetime.datetime.now()), "Start connecting device "+BLEDevice.address)
        try:
            asyncio.run(device.openDevice())
        except KeyboardInterrupt:
            print("Stopping device.")
        except Exception as ex:
            print(str(datetime.datetime.now()), "BLE connection failed:", ex)
    else:
        print("No BLEDevice was found!!")
    
    print(str(datetime.datetime.now()), "End.")
    # Properly close the system.