"""Assemble PCB-LAYOUT.pdf from renders.sh's outputs: top and bottom 3D renders, top copper + silkscreen,
bottom copper (mirrored). Needs Pillow and poppler's pdftoppm (any machine; plain python3).
Usage: python3 layout_pdf.py <out dir> <title, e.g. 'Frugal-IoT V0.4  -  65 x 37 mm, 2 layers'> <output.pdf>
"""
import os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps

O, TITLE, DST = sys.argv[1], sys.argv[2], sys.argv[3]
PW, PH, M = 2480, 1754, 90                    # page in pixels (A4 landscape at 210 dpi), margin


def crop(im, dark):
    """Crop to the board: drop the render's black floor or the PDF's white page."""
    g = ImageOps.grayscale(im)
    mask = g.point(lambda v: 255 if (v > 40 if dark else v < 245) else 0)
    return im.crop(mask.getbbox())


def raster(pdf):
    d = tempfile.mkdtemp()
    subprocess.run(['pdftoppm', '-r', '400', '-png', '-singlefile', pdf, f'{d}/p'], check=True)
    return Image.open(f'{d}/p.png').convert('RGB')


def font(size):
    for f in ('/System/Library/Fonts/Helvetica.ttc', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f, size)
    return ImageFont.load_default()


pages = []
for img, dark, caption in (
        (Image.open(f'{O}/render_top.png').convert('RGB'), True, 'Top (3D render); test points are labelled with their rail'),
        (Image.open(f'{O}/render_bottom.png').convert('RGB'), True,
         'Bottom (3D render) - pin labels: G = GND, V = 3V3_SW, 5V = J3 pin 4, numbers = GPIO'),
        (raster(f'{O}/copper_top.pdf'), False, 'Top copper + silkscreen'),
        (raster(f'{O}/copper_bottom.pdf'), False, 'Bottom copper (mirrored, seen from below)')):
    b = crop(img, dark)
    s = min((PW - 2 * M) / b.width, (PH - 3 * M) / b.height)
    b = b.resize((int(b.width * s), int(b.height * s)), Image.LANCZOS)
    p = Image.new('RGB', (PW, PH), 'white')
    p.paste(b, ((PW - b.width) // 2, 2 * M + (PH - 3 * M - b.height) // 2))
    ImageDraw.Draw(p).text((M, M - 20), f'{TITLE}  -  {caption}', fill='black', font=font(34))
    pages.append(p)
pages[0].save(DST, save_all=True, append_images=pages[1:], resolution=210)
print('wrote', DST, len(pages), 'pages')
