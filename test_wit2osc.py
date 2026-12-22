import unittest

import WT_Nunchuck


class WTNunchuckTests(unittest.TestCase):
    def test_receive_angle_frame_across_fragments(self):
        received = []
        device = WT_Nunchuck.DeviceModel("test", object(), received.append)

        frame = bytearray(20)
        frame[0] = 0x55
        frame[1] = 0x61

        device.onDataReceived(None, bytes(frame[:7]))
        self.assertEqual(len(received), 0)

        device.onDataReceived(None, bytes(frame[7:]))
        self.assertEqual(len(received), 1)
        self.assertEqual(received[0].get("AngX"), 0)
        self.assertEqual(received[0].get("AngY"), 0)
        self.assertEqual(received[0].get("AngZ"), 0)

    def test_read_register_command(self):
        self.assertEqual(
            WT_Nunchuck.DeviceModel.get_readBytes(0x40),
            [0xFF, 0xAA, 0x27, 0x40, 0],
        )

    def test_aux_ports_use_separate_status_registers(self):
        updates = []
        device = WT_Nunchuck.DeviceModel("test", object(), updates.append)

        for register, name, raw_value in (
            (0x41, "D0", 512),
            (0x42, "D1", -512),
            (0x43, "D2", 2048),
            (0x44, "D3", 4095),
        ):
            frame = bytearray(20)
            frame[0] = 0x55
            frame[1] = 0x71
            frame[2] = register
            frame[4:6] = raw_value.to_bytes(2, "little", signed=True)
            device.processData(bytes(frame))
            self.assertIn(name, device.deviceData)

        self.assertEqual(device.get("D0"), 1)
        self.assertEqual(device.get("D1"), 0)
        self.assertEqual(device.get("D2"), 1)
        self.assertEqual(device.get("D3"), 1)
        self.assertEqual(len(updates), 4)


if __name__ == "__main__":
    unittest.main()
