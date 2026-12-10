#!/usr/bin/env python3
"""Upload a folder to a CircuitPython board over the serial raw REPL (no pyserial needed)."""
import binascii, fcntl, os, select, struct, sys, termios, time, tty

port, src = sys.argv[1], sys.argv[2]
fd = os.open(port, os.O_RDWR | os.O_NOCTTY)
tty.setraw(fd)
a = termios.tcgetattr(fd)
a[4] = a[5] = termios.B115200
termios.tcsetattr(fd, termios.TCSANOW, a)
# Release DTR/RTS so the ESP32 auto-reset circuit doesn't hold the chip in reset/bootloader.
fcntl.ioctl(fd, termios.TIOCMBIC, struct.pack("I", termios.TIOCM_DTR | termios.TIOCM_RTS))
SEEN = bytearray()


def drain(t=0.3):
    buf = b""
    end = time.time() + t
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.05)
        if r:
            chunk = os.read(fd, 4096)
            buf += chunk
            SEEN.extend(chunk)
            end = time.time() + t
    return buf


def read_until(marker, timeout=15):
    buf = b""
    end = time.time() + timeout
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.1)
        if r:
            chunk = os.read(fd, 4096)
            buf += chunk
            SEEN.extend(chunk)
            if marker in buf:
                return buf
    raise TimeoutError("waiting for %r, got %r" % (marker, buf[-200:]))


def enter_raw():
    for _ in range(4):
        os.write(fd, b"\r\x03")
        time.sleep(0.3)
    drain(1.0)
    os.write(fd, b"\r\x01")
    buf = read_until(b"raw REPL; CTRL-B to exit", 10)
    # The ">" prompt usually arrives in the same chunk as the banner.
    if b">" not in buf.split(b"CTRL-B to exit")[-1]:
        read_until(b">", 5)


def run(code, timeout=20):
    data = code.encode()
    for i in range(0, len(data), 128):
        os.write(fd, data[i:i + 128])
        time.sleep(0.01)
    os.write(fd, b"\x04")
    resp = read_until(b"\x04>", timeout)
    resp = resp[resp.find(b"OK") + 2:]
    out, err = (resp.split(b"\x04") + [b"", b""])[:2]
    if err.strip():
        raise RuntimeError(err.decode(errors="replace"))
    return out.decode(errors="replace")


print("Waiting for CircuitPython REPL (first boot formats the filesystem)...")
drain(1.0)
for attempt in range(10):
    try:
        enter_raw()
        break
    except TimeoutError:
        time.sleep(2)
else:
    dump = bytes(SEEN[-1500:])
    open("/tmp/sparkle-serial-debug.log", "wb").write(bytes(SEEN))
    os.chmod("/tmp/sparkle-serial-debug.log", 0o644)
    print("Could not reach the REPL. Last output from the board:")
    print(dump.decode(errors="replace"))
    sys.exit(1)

print(run("import os\nprint(os.uname().machine)").strip())
try:
    run("import storage\nstorage.remount('/', False)")
except RuntimeError as e:
    print("(remount skipped:", str(e).strip().splitlines()[-1], ")")

files = []
for root, dirs, names in os.walk(src):
    rel = os.path.relpath(root, src)
    if rel != ".":
        path = "/" + rel
        run("import os\ntry:\n os.mkdir(%r)\nexcept OSError:\n pass" % path)
    for n in names:
        if n.endswith(".example"):
            continue
        files.append((os.path.join(root, n), "/" + os.path.normpath(os.path.join(rel, n))))
# code.py last
files.sort(key=lambda f: f[1] == "/code.py")
for local, remote in files:
    data = open(local, "rb").read()
    run("import binascii\nf=open(%r,'wb')" % remote)
    for i in range(0, len(data), 768):
        b64 = binascii.b2a_base64(data[i:i + 768]).strip().decode()
        run("f.write(binascii.a2b_base64(%r))" % b64)
    run("f.close()")
    print("  wrote %s (%d bytes)" % (remote, len(data)))

print("Upload complete. Rebooting into code.py...")
os.write(fd, b"\x02")
time.sleep(0.3)
os.write(fd, b"\x04")
log = open("/tmp/sparkle-boot.log", "wb")
end = time.time() + 150
while time.time() < end:
    r, _, _ = select.select([fd], [], [], 0.2)
    if r:
        chunk = os.read(fd, 4096)
        log.write(chunk)
        log.flush()
        sys.stdout.write(chunk.decode(errors="replace"))
        sys.stdout.flush()
log.close()
os.chmod("/tmp/sparkle-boot.log", 0o644)
