# Makes the home-screen icons (icon-192.png, icon-512.png) from the app logo.
import base64, io, sys
from PIL import Image
out = sys.argv[1] if len(sys.argv) > 1 else 'public'
logo = Image.open(io.BytesIO(base64.b64decode(open('app/logo-256.png.b64').read()))).convert('RGBA')
for n in (192, 512):
    bg = Image.new('RGBA', (n, n), (253, 248, 241, 255))
    s = int(n * 0.84)
    bg.alpha_composite(logo.resize((s, s), Image.LANCZOS), ((n - s) // 2, (n - s) // 2))
    bg.convert('RGB').save(f'{out}/icon-{n}.png', optimize=True)
print('icons ok')
