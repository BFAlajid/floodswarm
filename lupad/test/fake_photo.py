"""Makes a small JPEG with the same position fields a DJI drone writes (EXIF GPS and DJI's own XMP notes)."""

import struct
from PIL import Image, ImageDraw


def photo(path, lon, lat, i, up=95.0):
    im = Image.new("RGB", (800, 600), (120, 140, 110))
    d = ImageDraw.Draw(im)
    d.rectangle([330, 0, 470, 600], fill=(100, 110, 130))
    d.rectangle([0, 250, 800, 330], fill=(90, 105, 140))
    d.text((30, 30), f"test photo {i}", fill="white")
    im.save(path, quality=80)
    dms = lambda v: [(int(v), 1), (int(v % 1 * 60), 1), (round(v * 3600 % 60 * 10000), 10000)]
    date = b"2026:12:24 21:00:00\0"

    # TIFF: top directory (Exif, GPS pointers), then Exif with the date, then GPS
    def ifd(entries, base):
        head, data = struct.pack("<H", len(entries)), b""
        off = base + 2 + 12 * len(entries) + 4
        for tag, typ, n, val in entries:
            raw = val if isinstance(val, bytes) else struct.pack("<I", val)
            if len(raw) > 4:
                head += struct.pack("<HHII", tag, typ, n, off + len(data))
                data += raw
            else:
                head += struct.pack("<HHI", tag, typ, n) + raw.ljust(4, b"\0")
        return head + struct.pack("<I", 0) + data

    rat = lambda t: b"".join(struct.pack("<II", *x) for x in t)
    top_len = 2 + 24 + 4
    e = ifd([(0x9003, 2, 20, date)], 8 + top_len)
    g = ifd(
        [(1, 2, 2, b"N\0"), (2, 5, 3, rat(dms(lat))), (3, 2, 2, b"E\0"), (4, 5, 3, rat(dms(lon)))], 8 + top_len + len(e)
    )
    tiff = (
        b"II*\0"
        + struct.pack("<I", 8)
        + ifd([(0x8769, 4, 1, 8 + top_len), (0x8825, 4, 1, 8 + top_len + len(e))], 8)
        + e
        + g
    )
    xmp = (
        b'http://ns.adobe.com/xap/1.0/\0<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:Description xmlns:drone-dji="http://www.dji.com/drone-dji/1.0/" drone-dji:RelativeAltitude="+%.2f" drone-dji:GimbalYawDegree="+12.30" drone-dji:GimbalPitchDegree="-90.00"/></x:xmpmeta>'
        % up
    )
    seg = lambda b: b"\xff\xe1" + struct.pack(">H", len(b) + 2) + b
    j = open(path, "rb").read()
    open(path, "wb").write(j[:2] + seg(b"Exif\0\0" + tiff) + seg(xmp) + j[2:])
    return path
