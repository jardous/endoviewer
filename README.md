# endoviewer

A small, local Python/OpenCV viewer for a UseePlus USB endoscope. It requests
**1280 × 720 HD** instead of the camera's default 640 × 480 mode.

On the tested camera, both HD and VGA delivered **20 FPS**: 240 fully decoded
frames in a 12-second measurement, with no decoding errors. These measurements
describe this unit, not every camera sold with the same USB ID.

The viewer displays video locally. It does not upload or save camera images.

## Tested hardware

- USB ID: `2ce3:3828`
- Device: `Geek szitman supercamera`
- USB device version: `0x0100`
- JPEG protocol on interface 1, alternate 1, endpoints `0x01` / `0x81`
- Linux, Python 3.14, `supercamera` 0.1.0

Different firmware can use a different protocol despite sharing the same USB
ID. Raw-YUYV variants and other cameras have not been tested with this viewer.

## Run

You need Python 3.10 or newer, [uv](https://docs.astral.sh/uv/), and a working
system `libusb` installation.

```bash
git clone https://github.com/jardous/endoviewer.git
cd endoviewer
uv run endoviewer
```

Press **q** in the video window to quit and release the camera. Close other
camera viewers before starting this one.

Without uv:

```bash
python -m venv .venv
.venv/bin/pip install .
.venv/bin/endoviewer
```

## Linux USB permissions

If opening the camera fails with “Access denied”, add a device-specific rule.
This grants access to the active desktop user rather than making all USB
devices writable by everyone:

```bash
sudo tee /etc/udev/rules.d/70-usb-endoscope.rules >/dev/null <<'EOF'
SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", ATTR{idVendor}=="2ce3", ATTR{idProduct}=="3828", TAG+="uaccess"
EOF

sudo udevadm control --reload-rules
```

Unplug and reconnect the camera, then start the viewer again.

## How HD is enabled

The `supercamera` package does not expose a resolution setter. After its normal
startup, the viewer stops the data stream, selects MJPEG format 2 / frame index
3 using 26-byte PROBE and COMMIT requests, checks the committed mode, and starts
the stream again.

The request uses a 30-FPS frame interval, but the measured delivered rate on
this camera is 20 FPS. The actual decoded HD frames are 1280 × 720; the viewer
is not resizing VGA images to claim HD.

The dependency is pinned because the implementation uses the package's
internal USB handle. Negotiation failure raises an error instead of silently
continuing in VGA.

## Tests

Run the import smoke test without accessing a camera:

```bash
uv run python -m unittest discover -s tests -v
```

To test the real camera, close other viewers and run:

```bash
ENDOVIEWER_HARDWARE_TEST=1 uv run python -m unittest discover -s tests -v
```

The hardware test checks 20 HD frames, closes the camera, then reopens it and
checks another 20 frames. It waits for the USB reset performed by the upstream
driver before reopening. It does not create image files.

## Credits

- [supercamera](https://github.com/Revise-Robotics/supercamera-endoscope) provides
  the USB transport and JPEG frame handling.
- [jerometerry/useeplus](https://github.com/jerometerry/useeplus) documents the
  resolution negotiation used to enable the higher-resolution mode.
