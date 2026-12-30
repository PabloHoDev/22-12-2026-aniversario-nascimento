"""Gera o vídeo pixel art "22/12" (Reels 1080x1920, 30 fps).

Toda a arte é desenhada em código numa tela de 270x480 e ampliada 4x (vizinho
mais próximo), o que mantém o pixel nítido. Os textos são desenhados por cima,
na resolução final, com a fonte Pixelify Sans.

Uso:
  python src/video.py test 3 10 17 ...   -> quadros de teste em out/frames/
  python src/video.py render             -> out/video-sem-audio.mp4
"""
import math
import os
import random
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")
FONT = os.path.join(ROOT, "assets", "fonts", "Nunito.ttf")
WEIGHTS = {"Bold": "Black", "SemiBold": "ExtraBold", "Medium": "Bold"}

LW, LH, S = 270, 480, 4
W, H = LW * S, LH * S
FPS = 30
DUR = 60.0  # definido pela linha do tempo da versão

# ---------------------------------------------------------------- utilidades


def cl(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def P(t, a, b):
    return cl((t - a) / (b - a))


def ease(k):
    return 1 - (1 - k) ** 3


def ease_io(k):
    return k * k * (3 - 2 * k)


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, k):
    a, b = (hexc(a) if isinstance(a, str) else a), (hexc(b) if isinstance(b, str) else b)
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def shade(c, k):
    """Sombra com deslocamento de matiz para o frio (azul-violeta), em vez de só escurecer com preto."""
    return mix(c, "#1b1834", k)


def grad(img, y0, y1, c0, c1, x0=0, x1=None):
    d = ImageDraw.Draw(img)
    x1 = img.width - 1 if x1 is None else x1
    for y in range(y0, y1 + 1):
        d.line([(x0, y), (x1, y)], fill=mix(c0, c1, (y - y0) / max(1, y1 - y0)))


def multi_grad(stops, k):
    """Interpola numa lista de (pos, cor)."""
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        if k <= p1:
            return mix(c0, c1, (k - p0) / (p1 - p0))
    return hexc(stops[-1][1]) if isinstance(stops[-1][1], str) else stops[-1][1]


_fonts = {}


def font(size, weight="Bold"):
    key = (size, weight)
    if key not in _fonts:
        f = ImageFont.truetype(FONT, size)
        f.set_variation_by_name(WEIGHTS.get(weight, weight))
        _fonts[key] = f
    return _fonts[key]


def wrap(text, f, maxw):
    lines, cur = [], ""
    for w in text.split(" "):
        test = (cur + " " + w).strip()
        if f.getlength(test) <= maxw:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


class Pen:
    """Desenha formas em coordenadas locais (origem + escala) na tela baixa."""

    def __init__(self, img, ox, oy, s=1.0):
        self.d = ImageDraw.Draw(img)
        self.ox, self.oy, self.s = ox, oy, s

    def p(self, x, y):
        return (int(round(self.ox + x * self.s)), int(round(self.oy + y * self.s)))

    def poly(self, pts, c):
        self.d.polygon([self.p(x, y) for x, y in pts], fill=c)

    def ell(self, x0, y0, x1, y1, c):
        a, b = self.p(x0, y0), self.p(x1, y1)
        self.d.ellipse([a, (max(a[0], b[0]), max(a[1], b[1]))], fill=c)

    def rect(self, x0, y0, x1, y1, c):
        a, b = self.p(x0, y0), self.p(x1, y1)
        self.d.rectangle([a, (max(a[0], b[0]), max(a[1], b[1]))], fill=c)

    def rrect(self, x0, y0, x1, y1, r, c):
        a, b = self.p(x0, y0), self.p(x1, y1)
        self.d.rounded_rectangle([a, b], radius=max(1, int(round(r * self.s))), fill=c)

    def line(self, pts, c, w=1):
        self.d.line([self.p(x, y) for x, y in pts], fill=c, width=max(1, int(round(w * self.s))))

    def dot(self, x, y, c, r=0):
        a = self.p(x, y)
        self.d.rectangle([a, (a[0] + r, a[1] + r)], fill=c)

    def arc(self, x0, y0, x1, y1, start, end, c, w=1):
        a, b = self.p(x0, y0), self.p(x1, y1)
        self.d.arc([a, b], start, end, fill=c, width=max(1, int(round(w * self.s))))


OUTLINE = (30, 20, 26)


def outlined(img, fn, *args, color=OUTLINE, **kw):
    """Desenha um personagem numa camada própria e aplica contorno de 1 pixel (estilo pixel art).

    O contorno usa vizinhança em cruz (sem cantos), como no pixel art feito à mão.
    """
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fn(lay, *args, **kw)
    a = np.asarray(lay.split()[3]) > 0
    g = a.copy()
    g[1:, :] |= a[:-1, :]
    g[:-1, :] |= a[1:, :]
    g[:, 1:] |= a[:, :-1]
    g[:, :-1] |= a[:, 1:]
    ring = Image.fromarray(((g & ~a) * 255).astype(np.uint8))
    base = img.convert("RGBA")
    base.paste(Image.new("RGBA", img.size, color + (255,)), (0, 0), ring)
    base.alpha_composite(lay)
    img.paste(base.convert("RGB"))
    return img


# ------------------------------------------------------------------ paleta
SKIN = {"base": "#c48868", "shade": "#9a6450", "deep": "#6e4236", "hi": "#dba383"}
MOM_SKIN = {"base": "#c98f6c", "shade": "#a16b53", "deep": "#734638", "hi": "#e0a985"}
# Jarde: pele mais clara, tom mediterrâneo
JARDE_SKIN = {"base": "#e9c3a3", "shade": "#c99c7e", "deep": "#9c6e58", "hi": "#f7dcc4"}
# José: recém-nascido, branquinho
JOSE_SKIN = {"base": "#f7dccb", "shade": "#e6bea8", "deep": "#c99883", "hi": "#fff1e8"}
HAIR = "#1b1411"
HAIR_HI = "#3a2b23"
BEARD = "#241915"
NAVY = "#1c2547"
NAVY_HI = "#2c3a6c"
NAVY_DK = "#121831"
BLK = "#17171b"
BLK_HI = "#2e2e36"

random.seed(7)

_rect = ImageDraw.ImageDraw.rectangle


def _safe_rect(self, xy, *a, **k):
    (x0, y0), (x1, y1) = (xy[0], xy[1]) if len(xy) == 2 else ((xy[0], xy[1]), (xy[2], xy[3]))
    return _rect(self, [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], *a, **k)


ImageDraw.ImageDraw.rectangle = _safe_rect

# -------------------------------------------------------------- personagens


def lit(c, k, tint="#5fd0ff"):
    """Aplica luz de monitor (azulada) numa cor."""
    return mix(c, mix(c, tint, 0.55), k)


def draw_head(img, cx, cy, s, *, skin=SKIN, smile=0.0, blink=0.0, brow=0.0,
              look=(0, 0), glisten=0.0, tear=None, glasses="slim", shirt=NAVY,
              shirt_hi=NAVY_HI, collar=True, light=0.0, phone_hands=False,
              laugh=0.0, body=True, tee=False, emblem=False, top="shirt", who="pablo"):
    """Pablo, ou o Jarde com who='jarde' (pele clara, sem barba, bigode sutil).

    Coordenadas locais: cabeça ~94 de largura com s=1, centro no olho.
    """
    jarde = who == "jarde"
    if jarde and skin is SKIN:
        skin = JARDE_SKIN
    pen = Pen(img, cx, cy, s)
    L = lambda c: lit(c, light)  # noqa: E731
    sk = {k: L(v) for k, v in skin.items()}

    if top == "polo":
        shirt, shirt_hi, collar = BLK, BLK_HI, False
    if tee:
        top = "tee"
    if body and top == "tank":
        # regata preta: ombros e braços à mostra
        pen.poly([(-150, 320), (-128, 150), (-78, 120), (-26, 108), (26, 108), (78, 120), (128, 150), (150, 320)], sk["base"])
        pen.poly([(-128, 150), (-78, 120), (-66, 124), (-112, 168), (-124, 320), (-150, 320)], sk["shade"])
        pen.poly([(92, 128), (128, 150), (150, 320), (124, 320)], sk["shade"])
        tank = [(-106, 320), (-98, 196), (-84, 152), (-66, 116), (-40, 112), (-34, 134), (-18, 146), (18, 146),
                (34, 134), (40, 112), (66, 116), (84, 152), (98, 196), (106, 320)]
        pen.poly(tank, L(BLK))
        pen.line([(-66, 116), (-84, 152), (-98, 196), (-106, 320)], L(BLK_HI), 2)
        pen.line([(66, 116), (84, 152), (98, 196), (106, 320)], L(BLK_HI), 2)
        pen.line([(-40, 112), (-34, 134), (-18, 146), (18, 146), (34, 134), (40, 112)], L(BLK_HI), 2)
        pen.rect(-23, 55, 23, 114, sk["shade"])
        pen.poly([(-23, 80), (23, 80), (23, 95), (0, 104), (-23, 95)], sk["deep"])
        pen.poly([(-36, 113), (36, 113), (18, 144), (-18, 144)], sk["shade"])
    elif body and top == "tee":
        # camiseta gola careca: manga curta, braços à mostra
        pen.poly([(-150, 320), (-142, 230), (-104, 240), (-106, 320)], sk["base"])
        pen.poly([(150, 320), (142, 230), (104, 240), (106, 320)], sk["shade"])
        pen.poly([(-150, 320), (-144, 250), (-132, 252), (-136, 320)], sk["shade"])
        sh = L(shade(shirt, 0.16))
        pen.poly([(-106, 320), (-103, 244), (-144, 234), (-128, 150), (-78, 120), (-26, 108), (26, 108), (78, 120),
                  (128, 150), (144, 234), (103, 244), (106, 320)], L(shirt))
        # dobras e sombra das mangas
        pen.poly([(-128, 150), (-144, 234), (-130, 238), (-116, 176)], sh)
        pen.poly([(128, 150), (144, 234), (103, 244), (98, 200), (112, 168)], sh)
        pen.line([(-144, 234), (-103, 244)], L(shade(shirt, 0.28)), 2)
        pen.line([(144, 234), (103, 244)], L(shade(shirt, 0.32)), 2)
        pen.line([(-103, 246), (-106, 320)], L(shade(shirt, 0.22)), 2)
        pen.line([(103, 246), (106, 320)], L(shade(shirt, 0.3)), 2)
        pen.rect(-23, 55, 23, 118, sk["shade"])
        pen.poly([(-23, 80), (23, 80), (23, 95), (0, 104), (-23, 95)], sk["deep"])
    elif body:
        # camisa / ombros
        pen.poly([(-150, 320), (-128, 150), (-78, 120), (-26, 108), (26, 108), (78, 120), (128, 150), (150, 320)], L(shirt))
        pen.poly([(-128, 150), (-78, 120), (-60, 125), (-108, 165), (-120, 320), (-150, 320)], L(shade(shirt, 0.3)))
        pen.poly([(90, 128), (128, 150), (150, 320), (122, 320)], L(shade(shirt, 0.25)))
        # pescoço
        pen.rect(-23, 55, 23, 118, sk["shade"])
        pen.poly([(-23, 80), (23, 80), (23, 95), (0, 104), (-23, 95)], sk["deep"])
    if body and top == "tee":
        # gola careca canelada
        pen.ell(-32, 98, 32, 132, L(shade(shirt, 0.2)))
        pen.ell(-29, 100, 29, 128, L(shade(shirt, 0.08)))
        pen.ell(-25, 102, 25, 122, sk["shade"])
        pen.rect(-23, 55, 23, 110, sk["shade"])
        pen.poly([(-23, 80), (23, 80), (23, 95), (0, 104), (-23, 95)], sk["deep"])
    if body and top != "tank":
        if emblem:
            # símbolo do Luffy (caveira com chapéu de palha) no lado esquerdo do peito
            rows = ["...YYY...", "..YRRRY..", ".YYYYYYY.", "..KKKKK..", ".KWKKKWK.", ".KKKWKKK.", "..KWKWK..", "K..KKK..K", ".K.....K.", "K.......K"]
            cmap = {"Y": "#f2c230", "R": "#c8102e", "K": "#1a1a1e", "W": "#f4f4f2"}
            for ry, row in enumerate(rows):
                for rx, ch in enumerate(row):
                    if ch in cmap:
                        pen.rect(52 + rx * 3.4, 150 + ry * 3.4, 52 + rx * 3.4 + 3.0, 150 + ry * 3.4 + 3.0, cmap[ch])
        if top == "polo":
            pen.poly([(-12, 108), (0, 132), (12, 108)], sk["shade"])
            pen.poly([(-32, 102), (-6, 130), (-36, 124)], L(BLK_HI))
            pen.poly([(32, 102), (6, 130), (36, 124)], L(BLK_HI))
            pen.line([(0, 132), (0, 192)], L("#0c0c0f"), 2)
            for by in (150, 172):
                pen.rect(-2, by, 2, by + 3, L("#3a3a44"))
        if collar:
            pen.poly([(-15, 108), (0, 140), (15, 108)], sk["shade"])
            pen.poly([(-30, 104), (-4, 142), (-38, 130), (-30, 104)], L(shirt_hi))
            pen.poly([(30, 104), (4, 142), (38, 130), (30, 104)], L(shirt_hi))
            pen.line([(0, 150), (0, 320)], L(shade(shirt, 0.35)), 2)
            for by in (175, 225, 275):
                pen.rect(-2, by, 2, by + 3, L(shade(shirt, 0.5)))

    # orelhas (o rosto do Jarde é mais fino, então ficam mais para dentro)
    eo = 3 if jarde else 0
    pen.ell(-56 + eo, -8, -40 + eo, 28, sk["shade"])
    pen.ell(40 - eo, -8, 56 - eo, 28, sk["shade"])
    pen.ell(-53 + eo, -2, -45 + eo, 20, sk["deep"])
    pen.ell(45 - eo, -2, 53 - eo, 20, sk["deep"])
    if jarde:
        # rosto mais fino e alongado, queixo marcado, sem barba
        pen.ell(-44, -78, 44, 58, sk["shade"])
        pen.poly([(-42, 10), (-36, 50), (-22, 72), (-8, 82), (8, 82), (22, 72), (36, 50), (42, 10)], sk["shade"])
        pen.ell(-41, -76, 38, 55, sk["base"])
        pen.poly([(-39, 10), (-33, 48), (-20, 69), (-7, 79), (7, 79), (19, 69), (31, 48), (36, 10)], sk["base"])
        pen.ell(-24, -52, 4, -36, mix(sk["base"], sk["hi"], 0.6))
        # maçãs do rosto e covinha do queixo
        pen.ell(-34, 10, -22, 20, mix(sk["base"], "#e9908a", 0.22))
        pen.ell(16, 10, 28, 20, mix(sk["base"], "#e9908a", 0.22))
        pen.rect(-1, 75, 1, 77, mix(sk["base"], sk["shade"], 0.6))
    else:
        # cabeça: formato da primeira versão (sombra + base + luz)
        pen.ell(-47, -76, 47, 62, sk["shade"])
        pen.poly([(-44, 12), (-36, 56), (-17, 78), (0, 82), (17, 78), (36, 56), (44, 12)], sk["shade"])
        pen.ell(-44, -74, 40, 58, sk["base"])
        pen.poly([(-41, 12), (-33, 54), (-16, 75), (0, 79), (14, 75), (31, 54), (38, 12)], sk["base"])
        pen.ell(-30, -62, 12, -30, sk["hi"])
        pen.ell(-36, 10, -24, 20, mix(sk["base"], sk["hi"], 0.45))
        pen.ell(16, 10, 26, 19, mix(sk["base"], sk["hi"], 0.45))

        # barba da primeira versão, recortada pelo contorno do rosto (não passa do maxilar)
        # barba do maxilar um pouco mais clara que o bigode
        jaw_beard = mix(BEARD, sk["shade"], 0.25)
        face = Image.new("L", img.size, 0)
        fp = Pen(face, cx, cy, s)
        fp.ell(-47, -76, 47, 62, 255)
        fp.poly([(-44, 12), (-36, 56), (-17, 78), (0, 82), (17, 78), (36, 56), (44, 12)], 255)
        bl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        bp = Pen(bl, cx, cy, s)
        # barba de 3 mm: sombra rente, a pele aparece por baixo (pontilhado tipo pixel art)
        stub = mix(sk["shade"], BEARD, 0.52)
        stub_dk = mix(sk["shade"], BEARD, 0.72)
        stub_lt = mix(sk["shade"], BEARD, 0.32)
        bp.poly([(-48, 4), (-44, 40), (-30, 68), (-14, 80), (0, 86), (14, 80), (30, 68), (44, 40), (48, 4),
                 (38, 18), (33, 36), (24, 48), (14, 47), (-14, 47), (-24, 48), (-33, 36), (-38, 18)], stub)
        # costeletas curtas, no mesmo tom
        bp.poly([(-48, -20), (-43, -20), (-40, 10), (-46, 10)], stub)
        bp.poly([(48, -20), (43, -20), (40, 10), (46, 10)], stub)
        # topo da barba nas bochechas mais claro (transição suave para a pele)
        for sx in (-1, 1):
            bp.poly([(sx * 48, 4), (sx * 38, 18), (sx * 42, 22), (sx * 47, 12)], stub_lt)
        # volume: o queixo e a linha do maxilar ficam um tom mais escuros (sombra natural)
        bp.poly([(-40, 46), (-28, 66), (-13, 77), (0, 82), (13, 77), (28, 66), (40, 46), (44, 40), (30, 68),
                 (14, 80), (0, 86), (-14, 80), (-30, 68), (-44, 40)], stub_dk)
        bp.poly([(-12, 60), (12, 60), (8, 70), (-8, 70)], mix(stub, stub_dk, 0.5))
        # o pontilhado só vale dentro da área da barba
        area = Image.new("L", img.size, 0)
        ap = Pen(area, cx, cy, s)
        ap.poly([(-48, 4), (-44, 40), (-30, 68), (-14, 80), (0, 86), (14, 80), (30, 68), (44, 40), (48, 4),
                 (38, 18), (33, 36), (24, 48), (14, 47), (-14, 47), (-24, 48), (-33, 36), (-38, 18)], 255)
        ap.poly([(-48, -20), (-43, -20), (-40, 10), (-46, 10)], 255)
        ap.poly([(48, -20), (43, -20), (40, 10), (46, 10)], 255)
        face = ImageChops.multiply(face, area)
        img.paste(bl, (0, 0), ImageChops.multiply(bl.split()[3], face))
        pen = Pen(img, cx, cy, s)

    # boca
    mouth_y = 45
    if laugh > 0.05:
        open_h = 6 + 6 * laugh
        pen.ell(-12, mouth_y - 3, 12, mouth_y + open_h, "#3a1416")
        pen.rect(-9, mouth_y - 2, 9, mouth_y, "#f2ece6")
    else:
        cy_ = mouth_y + 1
        lift = 1.5 + 4 * smile
        if smile > 0.45:
            pen.poly([(-12, cy_ - lift), (12, cy_ - lift), (7, cy_ + 3), (0, cy_ + 4), (-7, cy_ + 3)], "#4a1e1c")
            pen.rect(-9, cy_ - lift, 9, cy_ - lift + 1.6, "#f2ece6")
        else:
            pen.line([(-12, cy_ - lift), (-6, cy_ + 1 - lift * 0.4), (0, cy_ + 1.5), (6, cy_ + 1 - lift * 0.4), (12, cy_ - lift)], "#6a2e2a", 2)
        pen.rect(-5, cy_ + 3.5, 5, cy_ + 5, mix(sk["base"], "#b0605a", 0.5))
    if jarde:
        # bigode bem sutil, fino e claro
        pen.poly([(-15, 37.5), (-8, 34.5), (0, 35.5), (8, 34.5), (15, 37.5), (8, 37.5), (0, 37), (-8, 37.5)],
                 mix(HAIR, sk["shade"], 0.38))
    else:
        # bigode de 6 mm: mais cheio e escuro que a barba, mas ainda curto
        mus = mix(BEARD, sk["shade"], 0.18)
        pen.poly([(-18, 37.5), (-10, 33.5), (0, 34.5), (10, 33.5), (18, 37.5), (12, 39), (0, 37.5), (-12, 39)], mus)
        pen.line([(-16, 36), (-9, 34), (-2, 35)], mix(mus, sk["shade"], 0.35), 1)
        pen.line([(2, 35), (9, 34), (16, 36)], mix(mus, sk["shade"], 0.35), 1)
        # sinal sutil na bochecha esquerda dele
        pen.rect(27, 19, 29.2, 21.2, mix(sk["shade"], "#3a2219", 0.55))
    # nariz
    pen.line([(-2, -2), (-4, 22)], sk["shade"], 2)
    pen.poly([(-10, 24), (-4, 20), (4, 20), (10, 24), (8, 29), (-8, 29)], sk["shade"])
    pen.rect(-7, 27, -4, 29, sk["deep"])
    pen.rect(4, 27, 7, 29, sk["deep"])
    pen.rect(-3, 16, 1, 20, sk["hi"])

    # olhos
    by = -11 - 3 * brow
    for sx in (-1, 1):
        ex = 18 * sx
        open_ = (1 - blink) * (1 - 0.45 * smile) * (1 + 0.35 * brow)
        hh = max(0.0, 3.6 * open_)
        if hh > 0.8:
            pen.rect(ex - 8, 1 - hh, ex + 8, 1 + hh, "#ece2da")
            ix, iy = ex + look[0], 1 + look[1]
            pen.rect(ix - 3, max(1 - hh, iy - 3), ix + 3, min(1 + hh, iy + 3), "#2b1a12")
            pen.dot(ix - 2, iy - 2, "#ffffff")
            if glisten > 0:
                # olhos marejados: lágrima acumulada na pálpebra de baixo, sem escorrer
                pen.rect(ex - 7, 1 + hh - 0.6, ex + 7, 1 + hh + 1.2, mix(sk["base"], "#bfefff", 0.85 * glisten))
                pen.dot(ix + 1.5, iy + 1, mix("#2b1a12", "#ffffff", glisten))
                pen.dot(ex - 5, 1 + hh - 0.6, mix(sk["base"], "#ffffff", glisten))
        # pálpebra superior
        pen.line([(ex - 9, 1 - hh - 1), (ex + 9, 1 - hh - 1)], "#3a221b", 2)
        if smile > 0.3:
            pen.line([(ex - 7, 6 + 2 * (1 - smile)), (ex + 7, 6 + 2 * (1 - smile))], sk["shade"], 1)
        # sobrancelha (grossa)
        pen.poly([(ex - 11 * sx, by + 1), (ex - 1 * sx, by - 2), (ex + 11 * sx, by + 1), (ex + 11 * sx, by + 3),
                  (ex - 1 * sx, by + 1), (ex - 11 * sx, by + 4)], HAIR)

    # óculos do Pablo: pretos, finos, retangulares
    if glasses == "slim":
        fc = "#121216"
        for x0, x1 in ((-32, -5), (5, 32)):
            pen.line([(x0, -9), (x1, -9), (x1, 9), (x0, 9), (x0, -9)], fc, 1.6)
            pen.line([(x0 + 3, -6), (x0 + 8, -6)], "#e6eef8", 1)
        pen.line([(-5, -5), (5, -5)], fc, 2)
        pen.line([(-32, -7), (-47, -5)], fc, 2)
        pen.line([(32, -7), (47, -5)], fc, 2)
    # óculos grandes (Jarde)
    if glasses == "big":
        fc = "#6f6a5e"
        for x0, x1 in ((-40, -4), (4, 40)):
            lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            Pen(lay, cx, cy, s).poly([(x0, -15), (x1, -15), (x1, 12), (x1 - 4, 21), (x0 + 4, 21), (x0, 12)], (150, 170, 190, 70))
            if img.mode == "RGBA":
                img.alpha_composite(lay)
            else:
                img.paste(Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB"))
        pen = Pen(img, cx, cy, s)
        for x0, x1 in ((-40, -4), (4, 40)):
            pen.line([(x0, -15), (x1, -15), (x1, 12), (x1 - 4, 21), (x0 + 4, 21), (x0, 12), (x0, -15)], fc, 3)
        pen.line([(-4, -8), (4, -8)], fc, 3)
        pen.line([(-40, -13), (-50, -9)], fc, 3)
        pen.line([(40, -13), (50, -9)], fc, 3)
        pen.rect(-34, -11, -27, -9, "#e6eef8")
        pen.rect(10, -11, 17, -9, "#e6eef8")

    # cabelo
    if jarde:
        # escuro, volumoso e ondulado, penteado para trás com risca do lado
        jh, jhi = "#120d0b", "#3b2a22"
        pen.poly([(-45, -16), (-49, -46), (-46, -70), (-36, -88), (-18, -100), (4, -104), (24, -99), (40, -86),
                  (48, -64), (48, -40), (44, -16), (40, -34), (35, -48), (22, -54), (8, -56), (-6, -54),
                  (-20, -50), (-32, -44), (-40, -30)], jh)
        # mecha ondulada caindo sobre a testa
        pen.poly([(-38, -40), (-32, -56), (-14, -66), (8, -66), (26, -58), (36, -46), (22, -52), (4, -56),
                  (-12, -52), (-26, -44)], jh)
        # ondas (brilho)
        for a, b in [(-34, -78), (-16, -90), (4, -94), (22, -86)]:
            pen.line([(a, b + 7), (a + 9, b), (a + 19, b + 4)], jhi, 2)
        pen.line([(-30, -52), (-14, -61), (6, -61), (24, -54)], jhi, 2)
        # risca do lado
        pen.line([(-22, -60), (-28, -92)], mix(jh, sk["shade"], 0.3), 1)
        # sobrancelhas grossas acima da armação
        for sx in (-1, 1):
            ex = 20 * sx
            pen.poly([(ex - 13 * sx, -18), (ex - 2 * sx, -24), (ex + 12 * sx, -21), (ex + 12 * sx, -17),
                      (ex - 2 * sx, -19.5), (ex - 13 * sx, -15)], jh)
    else:
        pen.poly([(-50, -14), (-52, -46), (-44, -74), (-26, -88), (0, -93), (26, -89), (44, -76), (52, -46), (50, -14),
                  (44, -26), (40, -46), (26, -55), (14, -57), (0, -55), (-14, -57), (-28, -54), (-40, -44), (-44, -22)], HAIR)
        for i, (a, b) in enumerate([(-34, -80), (-14, -88), (8, -88), (28, -80)]):
            pen.line([(a, b + 6), (a + 8, b), (a + 18, b + 2)], HAIR_HI, 2)
        pen.line([(-40, -60), (-30, -68), (-18, -70)], HAIR_HI, 2)
        pen.line([(20, -70), (32, -66), (40, -58)], HAIR_HI, 2)

    # lágrima
    if tear is not None:
        k, alpha = tear
        if alpha > 0:
            x0, y0 = -24, 6
            x1, y1 = -30, 40
            tx = x0 + (x1 - x0) * k
            ty = y0 + (y1 - y0) * k
            wet = mix(sk["base"], "#9fdcf5", 0.7 * alpha)
            pen.line([(x0, y0), (x0 + (tx - x0), ty)], wet, 2)
            pen.ell(tx - 2.5, ty - 2, tx + 2.5, ty + 4.5, mix(sk["base"], "#bfefff", alpha))
            pen.dot(tx - 1, ty - 1, mix(sk["base"], "#ffffff", alpha))

    if phone_hands:
        draw_phone_hands(img, cx, cy, s, sk, shirt, bare=(top == "polo"))


def draw_phone_hands(img, cx, cy, s, sk, shirt, glow="#8fd8ff", bare=False):
    pen = Pen(img, cx, cy, s)
    # antebraços
    pen.poly([(-150, 320), (-128, 260), (-50, 205), (-30, 225), (-100, 320)], sk["base"] if bare else shade(shirt, 0.15))
    pen.poly([(150, 320), (128, 260), (50, 205), (30, 225), (100, 320)], sk["shade"] if bare else shade(shirt, 0.2))
    if bare:
        pen.poly([(-150, 320), (-138, 280), (-112, 300), (-118, 320)], BLK)
        pen.poly([(150, 320), (138, 280), (112, 300), (118, 320)], BLK)
    # celular
    pen.poly([(-26, 150), (26, 150), (30, 238), (-30, 238)], "#101117")
    pen.poly([(-22, 155), (22, 155), (25, 232), (-25, 232)], glow)
    pen.rect(-16, 165, 16, 172, "#ffffff")
    pen.rect(-16, 180, 8, 186, "#e3f6ff")
    # mãos
    pen.ell(-46, 195, -14, 235, sk["base"])
    pen.ell(14, 195, 46, 235, sk["shade"])
    pen.rect(-28, 188, -20, 205, sk["base"])
    pen.rect(20, 188, 28, 205, sk["shade"])


def draw_mom(img, cx, cy, s, *, smile=0.6, blink=0.0, look=(0, 0), phone_up=1.0, light=0.0):
    pen = Pen(img, cx, cy, s)
    L = lambda c: lit(c, light, "#ffd9a0")  # noqa: E731
    sk = {k: L(v) for k, v in MOM_SKIN.items()}
    hair, hair_hi = "#16100e", "#33241e"
    # cabelo de trás (longo)
    pen.poly([(-60, -70), (-40, -94), (0, -100), (40, -94), (60, -70), (66, 40), (78, 190), (40, 200), (-40, 200), (-78, 190), (-66, 40)], hair)
    # ombros e braços (pele), por baixo da blusa
    pen.poly([(-134, 320), (-128, 200), (-118, 164), (-96, 140), (-60, 124), (60, 124), (96, 140), (118, 164),
              (128, 200), (134, 320)], sk["base"])
    pen.poly([(-134, 320), (-128, 200), (-118, 164), (-110, 160), (-118, 208), (-122, 320)], sk["shade"])
    pen.poly([(134, 320), (128, 200), (118, 164), (110, 160), (118, 208), (122, 320)], sk["shade"])
    # blusa preta sem manga, com cava: os ombros ficam por fora, sem vazar
    blk, blk_hi = "#17171c", "#2b2b34"
    pen.poly([(-108, 320), (-104, 232), (-96, 186), (-82, 152), (-60, 128), (-25, 116), (25, 116), (60, 128),
              (82, 152), (96, 186), (104, 232), (108, 320)], blk)
    pen.line([(-60, 128), (-82, 152), (-96, 186), (-104, 232), (-108, 320)], blk_hi, 2)
    pen.line([(60, 128), (82, 152), (96, 186), (104, 232), (108, 320)], blk_hi, 2)
    # vão entre o braço e o corpo
    pen.line([(-106, 236), (-110, 320)], sk["deep"], 2)
    pen.line([(106, 236), (110, 320)], sk["deep"], 2)
    # pescoço e decote em trama
    pen.rect(-20, 52, 20, 120, sk["shade"])
    pen.poly([(-38, 118), (38, 118), (0, 190)], sk["base"])
    for k in range(4):
        y = 128 + k * 16
        pen.line([(-34 + k * 8, y - 8), (30 - k * 8, y + 10)], "#17171c", 4)
        pen.line([(34 - k * 8, y - 8), (-30 + k * 8, y + 10)], "#17171c", 4)
    pen.line([(-22, 112), (0, 132), (22, 112)], "#e0c36a", 1)
    # rosto
    pen.ell(-44, -70, 44, 64, sk["shade"])
    pen.ell(-42, -68, 40, 62, sk["base"])
    pen.ell(-34, 10, -14, 30, mix(sk["base"], "#e9908a", 0.35))
    pen.ell(14, 10, 34, 30, mix(sk["base"], "#e9908a", 0.35))
    pen.ell(-28, -56, 8, -30, sk["hi"])
    # nariz
    pen.line([(-1, -2), (-3, 20)], sk["shade"], 2)
    pen.poly([(-8, 22), (8, 22), (6, 27), (-6, 27)], sk["shade"])
    # boca (batom)
    lift = 6 * smile
    pen.poly([(-15, 40 - lift), (0, 42), (15, 40 - lift), (8, 48), (0, 49), (-8, 48)], "#a92c3b")
    if smile > 0.5:
        pen.poly([(-11, 41 - lift * 0.7), (11, 41 - lift * 0.7), (6, 45), (-6, 45)], "#f1e9e4")
    # olhos
    for sx in (-1, 1):
        ex = 17 * sx
        hh = 3.4 * (1 - blink) * (1 - 0.35 * smile)
        if hh > 0.8:
            pen.rect(ex - 7, 1 - hh, ex + 7, 1 + hh, "#efe5de")
            pen.rect(ex + look[0] - 3, 1 - hh, ex + look[0] + 3, 1 + hh, "#2b1a12")
            pen.dot(ex + look[0] - 2, -1, "#ffffff")
        pen.line([(ex - 8, 1 - hh - 1), (ex + 8, 1 - hh - 1)], "#2a1712", 2)
        pen.line([(ex - 9 * sx * -1, -12), (ex, -15), (ex + 9 * sx, -12)], "#2a1712", 2)
        # óculos sem aro
        pen.line([(ex - 13, -8), (ex + 13, -8), (ex + 13, 9), (ex - 13, 9), (ex - 13, -8)], "#d9dde6", 1)
    pen.line([(-4, -4), (4, -4)], "#d9dde6", 1)
    # mechas da frente (repartido de lado)
    pen.poly([(-10, -100), (-50, -86), (-62, -40), (-60, 40), (-48, 90), (-44, 40), (-44, -30), (-30, -60), (6, -74), (30, -72), (46, -50), (46, 20), (54, 100), (62, 60), (62, -50), (44, -90)], hair)
    pen.line([(-40, -80), (-54, -40), (-54, 20)], hair_hi, 2)
    pen.line([(30, -84), (52, -50), (54, 30)], hair_hi, 2)
    # celular na mão
    if phone_up > 0:
        oy = (1 - ease(phone_up)) * 160
        pen.poly([(58, 150 + oy), (100, 150 + oy), (102, 228 + oy), (60, 228 + oy)], "#101117")
        pen.poly([(62, 155 + oy), (96, 155 + oy), (98, 222 + oy), (64, 222 + oy)], "#9fe0ff")
        pen.ell(50, 200 + oy, 82, 245 + oy, sk["base"])


# --------------------------------------------------------------- cenários


def crow(img, x, y, scale, alpha=1.0):
    """Símbolo CrowStack (polígonos oficiais da marca) em tamanho pequeno."""
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    pen = Pen(lay, x - 24 * scale, y - 26 * scale, scale)
    a = int(255 * alpha)
    pen.poly([(30, 78), (44, 64), (52, 50), (66, 34), (76, 26), (86, 28), (104, 38), (88, 42), (84, 52), (78, 66), (66, 72), (56, 72), (44, 76)], (242, 243, 245, a))
    pen.poly([(52, 50), (74, 48), (78, 66), (66, 72), (56, 72)], (184, 188, 196, a))
    pen.rect(61, 72, 62, 84, (242, 243, 245, a))
    pen.rect(69, 70, 70, 84, (242, 243, 245, a))
    pen.rect(81, 32, 83, 34, (127, 255, 158, a))
    pen.rect(40, 84, 96, 89, (127, 255, 158, a))
    pen.rect(32, 94, 104, 99, (138, 143, 153, a))
    pen.rect(24, 104, 112, 109, (90, 94, 102, a))
    img.paste(Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB"))


CODE_COLORS = ["#c792ea", "#82aaff", "#c3e88d", "#f78c6c", "#89ddff", "#ffcb6b", "#a6accd"]


def code_lines(n=400, seed=11):
    r = random.Random(seed)
    lines, indent = [], 0
    for i in range(n):
        if r.random() < 0.12:
            lines.append([])
            continue
        if r.random() < 0.2 and indent < 4:
            indent += 1
        elif r.random() < 0.25 and indent > 0:
            indent -= 1
        toks, x = [], indent * 3
        for _ in range(r.randint(1, 5)):
            ln = r.randint(2, 9)
            toks.append((x, ln, r.choice(CODE_COLORS)))
            x += ln + 2
        lines.append(toks)
    return lines


CODE = code_lines()


def draw_code(img, x0, y0, w, h, scroll, unit=1, line_h=5, dim=1.0, start=0):
    d = ImageDraw.Draw(img)
    first = int(scroll // line_h)
    off = scroll % line_h
    for i in range(int(h / line_h) + 2):
        idx = (start + first + i) % len(CODE)
        y = y0 + i * line_h - off
        if y < y0 or y + 2 * unit > y0 + h:
            continue
        num_c = mix("#0a0f1e", "#3b4466", dim)
        d.rectangle([x0, y, x0 + 3 * unit - 1, y + 2 * unit - 1], fill=num_c)
        for tx, ln, c in CODE[idx]:
            xa = x0 + (5 + tx) * unit
            xb = min(x0 + w - 1, xa + ln * unit - 1)
            if xa < x0 + w:
                d.rectangle([xa, y, xb, y + 2 * unit - 1], fill=mix("#0a0f1e", c, dim))


STARS = [(random.randint(0, LW - 1), random.randint(0, 420), random.random() * 6.28, random.choice([1, 1, 1, 2])) for _ in range(140)]


def night_sky(img, t, h, cam=0, sky=("#060820", "#1d1c4b"), star_a=1.0):
    grad(img, 0, img.height - 1, sky[0], sky[1])
    d = ImageDraw.Draw(img)
    for x, y, ph, sz in STARS:
        yy = y - cam
        if 0 <= yy < h:
            k = (0.55 + 0.45 * math.sin(t * 2.2 + ph)) * star_a
            if k > 0.05:
                c = mix(sky[0], "#ffffff", k)
                d.rectangle([x, yy, x + sz - 1, yy + sz - 1], fill=c)


def city(img, base_y, t, palette=("#0b0d22", "#121433"), lights=1.0, seed=5):
    d = ImageDraw.Draw(img)
    r = random.Random(seed)
    x = -5
    while x < LW:
        w = r.randint(18, 40)
        h = r.randint(40, 120)
        col = palette[r.randint(0, 1)]
        d.rectangle([x, base_y - h, x + w, img.height], fill=col)
        for wy in range(base_y - h + 6, base_y, 8):
            for wx in range(x + 4, x + w - 3, 6):
                if r.random() < 0.28 * lights:
                    on = (0.6 + 0.4 * math.sin(t * 0.7 + wx * 0.3 + wy)) > 0.25
                    if on:
                        d.rectangle([wx, wy, wx + 1, wy + 2], fill=r.choice(["#ffd27a", "#ffe9a8", "#8fd8ff"]))
        x += w + r.randint(0, 3)


# ----------------------------------------------------------------- cenas
# Cada cena devolve (imagem baixa 270x480, lista de textos em resolução final)


def scene_exterior(t, u):
    world_h = 760
    cam = int(ease_io(P(u, 0.5, 6.5)) * (world_h - LH))
    img = Image.new("RGB", (LW, LH))
    sky = Image.new("RGB", (LW, LH))
    grad(sky, 0, LH - 1, mix("#04061a", "#060820", cam / 280), mix("#1d1c4b", "#2a2357", cam / 280))
    img.paste(sky)
    d = ImageDraw.Draw(img)
    for x, y, ph, sz in STARS:
        yy = y - cam
        if 0 <= yy < LH:
            k = 0.55 + 0.45 * math.sin(t * 2.2 + ph)
            d.rectangle([x, yy, x + sz - 1, yy + sz - 1], fill=mix("#0b0d2a", "#ffffff", k))
    # lua
    my = 80 - cam
    d.ellipse([186, my - 20, 226, my + 20], fill="#f4ecd2")
    d.ellipse([194, my - 22, 236, my + 16], fill=mix("#04061a", "#1d1c4b", 0.15))
    for i in range(3):
        d.ellipse([170 - i * 8, my - 36 - i * 8, 242 + i * 8, my + 36 + i * 8], outline=mix("#0b0d2a", "#f4ecd2", 0.08 - i * 0.02))
    # estrela cadente
    k = P(u, 1.4, 2.2)
    if 0 < k < 1:
        sx, sy = 40 + 120 * k, 40 + 50 * k - cam
        for j in range(14):
            d.point((sx - j * 2.4, sy - j), fill=mix("#1d1c4b", "#ffffff", 1 - j / 14))
    # cidade ao fundo
    layer = Image.new("RGB", (LW, world_h), "#000000")
    city_img = Image.new("RGB", (LW, world_h - 470))
    city_img.paste((0, 0, 0), [0, 0, LW, world_h - 470])
    # prédio principal (o meu)
    base = 590 - cam
    city_far = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    cd = ImageDraw.Draw(city_far)
    r = random.Random(4)
    x = -6
    while x < LW:
        w, h = r.randint(20, 42), r.randint(80, 200)
        cd.rectangle([x, base - h, x + w, LH], fill="#0f1130")
        for wy in range(base - h + 6, LH, 9):
            for wx in range(x + 4, x + w - 3, 6):
                if r.random() < 0.18:
                    cd.rectangle([wx, wy, wx + 1, wy + 2], fill=r.choice(["#5a4a3a", "#ffd27a", "#3a4a6a"]))
        x += w + 2
    img.paste(Image.alpha_composite(img.convert("RGBA"), city_far).convert("RGB"))
    d = ImageDraw.Draw(img)
    bx0, bx1, btop = 70, 200, 470 - cam
    d.rectangle([bx0, btop, bx1, LH], fill="#16183d")
    d.rectangle([bx0, btop, bx0 + 4, LH], fill="#1f2250")
    d.rectangle([bx0 - 4, btop - 4, bx1 + 4, btop], fill="#1f2250")
    for row in range(8):
        for col in range(5):
            wx, wy = bx0 + 12 + col * 24, btop + 14 + row * 34
            if wy > LH:
                continue
            mine = (row == 2 and col == 2)
            if mine:
                flick = 0.85 + 0.15 * math.sin(t * 9)
                d.rectangle([wx - 1, wy - 1, wx + 15, wy + 19], fill=mix("#16183d", "#5fd0ff", 0.35 * flick))
                d.rectangle([wx, wy, wx + 14, wy + 18], fill=mix("#2a6f9a", "#8fe3ff", flick))
                d.rectangle([wx + 4, wy + 8, wx + 10, wy + 18], fill="#0c1430")  # silhueta
                d.ellipse([wx + 5, wy + 4, wx + 9, wy + 9], fill="#0c1430")
            else:
                on = random.Random(row * 9 + col).random() < 0.12
                d.rectangle([wx, wy, wx + 14, wy + 18], fill="#4a3a28" if on else "#0d0f28")
    # vinheta de rua
    d.rectangle([0, 740 - cam, LW, LH], fill="#0a0b1e")
    # entra na minha janela (como na versão 3D)
    z = ease_io(P(u, 4.4, 6.6))
    if z > 0:
        wx, wy = bx0 + 12 + 2 * 24, btop + 14 + 2 * 34
        sx0, sy0, sx1, sy1 = wx - 5, wy - 5, wx + 20, wy + 24
        rx0 = int(sx0 + (0 - sx0) * z)
        ry0 = int(sy0 + (0 - sy0) * z)
        rx1 = int(sx1 + (LW - sx1) * z)
        ry1 = int(sy1 + (LH - sy1) * z)
        # o zoom é composto em resolução cheia (render_scene), para os pixels não "pularem"
        fx0 = sx0 + (0 - sx0) * z
        fy0 = sy0 + (0 - sy0) * z
        fx1 = sx1 + (LW - sx1) * z
        fy1 = sy1 + (LH - sy1) * z
        return img, [("cap_small", "22 de dezembro", 0.6, 4.6),
                     ("overlay", window_closeup(t), (fx0, fy0, fx1, fy1), min(1, 0.35 + z * 1.6))]
    return img, [("cap_small", "22 de dezembro", 0.6, 4.6)]


def window_closeup(t):
    """Minha janela vista de fora: silhueta de costas, de óculos, na frente do monitor."""
    img = Image.new("RGB", (LW, LH), "#262b60")
    d = ImageDraw.Draw(img)
    for y in range(0, LH, 12):
        d.line([(0, y), (LW, y)], fill="#2a3068")
    x0, y0, x1, y1 = 28, 96, 242, 372
    d.rectangle([x0 - 8, y0 - 8, x1 + 8, y1 + 14], fill="#3a4180")
    d.rectangle([x0 - 12, y1 + 8, x1 + 12, y1 + 18], fill="#4a5296")
    d.rectangle([x0, y0, x1, y1], fill="#0d1130")
    # brilho do monitor no quarto
    glow = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(12, 0, -1):
        gd.rectangle([70 - i * 6, 150 - i * 5, 200 + i * 6, 262 + i * 5], fill=(70, 170, 255, 6))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"))
    d = ImageDraw.Draw(img)
    # monitor com código subindo e o corvo no canto
    mx0, my0, mx1, my1 = 66, 146, 204, 252
    d.rectangle([mx0 - 4, my0 - 4, mx1 + 4, my1 + 4], fill="#06070d")
    d.rectangle([mx0, my0, mx1, my1], fill="#0a0f1e")
    d.rectangle([mx0, my0, mx0 + 20, my1], fill="#0d1326")
    crow(img, mx0 + 10, my0 + 13, 0.13, alpha=0.75)
    draw_code(img, mx0 + 24, my0 + 6, mx1 - mx0 - 28, my1 - my0 - 10, t * 9, unit=1, line_h=5)
    d = ImageDraw.Draw(img)
    d.rectangle([128, my1 + 4, 142, my1 + 18], fill="#06070d")
    d.rectangle([40, 300, 230, 310], fill="#2a1d18")
    # livros ao lado da tela e luvas de boxe na parede do escritório
    book_stack(d, 34, 300, 24)
    boxing_gloves(d, 220, 104, 1.1)
    # silhueta de costas (cabelo, orelhas, hastes dos óculos, ombros)
    bob = int(round(math.sin(t * 1.3) * 0.8))
    cx, cy = 135, 300 + bob
    sil, rim = "#0a0d22", "#3f8fd0"
    d.polygon([(40, y1), (60, cy + 40), (100, cy + 26), (170, cy + 26), (210, cy + 40), (230, y1)], fill=sil)
    d.line([(60, cy + 40), (100, cy + 26), (170, cy + 26), (210, cy + 40)], fill=rim, width=1)
    d.rectangle([122, cy + 14, 148, cy + 30], fill=sil)
    d.ellipse([cx - 32, cy - 34, cx - 22, cy - 12], fill=sil)
    d.ellipse([cx + 22, cy - 34, cx + 32, cy - 12], fill=sil)
    d.rounded_rectangle([cx - 28, cy - 58, cx + 28, cy + 18], radius=11, fill=rim)
    d.rounded_rectangle([cx - 27, cy - 57, cx + 27, cy + 18], radius=10, fill=sil)
    d.rectangle([cx - 28, cy - 30, cx + 28, cy + 18], fill=sil)
    d.line([(cx - 30, cy - 30), (cx - 26, cy - 22)], fill="#000000", width=2)
    d.line([(cx + 30, cy - 30), (cx + 26, cy - 22)], fill="#000000", width=2)
    # moldura da janela por cima
    d.rectangle([x0 - 8, y0 - 8, x1 + 8, y0], fill="#3a4180")
    d.rectangle([133, y0, 137, y1], fill="#3a4180")
    return img


def boxing_gloves(d, x, y, u=1.0):
    """Par de luvas de boxe pretas, penduradas pelo cadarço num prego, com símbolo vermelho e cinza.

    (x, y) é o prego; u é a escala em pixels da tela baixa.
    """
    blk, blk_hi, blk_dk = "#15151a", "#3a3c48", "#0a0a0d"
    red, grey = "#cf2430", "#a3a9b3"
    P = lambda px, py: (x + px * u, y + py * u)  # noqa: E731
    d.rectangle([*P(-1, -1), *P(1, 1)], fill="#9aa0aa")
    for side in (-1, 1):
        gx = -12 if side < 0 else 2  # canto esquerdo de cada luva
        gy = 8 if side < 0 else 11
        # cadarço até o prego
        d.line([P(0, 0), P(gx + 5, gy + 22)], fill="#d6d6de", width=max(1, int(u)))
        # punho (cuff) com faixa cinza
        d.rounded_rectangle([*P(gx + 1, gy + 18), *P(gx + 11, gy + 27)], radius=int(2 * u), fill=blk)
        d.rectangle([*P(gx + 1, gy + 20), *P(gx + 11, gy + 21)], fill=grey)
        # mão (parte acolchoada) e polegar
        d.rounded_rectangle([*P(gx, gy), *P(gx + 12, gy + 19)], radius=int(5 * u), fill=blk)
        tx = gx + 10 if side < 0 else gx - 3
        d.ellipse([*P(tx, gy + 7), *P(tx + 5, gy + 15)], fill=blk)
        # brilho da tela na borda de cima e sombra embaixo
        d.arc([*P(gx + 1, gy + 1), *P(gx + 11, gy + 10)], 190, 320, fill=blk_hi, width=max(1, int(u)))
        d.line([P(gx + 2, gy + 17), P(gx + 10, gy + 17)], fill=blk_dk)
        # símbolo vermelho e cinza no dorso
        d.rectangle([*P(gx + 3, gy + 6), *P(gx + 9, gy + 11)], fill=red)
        d.rectangle([*P(gx + 5, gy + 7), *P(gx + 7, gy + 10)], fill=grey)
        d.rectangle([*P(gx + 3, gy + 12), *P(gx + 9, gy + 12)], fill=grey)


def book_stack(d, x, bottom, w=26, books=None):
    """Pilha de livros deitados ao lado da tela."""
    books = books or [("#7a3b2e", 6), ("#2f4a6e", 5), ("#c9a24a", 4), ("#3e6b48", 6), ("#5a2f52", 5)]
    y = bottom
    for i, (c, h) in enumerate(books):
        off = (-2, 1, -1, 2, 0)[i % 5]
        x0, x1 = x + off, x + w + off - (i % 2) * 2
        d.rectangle([x0, y - h, x1, y - 1], fill=c)
        d.rectangle([x0, y - h, x1, y - h], fill=mix(c, "#ffffff", 0.25))
        d.rectangle([x1 - 3, y - h + 1, x1 - 1, y - 2], fill="#ece6d6")
        d.line([(x0 + 3, y - h // 2 - 1), (x0 + 9, y - h // 2 - 1)], fill=mix(c, "#ffffff", 0.45))
        y -= h


def room_back(t, typing=True):
    img = Image.new("RGB", (LW, LH))
    grad(img, 0, LH - 1, "#121433", "#0b0c22")
    d = ImageDraw.Draw(img)
    # janela
    d.rectangle([12, 34, 100, 150], fill="#2a2d55")
    win = Image.new("RGB", (80, 108))
    grad(win, 0, 107, "#05071c", "#1c1b48")
    wd = ImageDraw.Draw(win)
    for x, y, ph, sz in STARS[:30]:
        if y < 70:
            wd.point((x % 80, y % 70), fill=mix("#05071c", "#ffffff", 0.5 + 0.5 * math.sin(t * 2 + ph)))
    wd.ellipse([52, 12, 68, 28], fill="#f4ecd2")
    wd.ellipse([56, 10, 72, 26], fill="#0a0c26")
    r = random.Random(2)
    x = 0
    while x < 80:
        w, h = r.randint(8, 16), r.randint(20, 50)
        wd.rectangle([x, 108 - h, x + w, 108], fill="#0e1030")
        for wy in range(108 - h + 4, 106, 6):
            if r.random() < 0.4:
                wd.point((x + 3, wy), fill="#ffd27a")
        x += w + 1
    img.paste(win, (16, 38))
    d.rectangle([55, 38, 57, 146], fill="#2a2d55")
    d.rectangle([16, 90, 96, 92], fill="#2a2d55")
    d.rectangle([8, 150, 104, 156], fill="#33366a")
    # prateleira com led quente, planta e globo
    d.rectangle([176, 102, 262, 106], fill="#4a3424")
    for i in range(8):
        d.line([(176, 107 + i), (262, 107 + i)], fill=mix("#121433", "#ffb35c", 0.45 * (1 - i / 8)))
    d.rectangle([190, 86, 204, 101], fill="#22232b")
    for k in range(14):
        lx = 196 + int(10 * math.sin(k * 1.3))
        ly = 80 + k * 4
        d.ellipse([lx - 3, ly - 2, lx + 3, ly + 2], fill=["#2f6b3a", "#3f8a48", "#255a31"][k % 3])
    d.ellipse([226, 82, 246, 101], fill="#1c2030")
    d.arc([226, 82, 246, 101], 200, 340, fill="#c9a24a")
    d.rectangle([234, 100, 238, 102], fill="#c9a24a")
    # monitor
    mx0, my0, mx1, my1 = 42, 168, 228, 290
    glow = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(10, 0, -1):
        gd.rectangle([mx0 - i * 5, my0 - i * 4, mx1 + i * 5, my1 + i * 4], fill=(70, 170, 255, 5))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"))
    d = ImageDraw.Draw(img)
    d.rectangle([mx0 - 4, my0 - 4, mx1 + 4, my1 + 4], fill="#06070d")
    d.rectangle([mx0, my0, mx1, my1], fill="#0a0f1e")
    # IDE: barra lateral, título, código
    d.rectangle([mx0, my0, mx0 + 26, my1], fill="#0d1326")
    d.rectangle([mx0, my0, mx1, my0 + 6], fill="#111833")
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        d.rectangle([mx0 + 30 + i * 4, my0 + 2, mx0 + 31 + i * 4, my0 + 3], fill=c)
    crow(img, mx0 + 13, my0 + 18, 0.17, alpha=0.75)
    d = ImageDraw.Draw(img)
    for i in range(7):
        d.rectangle([mx0 + 4, my0 + 34 + i * 7, mx0 + 6 + (i * 5) % 14, my0 + 35 + i * 7], fill="#2d3658")
    draw_code(img, mx0 + 30, my0 + 10, mx1 - mx0 - 34, my1 - my0 - 18, t * 9, unit=1, line_h=5)
    d.rectangle([mx0, my1 - 6, mx1, my1], fill="#111833")
    d.rectangle([mx1 - 22, my1 - 4, mx1 - 4, my1 - 3], fill="#8a93b8")
    d.rectangle([128, my1 + 4, 142, my1 + 20], fill="#0b0c14")
    d.rectangle([110, my1 + 18, 160, my1 + 22], fill="#0b0c14")
    # luvas de boxe penduradas na parede e livros empilhados ao lado da tela
    boxing_gloves(d, 247, 116, 1.0)
    book_stack(d, 8, 312, 28)
    # mesa de madeira
    d.rectangle([0, 312, LW, 336], fill="#4a2f20")
    d.rectangle([0, 312, LW, 315], fill="#6a4630")
    d.rectangle([0, 336, LW, LH], fill="#0b0c1c")
    # caneca com vapor
    d.rectangle([222, 292, 236, 312], fill="#e9e6df")
    d.rectangle([236, 297, 240, 306], fill="#e9e6df")
    for j in range(6):
        yy = 288 - j * 4 - (t * 8) % 4
        xx = 229 + int(2 * math.sin(t * 2 + j))
        d.point((xx, yy), fill=mix("#121433", "#9aa0c0", 0.6 - j * 0.09))
    # Pablo de costas
    bob = int(round(math.sin(t * 1.3) * 0.8))
    tp = (math.sin(t * 17) > 0.3) if typing else False
    ox = 135
    oy = 352 + bob
    d.polygon([(20, LH), (40, 420), (84, 398), (118, 390), (152, 390), (186, 398), (230, 420), (250, LH)], fill=SKIN["shade"])
    d.polygon([(40, 420), (84, 398), (92, 402), (56, 432), (46, LH), (20, LH)], fill=SKIN["deep"])
    d.polygon([(230, 420), (186, 398), (178, 402), (214, 432), (224, LH), (250, LH)], fill=SKIN["deep"])
    # regata preta (costas e alças)
    d.polygon([(66, LH), (72, 430), (96, 398), (110, 396), (120, 408), (150, 408), (160, 396), (174, 398), (198, 430), (204, LH)], fill=BLK)
    d.line([(96, 398), (72, 430), (66, LH)], fill=BLK_HI)
    d.line([(174, 398), (198, 430), (204, LH)], fill=BLK_HI)
    # braços para o teclado
    d.polygon([(46, 432 + (1 if tp else 0)), (76, 400), (92, 392), (88, 412), (60, 448)], fill=SKIN["shade"])
    d.polygon([(224, 432 + (0 if tp else 1)), (194, 400), (178, 392), (182, 412), (210, 448)], fill=SKIN["shade"])
    d.rectangle([118, oy + 18, 152, oy + 42], fill=SKIN["shade"])
    d.ellipse([ox - 36, oy - 46, ox - 26, oy - 22], fill=SKIN["shade"])
    d.ellipse([ox + 26, oy - 46, ox + 36, oy - 22], fill=SKIN["shade"])
    # luz de monitor na borda do cabelo (cabeça mais quadrada)
    # nuca (pele) por baixo do cabelo
    d.polygon([(ox - 26, oy - 2), (ox + 26, oy - 2), (ox + 19, oy + 24), (ox - 19, oy + 24)], fill=SKIN["shade"])
    d.rounded_rectangle([ox - 32, oy - 70, ox + 32, oy + 6], radius=14, fill="#3a6a9a")
    d.rounded_rectangle([ox - 31, oy - 69, ox + 31, oy + 6], radius=13, fill=HAIR)
    d.rectangle([ox - 32, oy - 40, ox + 32, oy - 4], fill=HAIR)
    # corte degradê na nuca: termina reto, um pouco mais estreito
    d.polygon([(ox - 32, oy - 4), (ox + 32, oy - 4), (ox + 26, oy + 8), (ox - 26, oy + 8)], fill=HAIR)
    d.line([(ox - 25, oy + 9), (ox + 25, oy + 9)], fill=mix(HAIR, SKIN["shade"], 0.5))
    for a in range(5):
        y = oy - 62 + a * 6
        d.line([(ox - 22 + a * 2, y), (ox + 22 - a * 2, y)], fill=HAIR_HI)
    d.line([(ox - 33, oy - 40), (ox - 30, oy - 30)], fill="#121216", width=2)
    d.line([(ox + 33, oy - 40), (ox + 30, oy - 30)], fill="#121216", width=2)
    return img


def scene_room(t, u):
    img = room_back(t)
    return img, []


DIG = {
    "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"], "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"], "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "111"],
    ":": ["0", "1", "0", "1", "0"],
}


def big_time(img, text, cx, y, px, color):
    d = ImageDraw.Draw(img)
    widths = [len(DIG[ch][0]) * px + px for ch in text]
    x = cx - sum(widths) // 2
    for ch, w in zip(text, widths):
        for ry, row in enumerate(DIG[ch]):
            for rx, v in enumerate(row):
                if v == "1":
                    d.rectangle([x + rx * px, y + ry * px, x + rx * px + px - 1, y + ry * px + px - 1], fill=color)
        x += w


def scene_clock(t, u):
    img = Image.new("RGB", (LW, LH), "#0a0f1e")
    draw_code(img, 6, 20, LW - 12, 300, t * 14, unit=3, line_h=14, dim=0.35)
    d = ImageDraw.Draw(img)
    # barra de tarefas ampliada
    d.rectangle([0, 300, LW, LH], fill="#0d1428")
    d.rectangle([0, 300, LW, 303], fill="#1c2750")
    flip = 1.6
    txt = "02:59" if u < flip else "03:00"
    flash = 1 - P(u, flip, flip + 0.6)
    col = mix("#e8ecff", "#ffffff", 0)
    if u >= flip:
        col = mix("#7fdcff", "#ffffff", flash)
        for i in range(6, 0, -1):
            d.rectangle([60 - i * 3, 340 - i * 3, 210 + i * 3, 400 + i * 3], fill=mix("#0d1428", "#3aa8ff", 0.06 * flash * (7 - i)))
    big_time(img, txt, LW // 2, 345, 8, col)
    texts = [("text", "terça-feira, 22/12/2026", W // 2, 1690, 48, "#a8b2d8" if u < flip else mix("#a8b2d8", "#ffffff", 0.6))]
    return img, texts


def scene_face(t, u):
    img = Image.new("RGB", (LW, LH))
    grad(img, 0, LH - 1, "#0d0f26", "#090a1a")
    d = ImageDraw.Draw(img)
    # bokeh de fundo (led da prateleira e cidade)
    for i, (bx, by, c) in enumerate([(30, 60, "#ffb35c"), (60, 40, "#ffb35c"), (230, 90, "#5fd0ff"), (250, 150, "#ffd27a"), (20, 200, "#5fd0ff")]):
        r = 9 + (i % 3) * 3
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=mix("#0d0f26", c, 0.16))
    push = int(ease_io(P(u, 0, 10)) * 6)
    light = 0.17 + 0.04 * math.sin(t * 7) + 0.02 * math.sin(t * 13)
    brow = ease(P(u, 0.7, 1.1)) * (1 - P(u, 2.2, 3.0) * 0.6)
    smile = ease_io(P(u, 1.9, 3.3))
    blink = 1.0 if (1.75 < u < 1.88) or (7.6 < u < 7.72) else 0.0
    look = (2, 2) if u < 0.7 else (0, 0)
    outlined(img, draw_head, 135, 200 - push, 1.18 + push * 0.004, smile=smile, blink=blink, brow=brow, look=look, light=light, top="tank",
              glisten=ease(P(u, 2.6, 3.6)))
    # reflexo de código no rosto
    lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rectangle([0, 0, 1, 1], fill=(0, 0, 0, 0))
    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    return img, []


SKY_KEYS = [(0.0, ("#060820", "#1d1c4b")), (0.35, ("#1f1a4a", "#6a3f78")), (0.6, ("#e06a5a", "#ffc27a")), (1.0, ("#69b7ea", "#d9f0ff"))]


def sky_at(k):
    for i in range(len(SKY_KEYS) - 1):
        a, ca = SKY_KEYS[i]
        b, cb = SKY_KEYS[i + 1]
        if k <= b:
            q = (k - a) / (b - a)
            return mix(ca[0], cb[0], q), mix(ca[1], cb[1], q)
    return hexc(SKY_KEYS[-1][1][0]), hexc(SKY_KEYS[-1][1][1])


def scene_timelapse(t, u, end="07:41"):
    k = ease_io(P(u, 0.2, 4.6))
    top, bot = sky_at(k)
    img = Image.new("RGB", (LW, LH))
    grad(img, 0, 340, top, bot)
    d = ImageDraw.Draw(img)
    for x, y, ph, sz in STARS:
        if y < 300:
            a = (1 - P(k, 0.1, 0.45)) * (0.5 + 0.5 * math.sin(t * 2 + ph))
            if a > 0.05:
                d.point((x, y), fill=mix(top, "#ffffff", a))
    # sol
    sy = int(330 - 210 * P(k, 0.4, 1.0))
    if k > 0.38:
        for i in range(5, 0, -1):
            d.ellipse([200 - 16 - i * 6, sy - 16 - i * 6, 200 + 16 + i * 6, sy + 16 + i * 6], fill=mix(bot, "#ffe6a0", 0.12 * (6 - i) / 5))
        d.ellipse([184, sy - 16, 216, sy + 16], fill="#fff1c2")
    # nuvens que passam rápido
    for i in range(4 if k > 0.42 else 0):
        cx = (i * 90 + u * 70) % (LW + 80) - 40
        cy = 80 + i * 45
        cc = mix(mix("#1a1a40", "#ffd9b0", P(k, 0.4, 0.7)), "#ffffff", P(k, 0.7, 1.0))
        d.ellipse([cx, cy, cx + 50, cy + 12], fill=cc)
        d.ellipse([cx + 14, cy - 6, cx + 38, cy + 8], fill=cc)
    city(img, 340, t, palette=(mix("#0b0d22", "#5a6a8a", k), mix("#121433", "#6a7a9a", k)), lights=1 - k)
    # moldura da janela e parede
    wall = mix("#0d0f26", "#e8d2b4", k)
    d.rectangle([0, 0, LW, 40], fill=wall)
    d.rectangle([0, 0, 16, LH], fill=wall)
    d.rectangle([LW - 16, 0, LW, LH], fill=wall)
    d.rectangle([0, 340, LW, LH], fill=wall)
    frame = mix("#2a2d55", "#ffffff", k)
    d.rectangle([12, 36, LW - 12, 44], fill=frame)
    d.rectangle([12, 36, 20, 344], fill=frame)
    d.rectangle([LW - 20, 36, LW - 12, 344], fill=frame)
    d.rectangle([132, 36, 138, 344], fill=frame)
    d.rectangle([8, 338, LW - 8, 350], fill=frame)
    # luz entrando no chão/parede
    if k > 0.5:
        lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        ld.polygon([(20, 350), (250, 350), (300, LH), (-40, LH)], fill=(255, 220, 160, int(60 * P(k, 0.5, 1))))
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    eh, em = map(int, end.split(":"))
    mins = int(3 * 60 + (eh * 60 + em - 3 * 60) * k)
    hhmm = f"{mins // 60:02d}:{mins % 60:02d}"
    big_time(img, hhmm, LW // 2, 400, 5, mix("#e8ecff", "#2a2d55", k))
    return img, []


def morning_wall(img, warm=0.0):
    grad(img, 0, LH - 1, mix("#f2dcc0", "#ffe7c4", warm), "#d9b996")
    d = ImageDraw.Draw(img)
    lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for i in range(3):
        x = 20 + i * 50
        ld.polygon([(x, 0), (x + 30, 0), (x + 150, LH), (x + 100, LH)], fill=(255, 245, 210, 38))
    return Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")


def phone_frame(img, x0, y0, x1, y1, screen_top, screen_bot):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x1, y1], radius=14, fill="#101117")
    d.rounded_rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], radius=13, outline="#2a2c36")
    grad(img, y0 + 7, y1 - 7, screen_top, screen_bot, x0 + 6, x1 - 6)
    d.rounded_rectangle([(x0 + x1) // 2 - 14, y0 + 9, (x0 + x1) // 2 + 14, y0 + 14], radius=3, fill="#101117")


def baby_icon(img, x, y, s=1):
    d = ImageDraw.Draw(img)
    d.ellipse([x, y, x + 12 * s, y + 12 * s], fill="#ffd9c0")
    d.rectangle([x + 3 * s, y + 5 * s, x + 4 * s, y + 6 * s], fill="#3a2a22")
    d.rectangle([x + 8 * s, y + 5 * s, x + 9 * s, y + 6 * s], fill="#3a2a22")
    d.rectangle([x + 5 * s, y + 9 * s, x + 7 * s, y + 9 * s], fill="#d8826a")
    d.pieslice([x - 1, y - 2, x + 13 * s, y + 8 * s], 180, 360, fill="#7fb4ff")


def heart(img, x, y, s, c="#ff5a7a"):
    d = ImageDraw.Draw(img)
    for ry, row in enumerate(["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]):
        for rx, v in enumerate(row):
            if v == "1":
                d.rectangle([x + rx * s, y + ry * s, x + rx * s + s - 1, y + ry * s + s - 1], fill=c)


def scene_phone(t, u, clock="07:41", note="Ele nasceu!"):
    img = Image.new("RGB", (LW, LH))
    img = morning_wall(img)
    d = ImageDraw.Draw(img)
    # mesa e planta de manhã
    d.rectangle([0, 400, LW, LH], fill="#8a5a3c")
    d.rectangle([0, 400, LW, 404], fill="#a87050")
    shake = int(round(math.sin(u * 60) * 1.2)) if 1.0 < u < 1.6 else 0
    rise = int((1 - ease(P(u, 0, 0.8))) * 120)
    x0, y0, x1, y1 = 62 + shake, 120 + rise, 208 + shake, 440 + rise
    phone_frame(img, x0, y0, x1, y1, "#3b4c8a", "#c9799a")
    d = ImageDraw.Draw(img)
    # mão segurando
    d.ellipse([40 + shake, 330 + rise, 90 + shake, 470 + rise], fill=SKIN["base"])
    d.ellipse([186 + shake, 300 + rise, 214 + shake, 350 + rise], fill=SKIN["shade"])
    d.ellipse([190 + shake, 340 + rise, 218 + shake, 390 + rise], fill=SKIN["shade"])
    d.polygon([(30, LH), (60, 420 + rise), (110, 470 + rise), (120, LH)], fill=SKIN["shade"])
    texts = []
    sy = (y0 + 50) * S
    texts.append(("text", clock, (x0 + x1) // 2 * S, sy, 112, "#ffffff"))
    texts.append(("text", "terça-feira, 22 de dezembro", (x0 + x1) // 2 * S, sy + 92, 30, "#f0e8ff"))
    # notificação
    k = ease(P(u, 1.0, 1.4))
    if k > 0:
        ny = int(y0 + 120 - (1 - k) * 30)
        lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        ImageDraw.Draw(lay).rounded_rectangle([x0 + 10, ny, x1 - 10, ny + 52], radius=8, fill=(245, 246, 250, int(235 * k)))
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
        if k > 0.6:
            dd = ImageDraw.Draw(img)
            dd.ellipse([x0 + 16, ny + 8, x0 + 34, ny + 26], fill="#2c3a6c")
            dd.ellipse([x0 + 21, ny + 11, x0 + 29, ny + 19], fill=JARDE_SKIN["base"])
            dd.rectangle([x0 + 21, ny + 11, x0 + 29, ny + 13], fill=HAIR)
            texts.append(("textl", "Jarde", (x0 + 40) * S, (ny + 6) * S, 34, "#16171a"))
            texts.append(("textr", "agora", (x1 - 16) * S, (ny + 8) * S, 24, "#7a7f8c"))
            texts.append(("textl", note, (x0 + 40) * S, (ny + 24) * S, 34, "#2a2c36"))
            baby_icon(img, x1 - 34, ny + 32, 1)
    return img, texts


def bubble(img, texts, x, y, w_full, lines, f_size, *, color="#f5f6fa", text_c="#16171a", tail="down", tail_x=None, alpha=1.0, border=None):
    """Balão pixel. x,y = canto superior esquerdo (baixa res)."""
    pad = 16
    lh = int(f_size * 1.25)
    bw = int(math.ceil((w_full + 2 * pad) / S))
    bh = int(math.ceil((len(lines) * lh + 2 * pad) / S))
    d = ImageDraw.Draw(img)
    if border:
        b = hexc(border)
        d.rectangle([x, y - 2, x + bw - 1, y + bh + 1], fill=b)
        d.rectangle([x - 2, y, x + bw + 1, y + bh - 1], fill=b)
        tx0 = tail_x if tail_x is not None else x + bw - 18
        for i in range(8):
            d.rectangle([tx0 - 1 + i, y + bh - 1 + i, tx0 + 7, y + bh + i], fill=b)
    c = hexc(color)
    d.rectangle([x + 2, y, x + bw - 3, y + bh - 1], fill=c)
    d.rectangle([x, y + 2, x + bw - 1, y + bh - 3], fill=c)
    d.rectangle([x + 1, y + 1, x + bw - 2, y + bh - 2], fill=c)
    # sombra pixel
    if not border:
        d.rectangle([x + 3, y + bh, x + bw - 1, y + bh + 1], fill=shade(c, 0.45))
    tx = tail_x if tail_x is not None else x + bw - 18
    if tail == "down":
        for i in range(6):
            d.rectangle([tx + i, y + bh - 1 + i, tx + 6, y + bh - 1 + i], fill=c)
    for i, ln in enumerate(lines):
        texts.append(("textl", ln, x * S + pad, y * S + pad + i * lh, f_size, text_c))
    return bw, bh


def type_text(full, k):
    n = int(len(full) * cl(k))
    return full[:n]


MSG_MAE = "Feliz aniversário, mãe! Tenho muito orgulho da senhora. Mais tarde estaremos juntos comemorando."
MSG_JARDE = ("Einar nasceu no meu aniversário de casamento, 22/07, e o José nasceu no meu aniversário "
             "de noivado com a Caroline, 22/12. Difícil esquecer o aniversário dos dois prodígios kkk")


def send_scene(t, u, msg, to, f_size, type_dur, hold=2.5, yellow=False):
    img = Image.new("RGB", (LW, LH))
    img = morning_wall(img, 0.3)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, LW, LH], outline=None)
    # janela de manhã atrás
    d.rectangle([150, 60, 262, 200], fill="#ffffff")
    grad(img, 64, 196, "#8cc9f0", "#e0f3ff", 154, 258)
    d = ImageDraw.Draw(img)
    d.rectangle([205, 60, 207, 200], fill="#ffffff")
    smile = 0.55 + 0.35 * ease(P(u, 0.6, 1.6))
    blink = 1.0 if 2.3 < u < 2.42 else 0.0
    outlined(img, draw_head, 135, 330, 0.62, smile=smile, blink=blink, look=(0, 3), light=0.0, phone_hands=True, top="polo")
    texts = []
    f = font(f_size, "Medium")
    maxw = 860
    lines_all = wrap(msg, f, maxw)
    w_full = max(f.getlength(ln) for ln in lines_all)
    k = P(u, 0.3, 0.3 + type_dur)
    shown = type_text(msg, k)
    # quebra do texto parcial seguindo as linhas finais
    lines, acc = [], 0
    for ln in lines_all:
        if acc >= len(shown):
            break
        lines.append(shown[acc:acc + len(ln)])
        acc += len(ln) + 1
    send = 0.3 + type_dur + hold
    fly = ease(P(u, send, send + 0.5))
    lh = int(f_size * 1.25)
    bh = int(math.ceil((len(lines_all) * lh + 32) / S))
    by = int(40 + (210 - bh) - fly * 260)
    bx = int((LW - math.ceil((w_full + 32) / S)) / 2)
    if lines and fly < 1:
        if yellow:
            bubble(img, texts, bx, by, w_full, lines or [""], f_size, color="#ffd84d", text_c="#2b2200", border="#ffffff", tail_x=128)
        else:
            bubble(img, texts, bx, by, w_full, lines or [""], f_size, color="#d9fdd3" if u >= send else "#f5f6fa", tail_x=128)
        # cursor
        if k < 1 and int(u * 4) % 2 == 0 and lines:
            last = lines[-1]
            cx = bx * S + 16 + f.getlength(last)
            cy = by * S + 16 + (len(lines) - 1) * lh
            texts.append(("rect", cx + 4, cy + 4, cx + 10, cy + f_size, "#16171a"))
    if u < send + 0.2:
        texts.append(("tag", f"para: {to}", W // 2, 1050, 40, "#3a3d44"))
    if u >= send and fly < 1:
        texts.append(("tag", "enviada ✓✓", W // 2, (by * S) - 56, 38, "#2b8a4a"))
    return img, texts


def recv_scene(t, u, who, msg, f_size):
    img = Image.new("RGB", (LW, LH))
    d = ImageDraw.Draw(img)
    if who == "mae":
        # casa da mãe: parede clara, azulejo, geladeira (como na foto)
        grad(img, 0, 330, "#f3efe8", "#e6dfd4")
        d.rectangle([0, 330, LW, LH], fill="#ece8e2")
        for y in range(340, LH, 22):
            d.line([(0, y), (LW, y)], fill="#d6d0c8")
        for x in range(0, LW, 34):
            d.line([(x, 330), (x - 20, LH)], fill="#d6d0c8")
        d.rectangle([200, 120, 262, 330], fill="#f8f8f6")
        d.rectangle([200, 120, 262, 122], fill="#dcdcd8")
        d.rectangle([204, 190, 206, 220], fill="#c8c8c4")
        d.rectangle([12, 150, 70, 250], fill="#c45a3a")
    else:
        # Jarde: quarto de maternidade, azul claro, balão azul
        grad(img, 0, LH - 1, "#dbe9f7", "#c4d8ee")
        d.rectangle([0, 360, LW, LH], fill="#b6cbe2")
        d.ellipse([200, 70, 240, 116], fill="#7fb4ff")
        d.ellipse([208, 78, 216, 88], fill="#b9d6ff")
        d.line([(220, 116), (214, 180)], fill="#7a8aa0")
        d.rectangle([14, 90, 74, 150], fill="#ffffff")
        d.rectangle([18, 94, 70, 146], fill="#a9cdee")
    pick = P(u, 0.3, 1.1)
    buzz = 0 < u < 0.35
    look_down = pick > 0.6
    laugh = 0.0
    if who == "mae":
        smile = 0.5 + 0.5 * ease(P(u, 1.6, 2.4))
        outlined(img, draw_mom, 128, 300, 0.62, smile=smile, blink=1.0 if 3.2 < u < 3.32 else 0.0,
                 look=(3, 0) if look_down else (0, 0), phone_up=pick)
    else:
        laugh = ease(P(u, 1.9, 2.3)) * (0.6 + 0.4 * math.sin(u * 18)) if u > 1.9 else 0.0
        shake = int(round(math.sin(u * 30) * 1.0)) if u > 2.0 else 0
        def jarde(lay):
            draw_head(lay, 135 + shake, 330, 0.62, smile=0.7, blink=1.0 if laugh > 0.3 else 0.0, look=(3, 3),
                      glasses="big", laugh=laugh, who="jarde", top="polo")
            pen = Pen(lay, 135, 330, 0.62)
            dy = (1 - ease(pick)) * 160
            pen.poly([(60, 150 + dy), (100, 150 + dy), (102, 228 + dy), (60, 228 + dy)], "#24262e")
            pen.poly([(64, 156 + dy), (96, 156 + dy), (98, 222 + dy), (64, 222 + dy)], "#101117")
            pen.ell(50, 200 + dy, 82, 245 + dy, JARDE_SKIN["base"])
        outlined(img, jarde)
    texts = []
    if buzz:
        for sx in (-1, 1):
            x = 135 + sx * 70
            ImageDraw.Draw(img).line([(x, 410), (x + sx * 6, 404)], fill="#4a4d55", width=2)
            ImageDraw.Draw(img).line([(x, 420), (x + sx * 8, 420)], fill="#4a4d55", width=2)
    f = font(f_size, "Medium")
    lines = wrap(msg, f, 860)
    w_full = max(f.getlength(ln) for ln in lines)
    k = ease(P(u, 0.9, 1.3))
    if k > 0:
        lh = int(f_size * 1.25)
        bh = int(math.ceil((len(lines) * lh + 32) / S))
        bx = int((LW - math.ceil((w_full + 32) / S)) / 2)
        by = int(40 + (210 - bh) + (1 - k) * 20)
        if who == "mae":
            bubble(img, texts, bx, by, w_full, lines, f_size, color="#ffd84d", text_c="#2b2200", border="#ffffff", tail_x=110)
        else:
            bubble(img, texts, bx, by, w_full, lines, f_size, color="#f5f6fa", tail_x=110)
        texts.append(("tag", "Pablo", bx * S + 70, by * S - 52, 38, "#3a3d44"))
    return img, texts


def scene_final(t, u):
    img = Image.new("RGB", (LW, LH))
    k = ease_io(P(u, 0, 2.5))
    grad(img, 0, LH - 1, mix("#2a2357", "#ffcf8a", 0.7 * k + 0.1), mix("#6a3f78", "#ffefd2", k))
    d = ImageDraw.Draw(img)
    # sol baixo e raios
    lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for i in range(7):
        ang = -1.2 + i * 0.4 + u * 0.03
        ld.polygon([(215, 95), (215 + 420 * math.cos(ang + 1.0 - 0.08), 95 + 420 * math.sin(ang + 1.0 - 0.08)),
                    (215 + 420 * math.cos(ang + 1.0 + 0.08), 95 + 420 * math.sin(ang + 1.0 + 0.08))], fill=(255, 250, 230, 26))
    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    d = ImageDraw.Draw(img)
    for i in range(6, 0, -1):
        d.ellipse([215 - 16 - i * 7, 95 - 16 - i * 7, 215 + 16 + i * 7, 95 + 16 + i * 7], fill=mix(img.getpixel((215, 20)), "#fff4d6", 0.1 * (7 - i)))
    d.ellipse([199, 79, 231, 111], fill="#fffaf0")
    # partículas: corações e estrelinhas subindo
    r = random.Random(9)
    for i in range(26):
        x = r.randint(0, LW)
        sp = r.uniform(8, 18)
        y = LH - ((u * sp + r.randint(0, LH)) % (LH + 20))
        if r.random() < 0.4:
            heart(img, x, int(y), 1, r.choice(["#ff7a95", "#ffffff"]))
        else:
            d.rectangle([x, int(y), x + 1, int(y) + 1], fill="#ffffff")
    blink = 1.0 if (2.9 < u < 3.02) or (6.0 < u < 6.12) or (12.4 < u < 12.52) else 0.0
    # final: só ela, segurando o bolo de girassol, com balões brancos e amarelos
    img = mom_birthday(img, u, blink)
    texts = []
    return img, texts




def balloon(img, x, y, c, hi, u, ph):
    d = ImageDraw.Draw(img)
    sway = math.sin(u * 1.3 + ph) * 3
    bx, by = x + sway, y + math.sin(u * 1.7 + ph) * 2
    d.line([(bx, by + 19), (bx - sway * 0.5, by + 40), (x - 2, by + 70), (x + 1, by + 110)], fill="#cfc7b4", width=1)
    d.ellipse([bx - 13, by - 17, bx + 13, by + 17], fill=shade(c, 0.12))
    d.ellipse([bx - 13, by - 17, bx + 11, by + 15], fill=c)
    d.ellipse([bx - 8, by - 12, bx - 3, by - 4], fill=hi)
    d.polygon([(bx - 3, by + 20), (bx + 3, by + 20), (bx, by + 16)], fill=shade(c, 0.2))


def sunflower(d, x, y, r):
    for i in range(12):
        a = i * math.pi / 6
        px, py = x + math.cos(a) * r * 1.15, y + math.sin(a) * r * 1.15
        d.ellipse([px - r * 0.55, py - r * 0.55, px + r * 0.55, py + r * 0.55], fill="#f7c11e" if i % 2 else "#ffd84d")
    d.ellipse([x - r * 0.75, y - r * 0.75, x + r * 0.75, y + r * 0.75], fill="#5a3416")
    d.ellipse([x - r * 0.45, y - r * 0.45, x + r * 0.2, y + r * 0.2], fill="#74461f")


def sunflower_cake(img, cx, top, u):
    d = ImageDraw.Draw(img)
    # prato
    d.ellipse([cx - 64, top + 74, cx + 64, top + 86], fill="#e9e4da")
    d.rectangle([cx - 60, top + 76, cx + 60, top + 80], fill="#f7f4ee")
    # andar de baixo: amarelo com faixa marrom e folhas
    d.rectangle([cx - 54, top + 38, cx + 54, top + 79], fill="#f6c431")
    d.rectangle([cx - 54, top + 38, cx - 46, top + 79], fill="#e0a81c")
    d.rectangle([cx - 54, top + 64, cx + 54, top + 70], fill="#6b3e1f")
    for i in range(-48, 50, 12):
        d.ellipse([cx + i - 3, top + 36, cx + i + 5, top + 45], fill="#ffe27a")
    for lx in (-30, 0, 30):
        d.polygon([(cx + lx - 8, top + 62), (cx + lx, top + 54), (cx + lx + 2, top + 62)], fill="#4f8a2e")
        d.polygon([(cx + lx + 8, top + 62), (cx + lx, top + 55), (cx + lx - 1, top + 62)], fill="#6aa83a")
    # andar de cima: marrom chocolate com borda amarela
    d.rectangle([cx - 34, top + 12, cx + 34, top + 39], fill="#7a4a24")
    d.rectangle([cx - 34, top + 12, cx - 28, top + 39], fill="#643a1a")
    for i in range(-30, 32, 10):
        d.ellipse([cx + i - 3, top + 10, cx + i + 4, top + 17], fill="#ffd84d")
    # girassol na frente do andar de cima e um pequeno no de baixo
    sunflower(d, cx, top + 26, 7)
    sunflower(d, cx - 36, top + 52, 4)
    sunflower(d, cx + 36, top + 52, 4)
    # velinhas
    for vx in (-16, 16):
        d.rectangle([cx + vx - 2, top - 4, cx + vx + 2, top + 12], fill="#fff6d8")
        d.rectangle([cx + vx - 2, top + 1, cx + vx + 2, top + 3], fill="#f7c11e")
        fl = math.sin(u * 14 + vx) * 0.8
        d.ellipse([cx + vx - 3 + fl, top - 13, cx + vx + 3 + fl, top - 4], fill="#ffb627")
        d.ellipse([cx + vx - 1.5 + fl, top - 10, cx + vx + 1.5 + fl, top - 5], fill="#fff4c2")


def mom_birthday(bg, u, blink):
    img = bg.copy()
    # balões brancos e amarelos dos dois lados
    for x, y, c, hi, ph in ((30, 120, "#fbf8ef", "#ffffff", 0.0), (62, 82, "#ffd84d", "#fff2b0", 1.2),
                            (44, 178, "#ffd84d", "#fff2b0", 2.1), (240, 120, "#ffd84d", "#fff2b0", 0.7),
                            (208, 82, "#fbf8ef", "#ffffff", 1.8), (226, 178, "#fbf8ef", "#ffffff", 2.6)):
        balloon(img, x, y, c, hi, u, ph)
    outlined(img, draw_mom, 135, 150, 0.62, smile=1.0, blink=blink, look=(0, 0), phone_up=0)
    yb = 150 + int(318 * 0.62)
    x0, x1 = 135 - int(140 * 0.62), 135 + int(140 * 0.62)
    row = img.crop((x0, yb - 1, x1, yb))
    for y in range(yb, LH):
        img.paste(row, (x0, y))
    sunflower_cake(img, 135, 236, u)
    # mãos dela segurando o prato, uma de cada lado
    d = ImageDraw.Draw(img)
    for hx in (135 - 66, 135 + 66):
        d.ellipse([hx - 8, 304, hx + 8, 320], fill=MOM_SKIN["base"])
        d.ellipse([hx - 8, 312, hx + 8, 322], fill=MOM_SKIN["shade"])
        d.rectangle([hx - 7, 300, hx + 7, 305] if hx < 135 else [hx - 7, 300, hx + 7, 305], fill=MOM_SKIN["base"])
    return img


FOR_BLUE, FOR_RED, FOR_WHITE = "#1c3f94", "#d3232b", "#f6f6f2"


def fortaleza_crest(pen, x, y):
    """Escudo do Fortaleza em pixel art (simplificado): estrela, tricolor e listras."""
    rows = ["...YY...",
            ".WWWWWW.",
            "WBBBBBBW",
            "WBWBWBBW",
            "WRRRRRRW",
            "WWWWWWWW",
            "WBBBBBBW",
            ".WRRRRW.",
            "..WRRW..",
            "...WW..."]
    cmap = {"Y": "#f2c230", "W": FOR_WHITE, "B": FOR_BLUE, "R": FOR_RED}
    u = 1.6
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch in cmap:
                pen.rect(x + rx * u, y + ry * u, x + rx * u + u - 0.2, y + ry * u + u - 0.2, cmap[ch])


def draw_jose(img, cx, cy, u, s=1.0):
    """José recém-nascido sentadinho na cadeirinha de bebê (bebê conforto), visto de frente.

    Branquinho, cabelinho de lado como o do pai, camisa do Fortaleza, short e sapatinho brancos.
    Coordenadas locais: origem no meio do peito.
    """
    pen = Pen(img, cx, cy, s)
    sk = JOSE_SKIN
    br = math.sin(u * 2.4) * 0.6
    kick = math.sin(u * 3.4)
    # cadeirinha: alça, base e concha acolchoada
    pen.arc(-74, -150, 74, 6, 198, 342, "#2a2c33", 6)
    pen.arc(-72, -148, 72, 4, 205, 335, "#4a4e5a", 2)
    pen.ell(-66, 52, 66, 96, "#2a2c33")
    pen.ell(-60, 56, 60, 88, "#3a3d47")
    pen.rrect(-56, -132, 56, 74, 26, "#3a3d47")
    pen.rrect(-48, -124, 48, 66, 22, "#646a7a")
    pen.rrect(-42, -118, 42, 60, 18, "#767d8f")
    pen.line([(-42, -40), (-42, 40)], "#5a6070", 2)
    pen.line([(42, -40), (42, 40)], "#5a6070", 2)
    # pernas dobradas para a frente e sapatinhos brancos
    for sx, k in ((-1, kick), (1, -kick)):
        lx = sx * 14
        pen.rrect(lx - 9, 36, lx + 9, 54 + k, 7, sk["base"] if sx < 0 else sk["shade"])
        pen.ell(lx - 12, 48 + k, lx + 12, 64 + k, "#dcdcd6")
        pen.ell(lx - 11, 47 + k, lx + 11, 61 + k, "#ffffff")
        pen.line([(lx - 6, 51 + k), (lx + 6, 51 + k)], "#d4d4ce", 1)
    # short branco
    pen.rrect(-30, 20 + br, 30, 44, 8, "#f4f4f0")
    pen.rect(-30, 20 + br, 30, 24 + br, "#e2e2dc")
    pen.line([(0, 32), (0, 44)], "#d8d8d2", 1)
    # bracinhos apoiados do lado
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 30, sx * 42))
        pen.rrect(x0, -24, x1, 14, 6, sk["base"] if sx < 0 else sk["shade"])
        pen.ell(sx * 36 - 7, 8, sx * 36 + 7, 21, sk["base"])
    # camisa do Fortaleza: listras horizontais tricolor
    top, bot = -40 + br * 0.5, 24 + br
    for i in range(12):
        y0 = top + i * 6
        if y0 > bot:
            break
        pen.rect(-32, y0, 32, min(bot, y0 + 5), (FOR_BLUE, FOR_RED, FOR_WHITE)[i % 3])
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 26, sx * 40))
        pen.rrect(x0, top + 1, x1, top + 18, 5, FOR_BLUE)
        pen.rect(x0, top + 14, x1, top + 17, FOR_RED)
    pen.ell(-13, top - 5, 13, top + 8, FOR_WHITE)
    pen.ell(-9, top - 5, 9, top + 4, sk["shade"])
    # escudo do Fortaleza no peito esquerdo dele
    fortaleza_crest(pen, 4, top + 10)
    # cinto da cadeirinha
    for sx in (-1, 1):
        pen.line([(sx * 28, top - 2), (sx * 8, 14)], "#2f323b", 4)
        pen.line([(sx * 28, top - 2), (sx * 8, 14)], "#4a4e5a", 1)
    pen.rrect(-8, 10, 8, 20, 2, "#2f323b")
    pen.rect(-4, 13, 4, 17, "#c8202a")
    # cabeça grande de recém-nascido, branquinho
    hy = -72
    pen.ell(-39, hy - 6, -29, hy + 12, sk["shade"])
    pen.ell(29, hy - 6, 39, hy + 12, sk["shade"])
    pen.ell(-34, hy - 35, 34, hy + 32, sk["shade"])
    pen.ell(-33, hy - 35, 31, hy + 30, sk["base"])
    pen.ell(-20, hy - 26, 2, hy - 10, sk["hi"])
    # cabelinho escuro penteado de lado, como o do pai
    hair, hair_hi = "#1e1511", "#3d2b22"
    pen.poly([(-31, hy - 18), (-26, hy - 30), (-12, hy - 37), (6, hy - 38), (22, hy - 33), (31, hy - 20),
              (24, hy - 25), (10, hy - 29), (-4, hy - 28), (-18, hy - 22), (-27, hy - 12)], hair)
    pen.poly([(-31, hy - 18), (-36, hy - 8), (-27, hy - 12)], hair)
    pen.line([(-20, hy - 26), (-6, hy - 32), (12, hy - 33)], hair_hi, 1)
    pen.line([(16, hy - 30), (14, hy - 37)], mix(hair, sk["base"], 0.45), 1)
    # olhinhos abertos e brilhantes, bochechas rosadas, sorrisinho
    blink = 1.0 if 1.9 < u < 2.02 else 0.0
    for sx in (-1, 1):
        ex = sx * 12
        if blink:
            pen.line([(ex - 4, hy + 1), (ex + 4, hy + 1)], "#3a2219", 1.5)
        else:
            pen.ell(ex - 3.5, hy - 3, ex + 3.5, hy + 4, "#2b1a12")
            pen.dot(ex - 1.5, hy - 1.5, "#ffffff")
        pen.ell(ex - 7 + sx * 3, hy + 7, ex + 4 + sx * 3, hy + 14, mix(sk["base"], "#ef8f8a", 0.4))
    pen.rect(-1.5, hy + 7, 1, hy + 9, sk["shade"])
    pen.arc(-5, hy + 10, 5, hy + 17, 20, 160, "#c06a66", 1.5)


def scene_jose(t, u):
    img = Image.new("RGB", (LW, LH))
    d = ImageDraw.Draw(img)
    # quarto de maternidade (o mesmo azul da cena do Jarde)
    grad(img, 0, LH - 1, "#dbe9f7", "#c4d8ee")
    d.rectangle([0, 380, LW, LH], fill="#b6cbe2")
    d.rectangle([0, 380, LW, 383], fill="#a7bed8")
    d.rectangle([14, 70, 74, 130], fill="#ffffff")
    d.rectangle([18, 74, 70, 126], fill="#a9cdee")
    d.ellipse([206, 120, 240, 160], fill="#7fb4ff")
    d.ellipse([212, 126, 219, 135], fill="#b9d6ff")
    d.line([(223, 160), (218, 230)], fill="#7a8aa0")
    for i in range(5):
        y = 400 - ((u * 16 + i * 80) % 330)
        heart(img, 30 + (i * 53) % 210, int(y), 1, ["#7fb4ff", "#ffffff", "#ff7a95"][i % 3])
    push = ease_io(P(u, 0, 3.5))
    outlined(img, draw_jose, 135, int(302 - push * 3), u, s=1.32 + push * 0.04)
    return img, []


EINAR_SKIN = {"base": "#f0c9a6", "shade": "#dcae8a", "deep": "#b98a6a", "hi": "#fbe2cb"}
DINO, DINO_DK, DINO_HI, DINO_BELLY = "#5cb85c", "#3f8f45", "#86d27a", "#dff0b0"
DINO_SPIKE = "#f29a3a"


def draw_einar(img, cx, cy, u, s=1.0):
    """Einar, o sobrinho, de pé com macacão de dinossauro (capuz com dentinhos, espinhos e rabo).

    Coordenadas locais: origem no meio da barriga.
    """
    pen = Pen(img, cx, cy, s)
    sk = EINAR_SKIN
    hop = -abs(math.sin(u * 3.2)) * 4
    wave = math.sin(u * 7.0) * 8
    # rabo, atrás do corpo, saindo para a direita com espinhos
    tail = [(18, 18), (44, 30), (66, 40), (78, 52), (60, 52), (38, 46), (16, 40)]
    pen.poly([(x, y + hop * 0.3) for x, y in tail], DINO_DK)
    pen.poly([(x, y + hop * 0.3 - 2) for x, y in tail[:4]] + [(40, 42 + hop * 0.3), (18, 34 + hop * 0.3)], DINO)
    for tx, ty in ((36, 27), (54, 35), (68, 43)):
        pen.poly([(tx - 5, ty + 2 + hop * 0.3), (tx + 1, ty - 8 + hop * 0.3), (tx + 5, ty + 3 + hop * 0.3)], DINO_SPIKE)
    # perninhas com pezinhos de dinossauro (garrinhas brancas)
    for sx in (-1, 1):
        lx = sx * 14
        pen.rrect(lx - 11, 30 + hop, lx + 11, 62, 8, DINO if sx < 0 else DINO_DK)
        pen.ell(lx - 15, 54, lx + 15, 70, DINO_DK)
        pen.ell(lx - 14, 53, lx + 14, 67, DINO)
        for k in (-8, 0, 8):
            pen.poly([(lx + k - 3, 64), (lx + k, 70), (lx + k + 3, 64)], "#ffffff")
    # corpo do macacão e barriguinha clara
    pen.rrect(-32, -36 + hop, 32, 42 + hop, 20, DINO_DK)
    pen.rrect(-30, -36 + hop, 28, 40 + hop, 18, DINO)
    pen.ell(-19, -24 + hop, 17, 36 + hop, DINO_BELLY)
    for i, by in enumerate((-12, 0, 12, 24)):
        pen.line([(-14 + abs(i - 1.5) * 2, by + hop), (12 - abs(i - 1.5) * 2, by + hop)], mix(DINO_BELLY, DINO, 0.35), 1)
    # bracinhos: o esquerdo dele dá tchau
    pen.rrect(-46, -28 + hop, -28, 6 + hop, 8, DINO)
    pen.ell(-47, 0 + hop, -31, 15 + hop, sk["base"])
    ax = 56 + wave * 0.35
    pen.poly([(24, -30 + hop), (32, -20 + hop), (ax + 4, -42 + hop), (ax - 6, -50 + hop)], DINO_DK)
    pen.ell(ax - 8, -62 + hop, ax + 8, -44 + hop, sk["base"])
    pen.line([(ax - 4, -60 + hop), (ax - 6, -66 + hop)], sk["shade"], 2)
    # capuz de dinossauro
    hy = -74 + hop
    for i, (sx_, sy_) in enumerate(((-22, -34), (-8, -42), (8, -42), (22, -34))):
        pen.poly([(sx_ - 7, hy + sy_ + 6), (sx_, hy + sy_ - 8), (sx_ + 7, hy + sy_ + 6)], DINO_SPIKE)
    pen.ell(-40, hy - 38, 40, hy + 36, DINO_DK)
    pen.ell(-38, hy - 38, 37, hy + 33, DINO)
    pen.ell(-30, hy - 34, -6, hy - 22, DINO_HI)
    # olhinhos do dinossauro no alto do capuz
    for sx in (-1, 1):
        pen.ell(sx * 17 - 6, hy - 36, sx * 17 + 6, hy - 25, "#ffffff")
        pen.ell(sx * 17 - 2, hy - 33, sx * 17 + 3, hy - 27, "#1d1a18")
    # rosto na abertura do capuz
    pen.ell(-28, hy - 20, 28, hy + 30, sk["shade"])
    pen.ell(-27, hy - 20, 26, hy + 28, sk["base"])
    pen.ell(-18, hy - 14, -2, hy - 4, sk["hi"])
    # dentinhos brancos na borda do capuz
    for k in range(-20, 21, 8):
        yb = hy - 19 + abs(k) * 0.12
        pen.poly([(k - 4, yb), (k, yb + 6), (k + 4, yb)], "#ffffff")
    # franjinha escura por baixo dos dentes
    pen.poly([(-14, hy - 17), (-6, hy - 12), (4, hy - 14), (-2, hy - 17)], "#5a3a26")
    pen.poly([(2, hy - 17), (10, hy - 13), (16, hy - 16), (12, hy - 18)], "#5a3a26")
    # olhos fechadinhos de alegria, bochechas e sorriso aberto
    for sx in (-1, 1):
        ex = sx * 10
        pen.arc(ex - 5, hy - 1, ex + 5, hy + 7, 200, 340, "#2b1a12", 1.6)
        pen.ell(ex - 6 + sx * 3, hy + 8, ex + 4 + sx * 3, hy + 14, mix(sk["base"], "#ef8f8a", 0.45))
    pen.rect(-1.5, hy + 6, 1, hy + 8, sk["shade"])
    pen.poly([(-7, hy + 13), (7, hy + 13), (4, hy + 19), (-4, hy + 19)], "#9b3b3a")
    pen.rect(-5, hy + 13, 5, hy + 14.5, "#ffffff")
    pen.ell(-3, hy + 16, 3, hy + 19, "#e6787a")


def scene_einar(t, u):
    img = Image.new("RGB", (LW, LH))
    d = ImageDraw.Draw(img)
    # sala clara e quente, tapete de brincar
    grad(img, 0, LH - 1, "#f6e6cf", "#ead3b4")
    d.rectangle([0, 372, LW, LH], fill="#d9bf9b")
    d.rectangle([0, 372, LW, 375], fill="#c9ad87")
    d.ellipse([40, 380, 230, 440], fill="#9fd3a0")
    d.ellipse([52, 386, 218, 432], fill="#b5e0ae")
    # bloquinhos de brinquedo
    for bx, col in ((18, "#7fb4ff"), (42, "#ff9a6a")):
        d.rectangle([bx, 352, bx + 22, 374], fill=col)
        d.rectangle([bx + 3, 355, bx + 19, 371], outline="#ffffff")
    d.rectangle([30, 330, 50, 351], fill="#f2c230")
    for i in range(5):
        y = 400 - ((u * 16 + i * 80) % 330)
        heart(img, 30 + (i * 53) % 210, int(y), 1, ["#5cb85c", "#ffffff", "#ff7a95"][i % 3])
    push = ease_io(P(u, 0, 3.0))
    outlined(img, draw_einar, 128, int(300 - push * 3), u, s=1.25 + push * 0.04)
    return img, []


# --------------------------------------------------------------- roteiro
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline  # noqa: E402

SCENES, CAPS = [], []


def scene_fn(key, p):
    if key == "ext":
        return scene_exterior
    if key == "room":
        return scene_room
    if key == "clock":
        return scene_clock
    if key == "face":
        return scene_face
    if key == "dawn":
        return lambda t, u: scene_timelapse(t, u, p["end"])
    if key == "phone":
        return lambda t, u: scene_phone(t, u, p["clock"], p["note"])
    if key == "send":
        return lambda t, u: send_scene(t, u, p["msg"], p["to"], p["f"], p["type"], p["hold"], p["yellow"])
    if key == "mae":
        return lambda t, u: recv_scene(t, u, "mae", timeline.MSG_MAE, 50)
    if key == "jarde":
        return lambda t, u: recv_scene(t, u, "jarde", timeline.MSG_JARDE, 46)
    if key == "jose":
        return scene_jose
    if key == "einar":
        return scene_einar
    if key == "final":
        return scene_final
    raise KeyError(key)


def load(version):
    global SCENES, CAPS, DUR
    scenes, CAPS, DUR = timeline.build(version)
    SCENES = [(a, b, scene_fn(k, p)) for a, b, k, p in scenes]


XFADE = 0.45


def vignette():
    y, x = np.mgrid[0:H, 0:W]
    r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    v = 1 - 0.38 * np.clip((r - 0.55) / 0.75, 0, 1) ** 1.6
    return v[..., None].astype(np.float32)


VIG = vignette()


def draw_texts(img, texts):
    d = ImageDraw.Draw(img)
    for tx in texts:
        kind = tx[0]
        if kind == "rect":
            _, x0, y0, x1, y1, c = tx
            d.rectangle([x0, y0, x1, y1], fill=c)
            continue
        if kind == "cap_small":
            continue
        _, s, x, y, size, c = tx
        f = font(size, "SemiBold" if kind != "text" else "Bold")
        if kind == "text":
            d.text((x, y), s, font=f, fill=c, anchor="mt")
        elif kind == "textl":
            d.text((x, y), s, font=f, fill=c, anchor="lt")
        elif kind == "textr":
            d.text((x, y), s, font=f, fill=c, anchor="rt")
        elif kind == "tag":
            d.text((x, y), s, font=f, fill=c, anchor="mt")


def draw_caption(img, t):
    for a, b, txt, pos in CAPS:
        if not (a <= t < b):
            continue
        alpha = min(ease(P(t, a, a + 0.4)), 1 - P(t, b - 0.4, b))
        final = pos in ("final", "quote")
        size = 68 if final else 64
        f = font(size, "Bold")
        lines = [ln for part in txt.split("\n") for ln in wrap(part, f, 980 if final else 900)]
        lh = int(size * 1.24)
        total = len(lines) * lh
        y0 = 300 if pos == "top" else (1320 if final else 1430 - total // 2)
        rise = int((1 - ease(P(t, a, a + 0.5))) * 24)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        bw = max(f.getlength(ln) for ln in lines) + 80
        pad_b = 110 if pos == "final" else 26
        ld.rounded_rectangle([W / 2 - bw / 2, y0 - 30 + rise, W / 2 + bw / 2, y0 + total + pad_b + rise], radius=26,
                             fill=(10, 10, 24, int(195 * alpha)))
        for i, ln in enumerate(lines):
            yy = y0 + i * lh + rise
            ld.text((W / 2 + 3, yy + 4), ln, font=f, fill=(0, 0, 0, int(160 * alpha)), anchor="mt")
            ld.text((W / 2, yy), ln, font=f, fill=(255, 255, 255, int(255 * alpha)), anchor="mt")
        if pos == "final":
            kk = ease(P(t, a + 1.0, a + 1.8))
            ld.text((W / 2, y0 + total + 26 + rise), "22.12", font=font(44, "Medium"), fill=(255, 216, 77, int(255 * kk * alpha)), anchor="mt")
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    return img


def render_scene(fn, t, a):
    low, texts = fn(t, t - a)
    up = low.resize((W, H), Image.NEAREST)
    for tx in texts:
        if tx[0] == "overlay":
            _, src, (fx0, fy0, fx1, fy1), al = tx
            X0, Y0 = int(round(fx0 * S)), int(round(fy0 * S))
            X1, Y1 = int(round(fx1 * S)), int(round(fy1 * S))
            big = src.resize((W, H), Image.NEAREST).resize((max(1, X1 - X0), max(1, Y1 - Y0)), Image.NEAREST)
            up.paste(big, (X0, Y0), Image.new("L", big.size, int(255 * al)))
    texts = [tx for tx in texts if tx[0] != "overlay"]
    draw_texts(up, texts)
    for tx in texts:
        if tx[0] == "cap_small":
            _, s, a0, b0 = tx
            u = t - a
            al = min(P(u, a0, a0 + 0.5), 1 - P(u, b0 - 0.5, b0))
            if al > 0:
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(lay).text((W / 2, 300), s.upper(), font=font(48, "SemiBold"), fill=(210, 220, 255, int(235 * al)), anchor="mt")
                up = Image.alpha_composite(up.convert("RGBA"), lay).convert("RGB")
    return up


def frame(t):
    cur = None
    for i, (a, b, fn) in enumerate(SCENES):
        if a <= t < b or (i == len(SCENES) - 1 and t >= a):
            cur = i
            break
    a, b, fn = SCENES[cur]
    img = render_scene(fn, t, a)
    if cur + 1 < len(SCENES) and t > b - XFADE:
        na, nb, nfn = SCENES[cur + 1]
        nxt = render_scene(nfn, t, na)
        img = Image.blend(img, nxt, P(t, b - XFADE, b))
    img = draw_caption(img, t)
    arr = np.asarray(img).astype(np.float32) * VIG
    fade = min(P(t, 0, 1.2), 1 - P(t, DUR - 1.6, DUR))
    arr *= fade
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def main():
    os.makedirs(OUT, exist_ok=True)
    version = sys.argv[2]
    load(version)
    if sys.argv[1] == "test":
        os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
        for ts in sys.argv[3:]:
            t = float(ts)
            frame(t).save(os.path.join(OUT, "frames", f"{version}_{t:06.2f}.jpg"), quality=85)
        return
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    dst = os.path.join(OUT, f"video-{version}-sem-audio.mp4")
    p = subprocess.Popen([ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                          "-c:v", "libx264", "-preset", "slow", "-tune", "animation", "-crf", "10",
                          "-profile:v", "high", "-level", "4.2", "-g", "60", "-bf", "2",
                          "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                          dst],
                         stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        p.stdin.write(frame(i / FPS).tobytes())
        if i % 150 == 0:
            print(f"{i}/{n}", flush=True)
    p.stdin.close()
    p.wait()
    print("ok", dst)


if __name__ == "__main__":
    main()
