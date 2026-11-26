import os
import time
import unittest

import usb.core
import usb.util

from camera import Camera, main, set_hd_resolution


class ImportTests(unittest.TestCase):
    def test_entry_points(self):
        self.assertTrue(callable(main))
        self.assertTrue(callable(set_hd_resolution))


@unittest.skipUnless(
    os.environ.get("ENDOVIEWER_HARDWARE_TEST") == "1",
    "Set ENDOVIEWER_HARDWARE_TEST=1 to use the real camera.",
)
class HardwareTests(unittest.TestCase):
    def wait_for_usb_reset(self):
        deadline = time.monotonic() + 5
        previous_address = None
        stable_since = None
        while time.monotonic() < deadline:
            device = None
            try:
                device = usb.core.find(idVendor=0x2CE3, idProduct=0x3828)
                if device is None:
                    previous_address = None
                    stable_since = None
                else:
                    device.get_active_configuration()
                    address = (device.bus, device.address)
                    now = time.monotonic()
                    if address != previous_address:
                        previous_address = address
                        stable_since = now
                    elif stable_since is not None and now - stable_since >= 0.3:
                        return
            except usb.core.USBError:
                previous_address = None
                stable_since = None
            finally:
                if device is not None:
                    usb.util.dispose_resources(device)
            time.sleep(0.1)
        self.fail("Camera did not become ready after the driver's USB reset.")

    def test_hd_capture_and_reopen(self):
        device = usb.core.find(idVendor=0x2CE3, idProduct=0x3828)
        self.assertIsNotNone(device, "Connect the endoscope before testing.")

        claimed = []
        try:
            for interface in (0, 1):
                usb.util.claim_interface(device, interface)
                claimed.append(interface)
            alternate = device.ctrl_transfer(
                0x81, 0x0A, 0, 1, 1, timeout=1000
            )[0]
            self.assertEqual(
                alternate, 0, "Close the other camera viewer before testing."
            )
        finally:
            for interface in reversed(claimed):
                usb.util.release_interface(device, interface)
            usb.util.dispose_resources(device)

        for attempt in range(2):
            with self.subTest(attempt=attempt + 1):
                if attempt:
                    self.wait_for_usb_reset()
                with Camera(timeout=2.0) as camera:
                    set_hd_resolution(camera)
                    for _ in range(20):
                        success, frame = camera.read()
                        self.assertTrue(success, "Failed to receive a frame.")
                        self.assertEqual(frame.shape[:2], (720, 1280))


if __name__ == "__main__":
    unittest.main()
