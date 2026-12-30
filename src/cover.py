"""Capas dos Reels (1080x1920) das duas versões, no mesmo pixel art do vídeo.

Na grade do perfil o Instagram mostra o centro em 3:4 (y de 240 a 1680),
então todo o conteúdo fica entre y=300 e y=1620.

Uso: python src/cover.py  -> versoes-consolidadas/capa-*.png
"""
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import video as V  # noqa: E402

DST = os.path.join(V.ROOT, "versoes-consolidadas")
COVERS = {
    "mae": ("capa-homenagem-mae.png", "Feliz aniversário, mãe", None),
    "ambos": ("capa-homenagem-mae-e-bebe.png", "Um dia, duas comemorações", "A notícia chegou às 08:36"),
}


def balloon(img, x, y, c, hi, string_to):
    d = ImageDraw.Draw(img)
    d.line([(x + 10, y + 26), string_to], fill="#8a7a6a")
    d.ellipse([x, y, x + 20, y + 26], fill=c)
    d.ellipse([x + 4, y + 4, x + 9, y + 10], fill=hi)
    d.polygon([(x + 8, y + 26), (x + 12, y + 26), (x + 10, y + 29)], fill=c)


def low_art(version):
    img = Image.new("RGB", (V.LW, V.LH))
    # da madrugada (topo) ao dia dourado (base)
    V.grad(img, 0, V.LH - 1, "#141238", "#ffd9a0")
    d = ImageDraw.Draw(img)
    r = random.Random(4)
    for _ in range(70):
        x, y = r.randint(0, V.LW - 1), r.randint(0, 150)
        d.point((x, y), fill=V.mix("#141238", "#ffffff", r.uniform(0.3, 1) * (1 - y / 170)))
    # sol nascendo atrás dos dois
    for i in range(7, 0, -1):
        d.ellipse([135 - 30 - i * 9, 250 - 30 - i * 9, 135 + 30 + i * 9, 250 + 30 + i * 9],
                  fill=V.mix(img.getpixel((135, 250)), "#fff1c8", 0.07 * (8 - i)))
    # balões: coração amarelo (mãe) e azul (bebê)
    V.heart(img, 20, 176, 4, "#ffd84d")
    V.heart(img, 24, 180, 2, "#fff3b0")
    d.line([(34, 200), (40, 260)], fill="#8a7a6a")
    if version == "ambos":
        balloon(img, 226, 176, "#7fb4ff", "#cfe3ff", (232, 330))
    # Pablo (camiseta do aniversário) e a mãe, na altura certa um do outro
    V.outlined(img, V.draw_head, 178, 226, 0.52, smile=0.95, shirt="#f4f4f2", shirt_hi="#ffffff", collar=False, tee=True, emblem=True)
    V.outlined(img, V.draw_mom, 84, 300, 0.5, smile=1.0, phone_up=0)
    if version == "ambos":
        # o José na cadeirinha, na frente e entre os dois
        V.outlined(img, V.draw_jose, 129, 318, 0.0, s=0.44)
    # corações e brilhos
    for _ in range(14):
        x, y = r.randint(0, V.LW - 12), r.randint(120, 400)
        if r.random() < 0.5:
            V.heart(img, x, y, 1, r.choice(["#ff7a95", "#ffffff"]))
        else:
            d.rectangle([x, y, x + 1, y + 1], fill="#ffffff")
    return img


def cover(version):
    name, title, tag = COVERS[version]
    img = low_art(version).resize((V.W, V.H), Image.NEAREST)
    lay = Image.new("RGBA", (V.W, V.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    W = V.W
    # topo: data grande e título
    d.text((W / 2 + 6, 338), "22.12", font=V.font(190, "Bold"), fill=(20, 10, 40, 140), anchor="mt")
    d.text((W / 2, 330), "22.12", font=V.font(190, "Bold"), fill="#ffd84d", anchor="mt")
    tf = V.font(64, "Bold")
    tw = tf.getlength(title) + 70
    d.rounded_rectangle([W / 2 - tw / 2, 560, W / 2 + tw / 2, 660], radius=26, fill=(10, 10, 24, 200))
    d.text((W / 2, 574), title, font=tf, fill="#ffffff", anchor="mt")
    if tag:
        ff = V.font(42, "SemiBold")
        fw = ff.getlength(tag) + 50
        d.rounded_rectangle([W / 2 - fw / 2, 684, W / 2 + fw / 2, 748], radius=22, fill=(127, 180, 255, 235))
        d.text((W / 2, 694), tag, font=ff, fill="#10224a", anchor="mt")
    # base: frase e chamada
    qf = V.font(50, "Bold")
    quote = ["Quando minha família vence,", "eu venço também."]
    d.rounded_rectangle([60, 1400, W - 60, 1590], radius=26, fill=(10, 10, 24, 200))
    for i, ln in enumerate(quote):
        d.text((W / 2, 1426 + i * 66), ln, font=qf, fill="#ffffff", anchor="mt")
    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    os.makedirs(DST, exist_ok=True)
    path = os.path.join(DST, name)
    img.save(path, optimize=True)
    print("ok", path)
    return path


if __name__ == "__main__":
    for v in COVERS:
        cover(v)
