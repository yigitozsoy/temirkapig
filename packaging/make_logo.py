"""temir kapıg işaretleri: Göktürk 𐰴 (q) ve 𐱅 (t) harfleri bitişik, üstlerinde iki yana taşan lento (kapı).

Harfler Segoe UI Historic'ten (Windows ile gelir). Çıktılar:
  temirkapig/assets/logo.png  beyaz, saydam (arayüzde temaya göre boyanır)
  temirkapig/assets/logo.ico  açık gri yuvarlak kare üstünde koyu işaret, 16–256
  temirkapig/assets/seal.png  mühür: halka, lento halkanın kirişi (README, hakkında)
Kullanım: python packaging/make_logo.py
"""
import os
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "temirkapig" / "assets"
FONT = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "seguihis.ttf"

# yazı tipi birimi: harf yüksekliği 1434, çizgi kalınlığı 168, iki harfin mürekkep genişliği 680
H, ST, WQ, WT = 1434, 168, 680, 680
OVER = 0.07     # lentonun iki yandan taşması (toplam genişliğin oranı)
K = 1.0         # birim → piksel (render sırasında değişir)


def glyph(ch, height_px):
    """Harfin mürekkebini kırpıp verilen yüksekliğe ölçekler (L maskesi)."""
    f = ImageFont.truetype(str(FONT), 2400)
    im = Image.new("L", (2600, 2600), 0)
    ImageDraw.Draw(im).text((100, 0), ch, font=f, fill=255)
    im = im.crop(im.getbbox())
    w = round(im.width * height_px / im.height)
    return im.resize((w, height_px), Image.LANCZOS)


def mark(k):
    """Tek direk + taşan lento, k piksel/birim. (L maskesi)"""
    w = WQ + WT
    ox = OVER * w
    W, Hh = round((w + 2 * ox) * k), round(H * k)
    m = Image.new("L", (W, Hh), 0)
    q, t = glyph("\U00010C34", Hh), glyph("\U00010C45", Hh)
    m.paste(255, (round(ox * k), 0), q)
    m.paste(255, (round((ox + WQ) * k), 0), t)
    d = ImageDraw.Draw(m)
    d.rectangle([0, 0, W - 1, round(ST * k) - 1], fill=255)
    d.rectangle([round((ox + WQ - ST) * k), 0, round((ox + WQ + ST) * k) - 1, Hh - 1], fill=255)  # dikiş kalmasın
    return m


def seal(k, R_k=0.6):
    """Mühür: halka, lento halkanın kirişi, harfler altında bitişik. (L maskesi)"""
    w = WQ + WT
    R = H * R_k + ST
    c = R + ST / 2
    y0 = c - H / 2 - ST / 2
    S = round(2 * c * k)
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    inner = Image.new("L", (S, S), 0)
    di = ImageDraw.Draw(inner)
    di.rectangle([0, round(y0 * k), S, round((y0 + ST) * k) - 1], fill=255)
    hp = round(H * k)
    q, t = glyph("\U00010C34", hp), glyph("\U00010C45", hp)
    x0 = (c - w / 2) * k
    inner.paste(255, (round(x0), round((y0 + ST) * k)), q)
    inner.paste(255, (round(x0 + WQ * k), round((y0 + ST) * k)), t)
    di.rectangle([round(x0 + (WQ - ST) * k), round(y0 * k), round(x0 + (WQ + ST) * k) - 1,
                  round((y0 + ST) * k) + hp - 1], fill=255)
    clip = Image.new("L", (S, S), 0)
    ImageDraw.Draw(clip).ellipse([(c - R) * k, (c - R) * k, (c + R) * k, (c + R) * k], fill=255)
    m = ImageChops.multiply(inner, clip)
    d = ImageDraw.Draw(m)
    d.ellipse([(c - R - ST / 2) * k, (c - R - ST / 2) * k, (c + R + ST / 2) * k, (c + R + ST / 2) * k],
              outline=255, width=round(ST * k))
    return m


def solid(mask, rgb):
    im = Image.new("RGBA", mask.size, rgb + (0,))
    im.putalpha(mask)
    return im


def fit(mask, size):
    """Maskeyi size × size kareye ortalar (en uzun kenar = size)."""
    s = size / max(mask.size)
    m = mask.resize((max(1, round(mask.width * s)), max(1, round(mask.height * s))), Image.LANCZOS)
    out = Image.new("L", (size, size), 0)
    out.paste(m, ((size - m.width) // 2, (size - m.height) // 2))
    return out


def tile(size, mask_hi):
    """Simge karosu: açık gri dikey geçişli yuvarlak kare, ince kenar, koyu işaret."""
    ss = 4
    S = size * ss
    grad = Image.new("RGB", (1, S))
    for y in range(S):
        v = round(236 - (236 - 191) * y / (S - 1))
        grad.putpixel((0, y), (v, v, v))
    grad = grad.resize((S, S))
    shape = Image.new("L", (S, S), 0)
    r = round(S * 0.19)
    ImageDraw.Draw(shape).rounded_rectangle([0, 0, S - 1, S - 1], r, fill=255)
    edge = Image.new("L", (S, S), 0)
    ImageDraw.Draw(edge).rounded_rectangle([0, 0, S - 1, S - 1], r, outline=255, width=max(ss, round(S / 96)))
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    im.paste(grad, (0, 0), shape)
    im.paste((150, 150, 150), (0, 0), edge)
    pad = 0.22 if size > 24 else 0.14
    inner = round(S * (1 - 2 * pad))
    m = fit(mask_hi, inner)
    im.paste((24, 24, 24), ((S - inner) // 2, (S - inner) // 2), m)
    return im.resize((size, size), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    hi = mark(1.0)                                        # ~1550 × 1434
    logo = hi.resize((round(hi.width * 306 / hi.height), 306), Image.LANCZOS)
    solid(logo, (255, 255, 255)).save(OUT / "logo.png")
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    tiles = [tile(s, hi) for s in sizes]
    tiles[-1].save(OUT / "logo.ico", sizes=[(s, s) for s in sizes], append_images=tiles[:-1])
    tiles[-1].save(OUT / "logo-256.png")
    sh = seal(0.5)
    sh = sh.resize((512, 512), Image.LANCZOS)
    solid(sh, (255, 255, 255)).save(OUT / "seal.png")
    print("written:", ", ".join(p.name for p in sorted(OUT.iterdir())))


if __name__ == "__main__":
    main()
