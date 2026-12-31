"""Room temperature and humidity for every record's meta (PROTOCOL.md section 4).

Reads a Sensirion SHT45 on the pi5's I2C bus (address 0x44, /dev/i2c-1; Pi pins 1 3V3, 3 SDA, 5 SCL, 6 GND)
with plain file I/O: no extra Python packages. If the sensor is missing or a read fails, the reading is None
and the reason goes in meta['room_sensor']; the record is still valid (a missing sensor never stops a capture).

  python3 roomsensor.py          one reading, printed (bench check after wiring)
  python3 roomsensor.py --test   self-test of the CRC and conversion, no hardware
"""
import fcntl, os, sys, time

BUS, ADDR = '/dev/i2c-1', 0x44
I2C_SLAVE = 0x0703          # linux/i2c-dev.h
MEASURE_HIGH = b'\xfd'      # high repeatability, no heater; max 8.3 ms (datasheet)


def crc8(data):
    """Sensirion CRC-8: polynomial 0x31, init 0xFF (datasheet example: 0xBEEF -> 0x92)."""
    crc = 0xFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ 0x31) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def convert(raw6):
    """6 bytes from the sensor -> (temp C, RH %), or ValueError on a CRC mismatch."""
    if len(raw6) != 6:
        raise ValueError(f'short read ({len(raw6)} bytes)')
    for i in (0, 3):
        if crc8(raw6[i:i + 2]) != raw6[i + 2]:
            raise ValueError('CRC mismatch')
    st, srh = raw6[0] << 8 | raw6[1], raw6[3] << 8 | raw6[4]
    return -45 + 175 * st / 65535, min(100.0, max(0.0, -6 + 125 * srh / 65535))


def read(fake=False):
    """-> dict(room_temp_C, room_rh_pct, room_sensor) for the record's meta."""
    if fake:
        return dict(room_temp_C=21.0, room_rh_pct=40.0, room_sensor='fake (capture --fake)')
    try:
        fd = os.open(BUS, os.O_RDWR)
    except OSError as e:
        return dict(room_temp_C=None, room_rh_pct=None, room_sensor=f'none: {BUS} ({e.strerror})')
    try:
        fcntl.ioctl(fd, I2C_SLAVE, ADDR)
        os.write(fd, MEASURE_HIGH)
        time.sleep(0.010)
        t, rh = convert(os.read(fd, 6))
        return dict(room_temp_C=round(t, 2), room_rh_pct=round(rh, 1), room_sensor=f'SHT45 0x{ADDR:02x} {BUS}')
    except (OSError, ValueError) as e:
        return dict(room_temp_C=None, room_rh_pct=None,
                    room_sensor=f'none: SHT45 0x{ADDR:02x} {BUS} ({getattr(e, "strerror", None) or e})')
    finally:
        os.close(fd)


def _test():
    assert crc8(b'\xbe\xef') == 0x92, 'datasheet CRC example'
    ok = lambda v: bytes([v >> 8, v & 0xFF, crc8(bytes([v >> 8, v & 0xFF]))])
    t, rh = convert(ok(0x6666) + ok(0x8000))          # 0x6666 = 0.4 of full scale -> 25.0 C; 0x8000 -> 56.5 %
    assert abs(t - 25.0) < 0.01 and abs(rh - 56.5) < 0.01, (t, rh)
    assert convert(ok(0) + ok(0))[1] == 0.0            # RH clamped at 0
    try:
        convert(b'\x66\x66\x00' + ok(0x8000)); raise AssertionError('bad CRC accepted')
    except ValueError:
        pass
    assert read(fake=True)['room_temp_C'] == 21.0
    print('roomsensor self-test OK')


if __name__ == '__main__':
    _test() if '--test' in sys.argv else print(read())
