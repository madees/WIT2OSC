# coding:UTF-8
import asyncio
import bleak


# 设备实例 Device instance
class DeviceModel:
    # region 属性 attribute
    # 设备名称 deviceName
    deviceName = "我的设备"

    # 设备数据字典 Device Data Dictionary
    deviceData = {}

    # 设备是否开启
    isOpen = False

    # 临时数组 Temporary array
    # endregion

    def __init__(self, deviceName, BLEDevice, callback_method, debug=False):
        print("Initialize device model")
        # 设备名称（自定义） Device Name
        self.deviceName = deviceName
        self.BLEDevice = BLEDevice
        self.client = None
        self.writer_characteristic = None
        self.isOpen = False
        self.callback_method = callback_method
        self.deviceData = {}
        self.TempBytes = bytearray()
        self._send_task = None
        self.debug = debug

    # region 获取设备数据 Obtain device data
    # 设置设备数据 Set device data
    def set(self, key, value):
        # 将设备数据存到键值 Saving device data to key values
        self.deviceData[key] = value

    # 获得设备数据 Obtain device data
    def get(self, key):
        # 从键值中获取数据，没有则返回None Obtaining data from key values
        if key in self.deviceData:
            return self.deviceData[key]
        else:
            return None

    # 删除设备数据 Delete device data
    def remove(self, key):
        # 删除设备键值
        del self.deviceData[key]

    # endregion

    # 打开设备 open Device
    async def openDevice(self):
        print("Opening device......")
        # 获取设备的服务和特征 Obtain the services and characteristic of the device
        async with bleak.BleakClient(self.BLEDevice, timeout=15) as client:
            self.client = client
            self.isOpen = True
            # 设备UUID常量 Device UUID constant
            target_service_uuid = "0000ffe5-0000-1000-8000-00805f9a34fb"
            target_characteristic_uuid_read = "0000ffe4-0000-1000-8000-00805f9a34fb"
            target_characteristic_uuid_write = "0000ffe9-0000-1000-8000-00805f9a34fb"
            notify_characteristic = None

            print("Matching services......")
            for service in client.services:
                if service.uuid == target_service_uuid:
                    print(f"Service: {service}")
                    print("Matching characteristic......")
                    for characteristic in service.characteristics:
                        if characteristic.uuid == target_characteristic_uuid_read:
                            notify_characteristic = characteristic
                        if characteristic.uuid == target_characteristic_uuid_write:
                            self.writer_characteristic = characteristic
                    if notify_characteristic:
                        break

            if notify_characteristic:
                print(f"Characteristic: {notify_characteristic}")
                # 设置通知以接收数据 Set up notifications to receive data
                await client.start_notify(notify_characteristic.uuid, self.onDataReceived)

                if self.writer_characteristic:
                    await self.configureAuxPorts()
                    print("Reading D0..D3")
                    await asyncio.sleep(0.2)
                    self._send_task = asyncio.create_task(self.sendDataTh())

                # 保持连接打开 Keep connected and open
                try:
                    while self.isOpen:
                        await asyncio.sleep(1)
                except asyncio.CancelledError:
                    pass
                finally:
                    self.isOpen = False
                    if self._send_task is not None:
                        self._send_task.cancel()
                        try:
                            await self._send_task
                        except asyncio.CancelledError:
                            pass
                    try:
                        await client.stop_notify(notify_characteristic.uuid)
                    except Exception as ex:
                        print("Could not stop BLE notifications:", ex)
                    if client.is_connected:
                        try:
                            await client.disconnect()
                            print("BLE connection closed.")
                        except Exception as ex:
                            print("Could not close BLE connection:", ex)
            else:
                print("No matching services or characteristic found")

    # 关闭设备  close Device
    def closeDevice(self):
        self.isOpen = False
        print("The device is turned off")

    async def sendDataTh(self):
        while self.isOpen:
            await self.readReg(0x40)
            await asyncio.sleep(0.1)
            await self.readReg(0x41)
            await asyncio.sleep(0.1)
            await self.readReg(0x42)
            await asyncio.sleep(0.1)
            await self.readReg(0x43)
            await asyncio.sleep(0.1)
            await self.readReg(0x44)
            await asyncio.sleep(0.1)

    async def configureAuxPorts(self):
        # WT901BLE firmware may not expose ADC values on D0-D3.
        # Digital input is the safest mode for D0-D3 diagnostic and control.
        await self.unlock()
        await asyncio.sleep(0.1)
        await self.sendData(self.get_writeBytes(0x0E, 0x01))
        await asyncio.sleep(0.1)
        await self.sendData(self.get_writeBytes(0x0F, 0x01))
        await asyncio.sleep(0.1)
        await self.sendData(self.get_writeBytes(0x10, 0x01))
        await asyncio.sleep(0.1)
        await self.sendData(self.get_writeBytes(0x11, 0x01))
        await asyncio.sleep(0.1)
        await self.save()

    # region 数据解析 data analysis
    # 串口数据处理  Serial port data processing
    def onDataReceived(self, sender, data):
        if self.debug:
            print("BLE RX:", bytes(data).hex(" "))
        self.TempBytes.extend(data)
        while len(self.TempBytes) >= 20:
            if self.TempBytes[0] != 0x55:
                del self.TempBytes[0]
                continue
            if self.TempBytes[1] not in (0x61, 0x71):
                del self.TempBytes[0]
                continue
            frame = bytes(self.TempBytes[:20])
            del self.TempBytes[:20]
            self.processData(frame)

    # 数据解析 data analysis
    def processData(self, Bytes):
        if Bytes[1] == 0x61:
            Ax = self.getSignInt16(Bytes[3] << 8 | Bytes[2]) / 32768 * 16
            Ay = self.getSignInt16(Bytes[5] << 8 | Bytes[4]) / 32768 * 16
            Az = self.getSignInt16(Bytes[7] << 8 | Bytes[6]) / 32768 * 16
            Gx = self.getSignInt16(Bytes[9] << 8 | Bytes[8]) / 32768 * 2000
            Gy = self.getSignInt16(Bytes[11] << 8 | Bytes[10]) / 32768 * 2000
            Gz = self.getSignInt16(Bytes[13] << 8 | Bytes[12]) / 32768 * 2000
            AngX = self.getSignInt16(Bytes[15] << 8 | Bytes[14]) / 32768 * 180
            AngY = self.getSignInt16(Bytes[17] << 8 | Bytes[16]) / 32768 * 180
            AngZ = self.getSignInt16(Bytes[19] << 8 | Bytes[18]) / 32768 * 180
            self.set("AccX", round(Ax, 3))
            self.set("AccY", round(Ay, 3))
            self.set("AccZ", round(Az, 3))
            self.set("AsX", round(Gx, 3))
            self.set("AsY", round(Gy, 3))
            self.set("AsZ", round(Gz, 3))
            self.set("AngX", round(AngX, 3))
            self.set("AngY", round(AngY, 3))
            self.set("AngZ", round(AngZ, 3))
            self.callback_method(self)
        else:
            # D0-D3 aux ports use separate 0x41-0x44 status registers.
            if Bytes[2] in (0x41, 0x42, 0x43, 0x44):
                port_value = self.getSignInt16(Bytes[5] << 8 | Bytes[4])
                port_index = Bytes[2] - 0x41
                port_name = f"D{port_index}"
                port_value = 1 if port_value > 0 else 0
                self.set(port_name, port_value)
                self.callback_method(self)
            # Temperature readout
            elif Bytes[2] == 0x40:
                temp = self.getSignInt16(Bytes[5] << 8 | Bytes[4]) / 100
                self.set("Temp", round(temp, 1))
                self.callback_method(self)
            else:
                pass

    # 获得int16有符号数 Obtain int16 signed number
    @staticmethod
    def getSignInt16(num):
        if num >= pow(2, 15):
            num -= pow(2, 16)
        return num

    # endregion

    # 发送串口数据 Sending serial port data
    async def sendData(self, data):
        try:
            if self.client is None or not self.client.is_connected:
                return
            if self.writer_characteristic is not None:
                await self.client.write_gatt_char(
                    self.writer_characteristic.uuid,
                    bytes(value for value in data if value is not None),
                )
        except Exception as ex:
            print(ex)

    # 读取寄存器 read register
    async def readReg(self, regAddr):
        # 封装读取指令并向串口发送数据 Encapsulate read instructions and send data to the serial port
        await self.sendData(self.get_readBytes(regAddr))

    # 写入寄存器 Write Register
    async def writeReg(self, regAddr, sValue):
        # 解锁 unlock
        await self.unlock()
        await asyncio.sleep(0.1)
        # 封装写入指令并向串口发送数据
        await self.sendData(self.get_writeBytes(regAddr, sValue))
        await asyncio.sleep(0.1)
        # 保存 save
        await self.save()

    # 读取指令封装 Read instruction encapsulation
    @staticmethod
    def get_readBytes(regAddr):
        # 初始化
        tempBytes = [None] * 5
        tempBytes[0] = 0xff
        tempBytes[1] = 0xaa
        tempBytes[2] = 0x27
        tempBytes[3] = regAddr
        tempBytes[4] = 0
        return tempBytes

    # 写入指令封装 Write instruction encapsulation
    @staticmethod
    def get_writeBytes(regAddr, rValue):
        # 初始化
        tempBytes = [None] * 5
        tempBytes[0] = 0xff
        tempBytes[1] = 0xaa
        tempBytes[2] = regAddr
        tempBytes[3] = rValue & 0xff
        tempBytes[4] = rValue >> 8
        return tempBytes

    # 解锁 unlock
    async def unlock(self):
        cmd = self.get_writeBytes(0x69, 0xb588)
        await self.sendData(cmd)

    # 保存 save
    async def save(self):
        cmd = self.get_writeBytes(0x00, 0x0000)
        await self.sendData(cmd)
