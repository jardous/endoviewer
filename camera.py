"""Display a UseePlus USB endoscope's verified 1280 x 720 stream."""

import cv2
from supercamera import Camera


def set_hd_resolution(camera):
    # supercamera has no resolution setter, so use its existing USB handle.
    device = camera._dev
    device.write(0x01, bytes.fromhex("bb aa 06 00 00"), timeout=1000)
    device.set_interface_altsetting(interface=1, alternate_setting=0)
    device.set_interface_altsetting(interface=1, alternate_setting=1)

    settings = bytearray(26)
    settings[2] = 2  # MJPEG
    settings[3] = 3  # Verified 1280 x 720 mode on this camera
    settings[4:8] = (10_000_000 // 30).to_bytes(4, "little")
    for selector in (0x0100, 0x0200):  # PROBE, COMMIT
        written = device.ctrl_transfer(
            0x21, 0x01, selector, 1, settings, timeout=1000
        )
        if written != len(settings):
            raise RuntimeError("Could not configure the camera's HD mode.")

    committed = device.ctrl_transfer(0xA1, 0x81, 0x0200, 1, 26, timeout=1000)
    if len(committed) != 26 or committed[2] != 2 or committed[3] != 3:
        raise RuntimeError("The camera did not accept the HD resolution.")

    device.write(0x01, bytes.fromhex("bb aa 05 00 00"), timeout=1000)


def main():
    try:
        with Camera() as cam:
            set_hd_resolution(cam)
            while True:
                ret, frame = cam.read()
                if ret:
                    cv2.imshow("Endoscope", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
