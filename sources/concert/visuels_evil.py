"""Visuels animés des écrans pour « Evil » (110 BPM), calés sur les temps.

Dessinés au quart de la résolution des écrans puis agrandis ×4 sans lissage : aplats francs, pas de détail fin
(règle graphique des écrans de cartes), fichiers légers et peu de trafic réseau.
Centre : 15×9 cartes = 1920×1152 px. Côtés : 8×17 cartes = 1024×2176 px.
Les durées d'image sont en ticks (50 ms) : WzÉcrans les relit telles quelles.
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont

BEAT_TICKS = 60 / 110 / 0.05          # 10,909 ticks par temps
OUT = "ecrans_evil"
os.makedirs(OUT, exist_ok=True)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
C = (480, 288)        # centre, au quart
S = (256, 544)        # côtés, au quart

NOIR = (8, 6, 10)
ROUGE = (225, 20, 35)
ROUGE_F = (90, 8, 16)
VIOLET = (140, 40, 220)
BLANC = (245, 242, 240)
BLEU = (40, 90, 230)
BLEU_F = (10, 20, 60)
BLEU_C = (110, 190, 255)
OR = (240, 190, 40)


def police(t):
    return ImageFont.truetype(F, t)


def texte(d, xy, s, taille, coul, ancre="mm"):
    d.text(xy, s, font=police(taille), fill=coul, anchor=ancre)


def durees(nb_temps, par_temps):
    """Durées (ticks) de nb_temps × par_temps images, calées sur la grille des temps."""
    n = nb_temps * par_temps
    bornes = [round(i * BEAT_TICKS / par_temps) for i in range(n + 1)]
    return [max(1, bornes[i + 1] - bornes[i]) for i in range(n)]


def sauver(nom, images, ticks):
    big = [im.resize((im.width * 4, im.height * 4), Image.NEAREST).convert("P", palette=Image.ADAPTIVE, colors=32)
           for im in images]
    chemin = f"{OUT}/{nom}.gif" if len(big) > 1 else f"{OUT}/{nom}.png"
    if len(big) > 1:
        big[0].save(chemin, save_all=True, append_images=big[1:], duration=[t * 50 for t in ticks], loop=0,
                    disposal=1, optimize=False)
    else:
        big[0].save(chemin)
    print(f"{nom}: {len(big)} image(s), {sum(ticks) if ticks else 0} ticks, {os.path.getsize(chemin)//1024} Ko")


def neuf(taille, fond=NOIR):
    im = Image.new("RGB", taille, fond)
    return im, ImageDraw.Draw(im)


# ------------------------------------------------------------------ intro : un trait rouge qui s'ouvre temps après temps
def intro():
    ims_c, ims_s = [], []
    for k in range(8):
        im, d = neuf(C)
        w = int(C[0] * 0.9 * (k + 1) / 8)
        d.rectangle([C[0] // 2 - w // 2, C[1] // 2 - 3, C[0] // 2 + w // 2, C[1] // 2 + 3], fill=ROUGE)
        if k >= 6:
            texte(d, (C[0] // 2, C[1] // 2 - 50), "IX", 70, ROUGE_F)
        ims_c.append(im)
        im, d = neuf(S)
        h = int(S[1] * 0.9 * (k + 1) / 8)
        d.rectangle([S[0] // 2 - 3, S[1] - 20 - h, S[0] // 2 + 3, S[1] - 20], fill=ROUGE)
        ims_s.append(im)
    t = durees(8, 1)
    sauver("evil-intro-c", ims_c, t)
    sauver("evil-intro-s", ims_s, t)


# ------------------------------------------------------------------ couplet : égaliseur qui frappe sur les temps
HAUTEURS = [[0.55, 0.8, 0.45, 0.9, 0.6, 0.75, 0.5, 0.95, 0.65, 0.7, 0.4, 0.85, 0.55, 0.8, 0.5],
            [0.7, 0.5, 0.85, 0.6, 0.95, 0.45, 0.8, 0.55, 0.9, 0.5, 0.75, 0.6, 0.85, 0.45, 0.7]]


def couplet():
    ims_c, ims_s = [], []
    n = 15
    for k in range(16):                   # 8 temps × 2 images (frappe, retombée)
        temps, demi = divmod(k, 2)
        im, d = neuf(C)
        texte(d, (C[0] // 2, 30), "WÔZORFÔZ", 26, BLANC)
        larg = C[0] / n
        for i in range(n):
            h = HAUTEURS[temps % 2][(i + temps * 3) % n] * (1.0 if demi == 0 else 0.55)
            hb = int(h * 190)
            coul = ROUGE if (i + temps) % 3 else VIOLET
            x0 = int(i * larg + 4)
            d.rectangle([x0, C[1] - 16 - hb, int(x0 + larg - 8), C[1] - 16], fill=coul)
        ims_c.append(im)
        im, d = neuf(S)
        for j in range(6):                # chevrons qui descendent d'un cran par temps
            y = ((j * 100 + temps * 25 + demi * 12) % 600) - 40
            coul = ROUGE if j % 2 else VIOLET
            d.polygon([(30, y), (S[0] // 2, y + 60), (S[0] - 30, y), (S[0] - 30, y + 26), (S[0] // 2, y + 86),
                       (30, y + 26)], fill=coul)
        ims_s.append(im)
    t = durees(8, 2)
    sauver("evil-couplet-c", ims_c, t)
    sauver("evil-couplet-s", ims_s, t)


# ------------------------------------------------------------------ pause : IX bleu qui respire
def pause():
    ims_c, ims_s = [], []
    for k in range(8):
        a = 0.5 - 0.5 * math.cos(2 * math.pi * k / 8)
        coul = tuple(int(BLEU_F[i] + (BLEU[i] - BLEU_F[i]) * a) for i in range(3))
        im, d = neuf(C, BLEU_F)
        texte(d, (C[0] // 2, C[1] // 2 - 10), "IX", 170, coul)
        ims_c.append(im)
        im, d = neuf(S, BLEU_F)
        for j in range(4):
            y0 = S[1] - 40 - j * 120
            d.rectangle([40, y0 - 70, S[0] - 40, y0], fill=coul if j <= int(a * 4) else BLEU_F)
        ims_s.append(im)
    t = durees(8, 1)
    sauver("evil-pause-c", ims_c, t)
    sauver("evil-pause-s", ims_s, t)


# ------------------------------------------------------------------ montée : jauge qui se remplit sur 16 temps
def montee():
    ims_c, ims_s = [], []
    for k in range(16):
        flash = k >= 14
        im, d = neuf(C, BLANC if (flash and k % 2 == 0) else NOIR)
        coul = NOIR if (flash and k % 2 == 0) else BLANC
        d.rectangle([40, 120, C[0] - 40, 168], outline=coul, width=4)
        d.rectangle([48, 128, 48 + int((C[0] - 96) * (k + 1) / 16), 160], fill=coul)
        texte(d, (C[0] // 2, 70), "WÔZORFÔZ", 34, coul)
        ims_c.append(im)
        im, d = neuf(S, BLANC if (flash and k % 2 == 0) else NOIR)
        for j in range(k + 1):
            y = S[1] - 20 - j * 32
            d.rectangle([40, y - 22, S[0] - 40, y], fill=NOIR if (flash and k % 2 == 0) else (ROUGE if j > 11 else BLANC))
        ims_s.append(im)
    t = durees(16, 1)
    sauver("evil-montee-c", ims_c, t)
    sauver("evil-montee-s", ims_s, t)


# ------------------------------------------------------------------ refrain : frappe rouge / noir à chaque temps
def frappe(nom, fort, sous_titre):
    ims_c, ims_s = [], []
    for k in range(16):                  # 8 temps × 2 (frappe, retombée)
        temps, demi = divmod(k, 2)
        inverse = temps in (3, 7)        # 4e temps de chaque mesure : blanc
        if demi == 0:
            fond = BLANC if inverse else fort
            lettre = fort if inverse else BLANC
        else:
            fond, lettre = NOIR, fort
        im, d = neuf(C, fond)
        texte(d, (C[0] // 2, C[1] // 2 - 20), "IX", 190, lettre)
        if sous_titre:
            texte(d, (C[0] // 2, C[1] - 34), sous_titre, 30, lettre)
        ims_c.append(im)
        im, d = neuf(S, fond if demi == 0 else NOIR)
        if demi:
            d.rectangle([S[0] // 2 - 20, 30, S[0] // 2 + 20, S[1] - 30], fill=fort)
        else:
            texte(d, (S[0] // 2, S[1] // 2), "IX", 120, lettre)
        ims_s.append(im)
    t = durees(8, 2)
    sauver(f"{nom}-c", ims_c, t)
    sauver(f"{nom}-s", ims_s, t)


# ------------------------------------------------------------------ pont : lignes bleues qui défilent lentement
def pont():
    ims_c, ims_s = [], []
    for k in range(16):
        im, d = neuf(C, BLEU_F)
        for j in range(8):
            y = int((j * 36 + k * 36 / 16 * 2) % 288)
            d.rectangle([0, y, C[0], y + 4], fill=BLEU if j % 2 else BLEU_C)
        texte(d, (C[0] // 2, C[1] // 2), "WÔZORFÔZ", 40, BLANC)
        ims_c.append(im)
        im, d = neuf(S, BLEU_F)
        for j in range(10):
            y = int((j * 56 + k * 7) % 544)
            d.rectangle([S[0] // 2 - 6, y, S[0] // 2 + 6, y + 24], fill=BLEU_C if j % 2 else BLEU)
        ims_s.append(im)
    t = durees(8, 2)
    sauver("evil-pont-c", ims_c, t)
    sauver("evil-pont-s", ims_s, t)


# ------------------------------------------------------------------ fin : image fixe
def fin():
    im, d = neuf(C)
    texte(d, (C[0] // 2, 100), "MERCI", 90, BLANC)
    texte(d, (C[0] // 2, 190), "WÔZORFÔZ", 40, ROUGE)
    texte(d, (C[0] // 2, 240), "2018 – 2027", 30, OR)
    sauver("evil-fin-c", [im], None)
    im, d = neuf(S)
    texte(d, (S[0] // 2, S[1] // 2 - 40), "IX", 130, ROUGE)
    texte(d, (S[0] // 2, S[1] // 2 + 80), "9 ANS", 40, OR)
    sauver("evil-fin-s", [im], None)


intro()
couplet()
pause()
montee()
frappe("evil-refrain", ROUGE, None)
frappe("evil-final", ROUGE, "9 ANS")
pont()
fin()
