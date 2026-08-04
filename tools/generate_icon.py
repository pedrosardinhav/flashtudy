import os
import zlib
import struct

path = os.path.join(os.path.dirname(__file__), '..', 'src-tauri', 'icons')
os.makedirs(path, exist_ok=True)

w = 16
h = 16
pixel = b'\x00\x00\x00\xff'  # black opaque
raw = b''
for _ in range(h):
    raw += b'\x00' + pixel * w
compressed = zlib.compress(raw)

png = b'\x89PNG\r\n\x1a\n'
png += struct.pack('>I', 13)
png += b'IHDR'
png += struct.pack('>I', w)
png += struct.pack('>I', h)
png += b'\x08\x06\x00\x00\x00'
png += struct.pack('>I', zlib.crc32(b'IHDR' + struct.pack('>I', w) + struct.pack('>I', h) + b'\x08\x06\x00\x00\x00') & 0xffffffff)

png += struct.pack('>I', len(compressed))
png += b'IDAT'
png += compressed
png += struct.pack('>I', zlib.crc32(b'IDAT' + compressed) & 0xffffffff)

png += struct.pack('>I', 0)
png += b'IEND'
png += struct.pack('>I', zlib.crc32(b'IEND') & 0xffffffff)

icon = b'\x00\x00\x01\x00' + struct.pack('<H', 1)
icon += struct.pack('<BBBBHHII', w, h, 0, 0, 1, 32, len(png), 6 + 16)
icon += png

with open(os.path.join(path, 'icon.ico'), 'wb') as f:
    f.write(icon)
print('created', os.path.join(path, 'icon.ico'))
