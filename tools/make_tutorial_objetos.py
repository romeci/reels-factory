#!/usr/bin/env python3
"""Tutorial animado v3 — SOMENTE objetos/motion graphics (sem bonecos).

Voz padrão registrada: Edge TTS neural pt-BR-FranciscaNeural (ver docs/VOZ.md).
Legenda karaokê sincronizada pelas WordBoundaries do Edge TTS.
Uso: .venv/bin/python tools/make_tutorial_objetos.py [--voice pt-BR-AntonioNeural]
"""
import argparse, asyncio, math, random, struct, subprocess, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

def find_root():
    p = Path(__file__).resolve()
    for cand in [p.parent, *p.parents]:
        if (cand / "studio/templates/fonts/Montserrat-ExtraBold.ttf").exists():
            return cand
    raise SystemExit("raiz do projeto não encontrada")
ROOT = find_root()
OUT = ROOT / "projects" / "exemplo-ia-2min"; OUT.mkdir(parents=True, exist_ok=True)
WORK = OUT / "_anim_obj_tmp"; WORK.mkdir(exist_ok=True)
W, H, FPS = 720, 1280, 30
FXB = str(ROOT / "studio/templates/fonts/Montserrat-ExtraBold.ttf")
FBEB = str(ROOT / "studio/templates/fonts/BebasNeue-Regular.ttf")
def font(size, bold=True):
    return ImageFont.truetype(FXB if bold else FBEB, size)

SCENES = [
    {"say": "IA em dois minutos! Três tarefas que você ainda faz na mão.",
     "title": "IA EM 2 MINUTOS", "sub": "3 tarefas resolvidas"},
    {"say": "Um: resumir e-mails longos e já sair com a lista de prioridades.",
     "title": "1  RESUMIR E-MAILS", "sub": "prioridades em segundos"},
    {"say": "Dois: transformar um rascunho bagunçado em texto pronto para publicar.",
     "title": "2  RASCUNHO » TEXTO", "sub": "bagunça virando texto pronto"},
    {"say": "Três: uma única frase vira tabela ou plano, prontinhos.",
     "title": "3  UMA FRASE » TABELA", "sub": "plano pronto na hora"},
    {"say": "Testa uma dessas hoje! Qual tarefa você ainda faz na mão? Comenta aí!",
     "title": "TESTA HOJE!", "sub": "qual você ainda faz na mão?"},
]

# ---------- narração + fronteiras de palavra ----------
async def gen_edge(text, voice, rate, mp3path):
    import edge_tts
    comm = edge_tts.Communicate(text, voice, rate=rate)
    words, sents, audio = [], [], bytearray()
    async for chunk in comm.stream():
        if chunk.get("type") == "audio":
            audio += chunk["data"]
        elif chunk.get("type") == "WordBoundary":
            words.append({"t": chunk["text"], "start": chunk["offset"] / 10_000_000,
                          "dur": chunk["duration"] / 10_000_000})
        elif chunk.get("type") == "SentenceBoundary":
            sents.append({"text": chunk.get("text", ""), "start": chunk["offset"] / 10_000_000,
                          "dur": chunk["duration"] / 10_000_000})
    mp3path.write_bytes(bytes(audio))
    if not words and sents:  # distribui as palavras dentro de cada frase
        for s in sents:
            toks = s["text"].split(); tot = sum(len(x) + 1 for x in toks) or 1; acc = s["start"]
            for tk in toks:
                d = s["dur"] * (len(tk) + 1) / tot
                words.append({"t": tk, "start": acc, "dur": d}); acc += d
    return words

def make_narration(i, text, voice):
    mp3, wav = WORK / f"n{i}.mp3", WORK / f"n{i}.wav"
    words = []
    try:
        words = asyncio.run(gen_edge(text, voice, "+5%", mp3))
        if not mp3.exists() or mp3.stat().st_size < 1000: raise RuntimeError("mp3 vazio")
    except Exception as e:
        print(f"edge-tts indisponível (cena {i}: {e}); fallback say", flush=True)
        aiff = WORK / f"n{i}.aiff"
        subprocess.run(["say", "-v", "Luciana", "-r", "175", "-o", str(aiff), text], check=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(aiff), "-ar", "22050", "-ac", "1", str(wav)], check=True)
        words = []
    if mp3.exists() and mp3.stat().st_size > 1000:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-ar", "22050", "-ac", "1", str(wav)], check=True)
    with wave.open(str(wav)) as wf:
        dur = wf.getnframes() / wf.getframerate()
    if not words:  # proporcional ao tamanho das palavras
        toks = text.split(); tot = sum(len(x) + 1 for x in toks); acc = 0.0
        for tk in toks:
            d = dur * (len(tk) + 1) / tot
            words.append({"t": tk, "start": acc, "dur": d}); acc += d
    return wav, words, dur

# ---------- easings ----------
def clamp01(x): return max(0.0, min(1.0, x))
def smootherstep(x):
    x = clamp01(x); return x * x * x * (x * (x * 6 - 15) + 10)
def ease_out_back(x):
    x = clamp01(x); c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def pop(t, delay, dur=0.45):
    return max(0.0, ease_out_back((t - delay) / dur))
def seg_prog(t, delay, dur):
    return smootherstep((t - delay) / dur)

# ---------- fundo com blobs desfocados em parallax ----------
def make_layers():
    base = Image.new("RGB", (W, H)); d = ImageDraw.Draw(base)
    top, bot = (14, 16, 38), (40, 24, 64)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(top[c] + (bot[c] - top[c]) * k) for c in range(3)))
    blobs = Image.new("RGBA", (960, 1440), (0, 0, 0, 0)); bd = ImageDraw.Draw(blobs)
    rng = random.Random(11)
    for _ in range(26):
        x, y, r = rng.randint(-100, 900), rng.randint(-100, 1400), rng.randint(90, 260)
        col = rng.choice([(255, 140, 40, 46), (70, 130, 255, 42), (150, 90, 255, 38), (0, 210, 180, 36)])
        bd.ellipse([x - r, y - r, x + r, y + r], fill=col)
    blobs = blobs.filter(ImageFilter.GaussianBlur(58))
    return base, blobs
BASE, BLOBS = make_layers()
rng = random.Random(7)
PARTICLES = [(rng.randint(0, W), rng.randint(0, H), rng.uniform(10, 34), rng.uniform(0, 6.28)) for _ in range(30)]
CONFETTI = []
for i in range(90):
    CONFETTI.append({"x": rng.uniform(0, W), "delay": rng.uniform(0, 1.6), "spd": rng.uniform(120, 240),
                     "rot": rng.uniform(0, 6.28), "col": rng.choice([(255, 140, 40), (255, 210, 80), (90, 180, 255), (255, 110, 150), (120, 230, 160)]),
                     "w": rng.uniform(8, 15)})

# ---------- ícones animados (com escala) ----------
def icon_envelope(d, x, y, prog, sc):
    w_, h_ = 330 * sc, 215 * sc
    d.rounded_rectangle([x - w_/2, y - h_/2, x + w_/2, y + h_/2], radius=16 * sc, fill=(255, 255, 255), outline=(150, 160, 200), width=max(2, int(3 * sc)))
    flap = (1 - prog) * 68 * sc
    d.polygon([(x - w_/2 + 4 * sc, y - h_/2 + 4 * sc), (x + w_/2 - 4 * sc, y - h_/2 + 4 * sc), (x, y - flap)], fill=(255, 140, 40))
    d.polygon([(x - w_/2, y - h_/2), (x + w_/2, y - h_/2), (x, y)], outline=(120, 130, 175), width=max(2, int(4 * sc)))
    for i in range(3):
        lp = clamp01(prog * 3 - i)
        if lp > 0.02:
            yy = y + 24 * sc + i * 44 * sc; ln = (w_ - 80 * sc) * lp
            d.rounded_rectangle([x - w_/2 + 40 * sc, yy, x - w_/2 + 40 * sc + ln, yy + 17 * sc], radius=8 * sc, fill=(70, 90, 160))
def draw_check(d, x, y, prog, size=30):
    if prog <= 0: return
    p1 = (x, y + size * .15); p2 = (x + size * .42, y + size * .55); p3 = (x + size, y - size * .5)
    # desenha proporção do check via interpolação nos 2 traços
    if prog < 0.45:
        k = prog / .45; mx = p1[0] + (p2[0] - p1[0]) * k; my = p1[1] + (p2[1] - p1[1]) * k
        d.line([p1, (mx, my)], fill=(46, 196, 120), width=max(3, int(size * .22)))
    else:
        k = (prog - .45) / .55; mx = p2[0] + (p3[0] - p2[0]) * k; my = p2[1] + (p3[1] - p2[1]) * k
        d.line([p1, p2], fill=(46, 196, 120), width=max(3, int(size * .22)))
        d.line([p2, (mx, my)], fill=(46, 196, 120), width=max(3, int(size * .22)))
def icon_doc(d, x, y, prog, sc=1.0):
    w_, h_ = 270 * sc, 350 * sc
    d.rounded_rectangle([x - w_/2, y - h_/2, x + w_/2, y + h_/2], radius=18 * sc, fill=(255, 255, 255), outline=(150, 160, 200), width=max(2, int(3 * sc)))
    twist = 1 - prog
    for i in range(7):
        yy = y - h_/2 + 48 * sc + i * 41 * sc
        jit = twist * math.sin(i * 12.9) * 20 * sc
        y2 = yy + twist * math.cos(i * 7.3) * 13 * sc
        if prog > 0.03:  # linha limpa revelando da esquerda
            ln = (w_ - 60 * sc) * min(1.0, prog * 1.6)
            d.line([(x - w_/2 + 30 * sc, yy), (x - w_/2 + 30 * sc + ln, yy)], fill=(70, 90, 160), width=max(3, int(9 * sc)))
        if twist > 0.35:
            d.line([(x - w_/2 + 30 * sc + jit, yy), (x + w_/2 - 30 * sc - jit * .5, y2)], fill=(168, 78, 98), width=max(3, int(9 * sc)))
    if prog > 0.82:  # sparkles de conclusão
        k = (prog - 0.82) / 0.18
        for (sx, sy, ph) in [(x - w_/2 - 24, y - h_/2 + 10, 0), (x + w_/2 + 24, y - 40, 2), (x + w_/2 + 16, y + h_/2 - 6, 4)]:
            r = (10 + 12 * k) * (0.75 + 0.25 * math.sin(ph * 3)) * sc
            d.polygon([(sx, sy - r), (sx + r * .28, sy - r * .28), (sx + r, sy), (sx + r * .28, sy + r * .28),
                       (sx, sy + r), (sx - r * .28, sy + r * .28), (sx - r, sy), (sx - r * .28, sy - r * .28)], fill=(255, 200, 60))
def icon_table(d, x, y, prog, sc=1.0):
    cols, rows, cw, ch = 3, 4, 96 * sc, 64 * sc
    w_, h_ = cols * cw, rows * ch
    for r in range(rows):
        for c in range(cols):
            idx = r * cols + c
            k = pop(prog * 2.2, idx * 0.045, 0.5) if prog < 2 else 1.0
            if k < 0.08: continue
            ccw, cch = cw * min(1, k), ch * min(1, k)
            fill = (255, 140, 40) if r == 0 else (240, 244, 255)
            if ccw < 9 or cch < 9: continue
            cxp, cyp = x - w_/2 + c * cw + cw / 2, y - h_/2 + r * ch + ch / 2
            d.rounded_rectangle([cxp - ccw/2 + 3, cyp - cch/2 + 3, cxp + ccw/2 - 3, cyp + cch/2 - 3], radius=min(10 * sc, ccw / 2 - 1, cch / 2 - 1), fill=fill)
def mini_pencil(d, x, y, ang, sc=1.0):
    ca, sa = math.cos(ang), math.sin(ang)
    def rp(px, py):
        return (x + (px * ca - py * sa) * sc, y + (px * sa + py * ca) * sc)
    d.polygon([rp(-8, -52), rp(8, -52), rp(8, 30), rp(-8, 30)], fill=(255, 190, 60))
    d.polygon([rp(-8, -52), rp(8, -52), rp(8, -38), rp(-8, -38)], fill=(255, 150, 170))
    d.polygon([rp(-8, 30), rp(8, 30), rp(0, 52)], fill=(246, 206, 172))
    d.polygon([rp(-3, 43), rp(3, 43), rp(0, 52)], fill=(40, 40, 48))

def text_center(d, y, txt, fnt, fill):
    bb = d.textbbox((0, 0), txt, font=fnt)
    d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y), txt, font=fnt, fill=fill)
def fit_font(d, txt, start, maxw):
    sz = start
    while sz > 26:
        f = font(sz); bb = d.textbbox((0, 0), txt, font=f)
        if bb[2] - bb[0] <= maxw: return f
        sz -= 4
    return font(sz)

# ---------- legenda karaokê ----------
def draw_caption(d, scene, t):
    words = scene["words"]
    if not words or t > scene["aud_dur"]: return
    fnt = font(34); maxw = W - 90; line_h = 46
    lines, cur, curw = [], [], 0
    space = d.textbbox((0, 0), " ", font=fnt)[2]
    for wi, w in enumerate(words):
        ww = d.textbbox((0, 0), w["t"], font=fnt)[2]
        if cur and curw + space + ww > maxw:
            lines.append(cur); cur, curw = [], 0
        cur.append((wi, w)); curw += ww + (space if cur else 0)
    if cur: lines.append(cur)
    y0 = H - 210 - (len(lines) - 1) * line_h
    cur_i = -1
    for wi, w in enumerate(words):
        if w["start"] <= t < w["start"] + w["dur"]: cur_i = wi
    for li, line in enumerate(lines):
        total = sum(d.textbbox((0, 0), w["t"], font=fnt)[2] for _, w in line) + space * (len(line) - 1)
        x = (W - total) / 2; y = y0 + li * line_h
        for wi, w in line:
            col = (255, 255, 255)
            d.text((x, y), w["t"], font=fnt, fill=col)
            if wi == cur_i:
                ww = d.textbbox((0, 0), w["t"], font=fnt)[2]
                d.text((x, y), w["t"], font=fnt, fill=(255, 165, 40))
                d.rounded_rectangle([x - 2, y + 42, x + ww + 2, y + 48], radius=3, fill=(255, 165, 40))
            x += d.textbbox((0, 0), w["t"], font=fnt)[2] + space

def draw_scene(idx, t, dur):
    img = BASE.convert("RGBA")
    ox = int(120 * (0.5 + 0.5 * math.sin(t * 0.35))); oy = int(160 * (0.5 + 0.5 * math.cos(t * 0.28)))
    img.alpha_composite(BLOBS.crop((ox, oy, ox + W, oy + H)))
    img = img.convert("RGB"); d = ImageDraw.Draw(img)
    for (px, py, sp, ph) in PARTICLES:
        yy = (py - t * sp) % H; pr = 3 + 1.8 * (0.5 + 0.5 * math.sin(t * 3 + ph))
        d.ellipse([px - pr, yy - pr, px + pr, yy + pr], fill=(255, 170, 60) if ph > 3 else (140, 180, 255))
    prog = seg_prog(t, 0.25, max(0.3, dur - 0.9))
    ty = 104 - (1 - smootherstep(t / 0.5)) * 52
    text_center(d, ty, SCENES[idx]["title"], fit_font(d, SCENES[idx]["title"], 58, W - 56), (255, 255, 255))
    text_center(d, ty + 82, SCENES[idx]["sub"], font(39, bold=False), (200, 210, 240))
    bob = math.sin(t * 2 * math.pi * 0.8) * 8
    if idx == 0:
        cx, cy = W // 2, 560
        for k in range(2):  # anéis pulsantes
            r = 120 + ((t * 130 + k * 150) % 300)
            fade = max(0.0, 1 - (r - 120) / 300)
            col = tuple(int(70 + (255 - 70) * (1 - fade) * 0 + (60 + 140 * fade) * 0 + c * fade) for c in (90, 140, 255))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(110, 160, 255), width=3)
        for j, kind in enumerate(["env", "pen", "tbl"]):
            a = t * 1.1 + j * 2 * math.pi / 3
            ix, iy = cx + math.cos(a) * 185, cy + math.sin(a) * 185 + bob * 0.4
            sc = pop(t, 0.5 + j * 0.2)
            if sc <= 0: continue
            d.ellipse([ix - 56 * sc, iy - 56 * sc, ix + 56 * sc, iy + 56 * sc], fill=(255, 255, 255))
            if kind == "env": icon_envelope(d, ix, iy, 0.6, 0.34 * sc)
            elif kind == "pen": mini_pencil(d, ix, iy, 0.6 + math.sin(t * 3 + j) * .12, 0.62 * sc)
            else: icon_table(d, ix, iy, 1.0, 0.30 * sc)
        icon_envelope(d, cx, cy, seg_prog(t, 0.4, 1.4), 0.9 * pop(t, 0.2))
    elif idx == 1:
        icon_envelope(d, W // 2, 430 + bob, prog, 0.95)
        # card de checklist logo abaixo, itens surgindo em cascata
        cy = 700
        for i in range(3):
            lp = seg_prog(t, 0.7 + i * 0.55, 0.5)
            if lp <= 0: continue
            yy = cy + i * 78
            d.rounded_rectangle([110, yy, W - 110, yy + 60], radius=16, fill=(255, 255, 255))
            draw_check(d, 140, yy + 30, seg_prog(t, 1.0 + i * 0.55, 0.35), 34)
            ln = (W - 330) * seg_prog(t, 0.8 + i * 0.55, 0.6)
            if ln > 6: d.rounded_rectangle([205, yy + 22, 205 + ln, yy + 39], radius=8, fill=(70, 90, 160))
            if i == 0 and lp > 0.6:  # selo PRIORIDADE
                bx0, bx1 = W - 252, W - 126
                d.rounded_rectangle([bx0, yy - 18, bx1, yy + 14], radius=14, fill=(255, 140, 40))
                tf = font(24); bb = d.textbbox((0, 0), "TOP", font=tf)
                d.text(((bx0 + bx1 - (bb[2] - bb[0])) / 2 - bb[0], yy - 13), "TOP", font=tf, fill=(255, 255, 255))
    elif idx == 2:
        icon_doc(d, W // 2, 480 + bob, prog, 1.0)
        mini_pencil(d, W // 2 + 215, 640 + bob + math.sin(t * 6) * 6, 0.7, 1.1)
    elif idx == 3:
        # balão digitando a frase
        full = "resumo semanal » tabela"
        nch = int(len(full) * clamp01((t - 0.3) / 1.3)); shown = full[:nch]
        bw = min(560, 110 + d.textbbox((0, 0), shown, font=font(36))[2])
        d.rounded_rectangle([W//2 - bw/2, 318, W//2 + bw/2, 392], radius=26, fill=(255, 255, 255))
        text_center(d, 332, shown, font(36), (40, 50, 90))
        d.polygon([(W//2 - 60, 392), (W//2 - 16, 392), (W//2 - 60, 428)], fill=(255, 255, 255))
        icon_table(d, W // 2, 620 + bob, prog, 1.05)
        # minigráfico de barras abaixo da tabela
        for i in range(4):
            bh = 110 * seg_prog(t, 1.2 + i * 0.25, 0.8)
            if bh > 4:
                bx = W // 2 - 88 + i * 52
                d.rounded_rectangle([bx, 892 - bh, bx + 36, 892], radius=8, fill=(255, 165, 40) if i == 3 else (90, 180, 255))
    else:
        # leque de 3 cards + botão pulsante + confetti
        cards = [((255, 140, 40), "env"), ((90, 180, 255), "pen"), ((46, 196, 120), "tbl")]
        for i, (col, kind) in enumerate(cards):
            sc = pop(t, 0.3 + i * 0.22); yy = 520 + bob * (1 - i * 0.2) + abs(i - 1) * 26 - (14 if i == 1 else 0)
            if sc <= 0: continue
            xx = W // 2 + (i - 1) * 190
            d.rounded_rectangle([xx - 78 * sc, yy - 100 * sc, xx + 78 * sc, yy + 110 * sc], radius=22 * sc, fill=(255, 255, 255), outline=col, width=max(2, int(6 * sc)))
            if kind == "env": icon_envelope(d, xx, yy, 0.7, 0.36 * sc)
            elif kind == "pen": mini_pencil(d, xx, yy, 0.6, 0.85 * sc)
            else: icon_table(d, xx, yy, 1.0, 0.34 * sc)
        pulse = 1 + 0.05 * math.sin(t * 6)
        bw_, bh_ = 380 * pulse, 92 * pulse
        d.rounded_rectangle([W/2 - bw_/2, 760, W/2 + bw_/2, 760 + bh_], radius=46, fill=(255, 140, 40))
        text_center(d, 760 + 22 * pulse, "COMENTA AÍ!", font(int(44 * pulse)), (255, 255, 255))
        for c in CONFETTI:
            lt = t - 0.8 - c["delay"]
            if lt < 0: continue
            yy = lt * c["spd"] % 1150; xx = c["x"] + math.sin(lt * 3 + c["rot"] * 10) * 18
            ang = c["rot"] + lt * 4
            dx, dy = math.cos(ang) * c["w"] / 2, math.sin(ang) * c["w"] / 2
            d.line([(xx - dx, yy - dy), (xx + dx, yy + dy)], fill=c["col"], width=5)
    # indicador de progresso (5 dots)
    for i in range(5):
        yy = H - 290
        if i == idx:
            d.rounded_rectangle([W/2 - 70 + i * 36, yy, W/2 - 70 + i * 36 + 26, yy + 12], radius=6, fill=(255, 165, 40))
        else:
            d.ellipse([W/2 - 70 + i * 36 + 7, yy, W/2 - 70 + i * 36 + 19, yy + 12], fill=(120, 130, 170))
    draw_caption(d, SCENES[idx], t)
    zoom = 1.06 - 0.06 * smootherstep(min(1.0, t / max(0.1, dur)))
    cw, ch = int(W / zoom), int(H / zoom); x0, y0 = (W - cw) // 2, (H - ch) // 2
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)

def synth_music(dur, path):
    sr = 44100; n = int(sr * dur)
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 246.94, 293.66], [164.81, 220.0, 261.63]]
    notes = [523.25, 587.33, 659.25, 783.99, 659.25, 587.33, 523.25, 440.0]
    frames = bytearray()
    for i in range(n):
        t = i / sr; chord = chords[int(t // 2.0) % 4]
        env = min(1.0, (t % 2.0) / 0.4) * min(1.0, (2.0 - t % 2.0) / 0.4 + 0.2)
        v = sum(math.sin(2 * math.pi * f * t) for f in chord) / len(chord) * 0.04 * env
        nt = t % 0.5; ni = int(t // 0.5) % len(notes)
        v += math.sin(2 * math.pi * notes[ni] * t) * math.exp(-nt * 6) * 0.055
        frames += struct.pack("<h", int(max(-1, min(1, v)) * 32767))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(bytes(frames))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--voice", default="pt-BR-FranciscaNeural"); args = ap.parse_args()
    for i, s in enumerate(SCENES):
        s["wav"], s["words"], s["aud_dur"] = make_narration(i, s["say"], args.voice)
        s["dur"] = s["aud_dur"] + 0.55
    total = sum(s["dur"] for s in SCENES)
    print("cenas:", [round(s["dur"], 1) for s in SCENES], "total", round(total, 1), flush=True)
    synth_music(total, WORK / "music.wav")
    silent = WORK / "silent.mp4"
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(silent)],
                            stdin=subprocess.PIPE)
    XF = 0.35
    for idx, s in enumerate(SCENES):
        for f in range(int(s["dur"] * FPS)):
            t = f / FPS; img = draw_scene(idx, t, s["dur"])
            if idx < len(SCENES) - 1 and t > s["dur"] - XF:
                k = (t - (s["dur"] - XF)) / XF
                img = Image.blend(img, draw_scene(idx + 1, t - (s["dur"] - XF), SCENES[idx + 1]["dur"]), smootherstep(min(1, k)))
            proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()
    (WORK / "narr.txt").write_text("".join(f"file '{(WORK / f'n{i}.wav').resolve()}'\n" for i in range(len(SCENES))))
    suffix = "antonio" if "Antonio" in args.voice else "objetos"
    out = OUT / f"tutorial_{suffix}.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(silent), "-f", "concat", "-safe", "0", "-i", str(WORK / "narr.txt"),
                    "-i", str(WORK / "music.wav"),
                    "-filter_complex", "[1:a]aresample=44100[narr];[2:a]volume=0.38,lowpass=f=1100[mus];[narr][mus]amix=inputs=2:duration=first:normalize=0[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart", str(out)], check=True)
    print("final:", out, out.stat().st_size // 1024, "KB", flush=True)

if __name__ == "__main__":
    main()
