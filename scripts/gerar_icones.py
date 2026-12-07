"""Desenha os ícones da app (docs/icon-192.png, docs/icon-512.png, docs/apple-touch-icon.png).

O mesmo desenho da página de dezembro: um arco dourado de Lisboa a um pin, em azul-noite.
Corre-se à mão só quando o desenho mudar (precisa do Pillow); a recolha semanal não o usa.
"""
import os
from PIL import Image, ImageDraw

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def desenho(S=720):
    im = Image.new("RGB", (S, S))
    g = ImageDraw.Draw(im)
    for y in range(S):
        k = y / S
        g.line([(0, y), (S, y)], fill=tuple(int(a + (b - a) * k) for a, b in zip((22, 38, 96), (6, 15, 38))))
    for x, y, r in ((120, 130, 7), (300, 90, 5), (610, 520, 6), (420, 610, 5), (200, 330, 4), (640, 120, 5), (90, 420, 4)):
        g.ellipse([x - r, y - r, x + r, y + r], fill=(150, 172, 226))
    a, c, b = (160, 548), (220, 250), (512, 372)
    for i in range(401):
        k = i / 400
        x = (1 - k) ** 2 * a[0] + 2 * (1 - k) * k * c[0] + k * k * b[0]
        y = (1 - k) ** 2 * a[1] + 2 * (1 - k) * k * c[1] + k * k * b[1]
        g.ellipse([x - 15, y - 15, x + 15, y + 15], fill=(255, 201, 77))
    g.ellipse([a[0] - 40, a[1] - 40, a[0] + 40, a[1] + 40], fill=(255, 255, 255))
    g.ellipse([a[0] - 18, a[1] - 18, a[0] + 18, a[1] + 18], fill=(11, 21, 51))
    px, py, r = 512, 236, 92
    g.polygon([(px - 74, py + 54), (px + 74, py + 54), (px, py + 150)], fill=(255, 255, 255))
    g.ellipse([px - r, py - r, px + r, py + r], fill=(255, 255, 255))
    g.ellipse([px - 36, py - 36, px + 36, py + 36], fill=(255, 201, 77))
    return im


def main():
    im = desenho()
    for nome, lado in (("icon-192.png", 192), ("icon-512.png", 512), ("apple-touch-icon.png", 180)):
        im.resize((lado, lado), Image.LANCZOS).save(os.path.join(RAIZ, "docs", nome), "PNG", optimize=True)
        print(nome)


if __name__ == "__main__":
    main()
