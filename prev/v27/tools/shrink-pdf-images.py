#!/usr/bin/env python3
"""Re-encode the large JPEG pictures of a PDF at a lower resolution; text, vectors and page layout stay
as they are. Used for the heavy library books (owner decision 09.12.2026: «стиснемо ці книги»).
  python3 tools/shrink-pdf-images.py <in.pdf> <out.pdf> [max_side_px=800] [jpeg_quality=60]

Colour safety: a JPEG is decoded and written back in its own colour mode (RGB, grey or CMYK) without
any colour conversion, and the image's /ColorSpace and /Decode stay untouched, so colours do not shift
(an earlier version converted CMYK to RGB and inverted some pictures). Only JPEG images (and lossless
RGB/grey/CMYK pictures) larger than max_side are touched; their soft masks are resized to match."""
import io, sys
import pikepdf
from PIL import Image
from pikepdf import Name, PdfImage


def main(src, dst, side=800, q=60):
    pdf = pikepdf.open(src)
    done = 0
    for obj in pdf.objects:
        if not isinstance(obj, pikepdf.Stream) or obj.get('/Subtype') != Name.Image:
            continue
        flt = obj.get('/Filter')
        if flt not in (Name.DCTDecode, Name.FlateDecode) or max(int(obj.Width), int(obj.Height)) <= side:
            continue
        if flt == Name.FlateDecode:
            # Lossless pictures (e.g. a cover) become JPEG only in plain DeviceRGB/DeviceGray, 8 bits.
            if obj.get('/ColorSpace') not in (Name.DeviceRGB, Name.DeviceGray, Name.DeviceCMYK) or int(obj.get('/BitsPerComponent', 8)) != 8 or '/Decode' in obj:
                continue
        try:
            if flt == Name.DCTDecode:
                img = Image.open(io.BytesIO(obj.read_raw_bytes()))
            else:
                mode = {Name.DeviceRGB: 'RGB', Name.DeviceGray: 'L', Name.DeviceCMYK: 'CMYK'}[obj.get('/ColorSpace')]
                img = Image.frombytes(mode, (int(obj.Width), int(obj.Height)), obj.read_bytes())
                if mode == 'CMYK':
                    # Pillow writes CMYK JPEGs in the Adobe (inverted) convention that PDF viewers
                    # expect from JPEGs; plain CMYK samples must be inverted first (checked by rendering).
                    from PIL import ImageChops
                    img = ImageChops.invert(img)
            img.load()
        except Exception:
            continue  # a picture Pillow cannot read stays as it is
        if img.mode not in ('RGB', 'L', 'CMYK'):
            continue
        img.thumbnail((side, side), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, 'JPEG', quality=q, optimize=True)
        if buf.tell() >= len(obj.read_raw_bytes()):
            continue  # no gain
        obj.write(buf.getvalue(), filter=Name.DCTDecode)
        if '/DecodeParms' in obj:
            del obj['/DecodeParms']
        obj.Width, obj.Height = img.size
        smask = obj.get('/SMask')
        if smask is not None:
            m = PdfImage(smask).as_pil_image().convert('L').resize(img.size, Image.LANCZOS)
            smask.write(m.tobytes(), filter=None)
            for k in ('/Filter', '/DecodeParms'):
                if k in smask:
                    del smask[k]
            smask.Width, smask.Height = img.size
            smask.BitsPerComponent = 8
            smask.ColorSpace = Name.DeviceGray
        done += 1
    pdf.save(dst, compress_streams=True, object_stream_mode=pikepdf.ObjectStreamMode.generate)
    print(f'{done} images re-encoded')


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], int(a[2]) if len(a) > 2 else 800, int(a[3]) if len(a) > 3 else 60)
