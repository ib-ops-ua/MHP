import glob, sys
from PIL import Image, ImageDraw, ImageFont
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
def sheet(prefix, tw, cols, names, out):
    ims = []
    for n in names:
        p = f'/tmp/layout/{prefix}-{n}.png'
        try: im = Image.open(p).convert('RGB')
        except: continue
        im = im.resize((tw, int(im.height * tw / im.width)))
        ims.append((n, im))
    th = max(i.height for _, i in ims) + 20
    rows = (len(ims) + cols - 1) // cols
    c = Image.new('RGB', (cols * (tw + 8), rows * th), 'white'); d = ImageDraw.Draw(c)
    for k, (n, im) in enumerate(ims):
        x, y = (k % cols) * (tw + 8), (k // cols) * th
        d.text((x + 2, y + 2), n, fill='black', font=f); c.paste(im, (x, y + 18))
    c.save(out); print(out, c.size)
A = ['home','learn','module','theory','gameMenu','play-quiz','play-matching','play-crossword','play-words','play-tf','practice','casePractice','case','library','library-scrolled','glossary','glossary-ua','reader-toc','reader-chapter','career','trials','arcade','chess','durak','settings']
for pre, tw, cols in [('p360-uk', 180, 9), ('p360-en', 180, 9), ('p412-uk', 180, 9), ('l740-uk', 370, 5), ('l740-en', 370, 5), ('l915-uk', 370, 5), ('tabP-uk', 200, 9), ('tabL-uk', 370, 5)]:
    for part in range(0, len(A), 9 if cols == 9 else 10):
        sheet(pre, tw, cols, A[part:part + (9 if cols == 9 else 10)], f'/tmp/layout/S-{pre}-{part}.png')
