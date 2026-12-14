# I LOVE YOU
# JIN2 Â· @jin_22ee Â· 2026    Free to use for personal projects, see LICENSE.txt.
#
# run:   pip install -r requirements.txt
#        python i_love_you.py
# keys:  Space pause Â· R restart Â· S screenshot Â· Esc quit

import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import pygame

LOOP, BUILD = 20.0, 3.0
TRAIL = 0.35
HERE = Path(__file__).parent
PHRASES = json.loads((HERE / "sprites" / "phrases.json").read_text(encoding="utf-8"))


def trim(a):
    # cut the empty margin around each phrase so they can sit close together
    ys, xs = np.nonzero(a > 0.05)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


SPRITES = [trim(cv2.imread(str(HERE / "sprites" / f"{i:02d}.png"), cv2.IMREAD_UNCHANGED)[:, :, 3].astype(np.float32) / 255)
           for i in range(len(PHRASES))]
RTL = {"Arabic", "Hebrew", "Persian", "Pashto", "Urdu", "Yiddish", "Uyghur"}
N = len(PHRASES)

W, H = 1080, 960
CX, CY = 540, 480                 # centre of the heart on screen
WIDTH = 840                       # heart width in pixels
TEXT_PX = 19                      # text height
PITCH = 21                        # one row of text every this many pixels
GAP = 14                          # space between phrases in a row
TURN = 5.5
WALL = 22                         # half the thickness of the heart's side, in pixels
DOME = 70                         # how much the faces bulge out beyond the side

# right half of the outline (x, y as fractions of the width), top dip to bottom tip
HALF = [(0.0, -0.3575), (0.0301, -0.3662), (0.0563, -0.3844), (0.0825, -0.4024), (0.109, -0.4199),
        (0.1373, -0.4328), (0.1671, -0.4422), (0.1981, -0.4489), (0.231, -0.4507), (0.264, -0.4489),
        (0.2947, -0.4418), (0.3236, -0.43), (0.349, -0.41), (0.3738, -0.3887), (0.3993, -0.3687),
        (0.4241, -0.3474), (0.4442, -0.322), (0.4604, -0.295), (0.4741, -0.267), (0.4852, -0.2379),
        (0.4928, -0.2073), (0.4964, -0.1751), (0.4982, -0.1421), (0.4969, -0.109), (0.4928, -0.077),
        (0.4857, -0.0462), (0.4767, -0.0162), (0.465, 0.0126), (0.4513, 0.0406), (0.4351, 0.0676),
        (0.4176, 0.0941), (0.3988, 0.12), (0.3788, 0.1454), (0.3562, 0.1698), (0.3319, 0.1923),
        (0.3075, 0.2149), (0.2826, 0.2362), (0.2577, 0.2575), (0.2329, 0.2788), (0.208, 0.3001),
        (0.1831, 0.3214), (0.1577, 0.3414), (0.1323, 0.3614), (0.1069, 0.3815), (0.0809, 0.4002),
        (0.0548, 0.4185), (0.028, 0.4352), (0.0, 0.4489)]


def outline():
    # mirror the half and fill
    right = np.array(HALF) * WIDTH
    left = right[::-1] * [-1, 1]
    pts = np.concatenate([right, left]) + [CX, CY]
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.round(pts * 4).astype(np.int32)], 255, lineType=cv2.LINE_AA, shift=2)
    return m > 127


INSIDE = outline()
DIST = cv2.distanceTransform(INSIDE.astype(np.uint8), cv2.DIST_L2, 5)
RAD = 1 - DIST / DIST.max()                # 0 in the middle, 1 on the edge
MASK = INSIDE.astype(np.float32)


_CACHE = {}


def sprite(idx, k):
    key = (idx, round(k * 200))
    if key not in _CACHE:
        a = SPRITES[idx]
        _CACHE[key] = cv2.resize(a, (max(1, round(a.shape[1] * k)), max(1, round(a.shape[0] * k))),
                                 interpolation=cv2.INTER_AREA)
    return _CACHE[key]


def stamp(img, idx, x, y, k, shown):
    # one phrase, centred on (x, y); only the typed part is visible
    a = sprite(idx, k)
    h, w = a.shape
    if shown < 1:
        cut = int(w * shown)
        a = a.copy()
        if PHRASES[idx][0] in RTL:
            a[:, :w - cut] = 0
        else:
            a[:, cut:] = 0
    x0, y0 = int(x - w / 2), int(y - h / 2)
    cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    p = a[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
    img[cy0:cy1, cx0:cx1] = np.maximum(img[cy0:cy1, cx0:cx1], p)


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


# depth: flat sides, bulging faces, a raised rim just inside the edge
lip = np.exp(-((DIST - 14) / 5.0) ** 2) * 10 - np.exp(-((DIST - 34) / 7.0) ** 2) * 7
Z = (WALL + DOME * np.sqrt(np.clip(1 - RAD ** 2, 0, 1)) + lip) * INSIDE
Z = cv2.GaussianBlur(Z.astype(np.float32), (0, 0), 2.0) * INSIDE
ZX, ZY = np.gradient(Z, axis=1), np.gradient(Z, axis=0)

# chrome environment: sky, horizon band, floor
SKY = np.array([255, 240, 248], dtype=np.float32) / np.float32(255.0)
BAND = np.array([128, 62, 114], dtype=np.float32) / np.float32(255.0)
FLOOR = np.array([252, 152, 206], dtype=np.float32) / np.float32(255.0)


def chrome(ry, rx):
    # reflected environment colour from the reflection vector
    sky = smooth((ry - 0.12) / 0.3)
    floor = smooth((-ry - 0.05) / 0.4)
    c = BAND[None] * (1 - sky - floor)[:, None] + SKY[None] * sky[:, None] + FLOOR[None] * floor[:, None]
    streak = np.exp(-((rx + 0.35) / 0.08) ** 2) * smooth((ry + 0.1) / 0.3)      # side highlight
    return c + streak[:, None] * 0.5


# pixel rows inside the heart, split into runs
RUNS = []
for y in range(H):
    cols = np.nonzero(MASK[y] > 0)[0]
    if len(cols):
        for run in np.split(cols, np.nonzero(np.diff(cols) > 1)[0] + 1):
            RUNS.append((y, run))


def fit_row(xl, xr, first, k):
    # justify phrases to fill [xl, xr] exactly
    span = xr - xl
    picks, used, j = [], 0.0, first
    for _ in range(40):
        for tries in range(12):                    # look for a shorter one if it does not fit
            idx = (j + tries * 5) % N
            w = SPRITES[idx].shape[1] * k
            if used + w + (GAP if picks else 0) <= span:
                break
        else:
            break
        used += w + (GAP if picks else 0)
        picks.append((idx, w))
        j = idx + 7
    if not picks:
        return []
    gap = (span - sum(w for _, w in picks)) / max(len(picks) - 1, 1)
    out, x = [], xl if len(picks) > 1 else xl + (span - picks[0][1]) / 2
    for idx, w in picks:
        out.append((idx, x, w))
        x += w + gap
    return out


LAYOUT = {0: [], 1: []}
_k = TEXT_PX / SPRITES[0].shape[0]
for r, y in enumerate(range(int(CY - 0.47 * WIDTH), int(CY + 0.46 * WIDTH), PITCH)):
    band = RAD[max(y - TEXT_PX // 2, 0):min(y + TEXT_PX // 2, H - 1)].max(0)    # full text height must fit
    cols = np.nonzero(band < 0.985)[0]
    if len(cols) < 20:
        continue
    for run in np.split(cols, np.nonzero(np.diff(cols) > 1)[0] + 1):
        if len(run) < 20:
            continue
        for side in (0, 1):
            for j, (idx, x, w) in enumerate(fit_row(run[0], run[-1], r * 13 + side * 29 + int(run[0]), _k)):
                LAYOUT[side].append((r, j, idx, x, w, y))


def texture(t, side):
    # text sheet for one face (side 0 = front, 1 = back), typed in during BUILD
    layer = np.zeros((H, W), np.float32)
    count = 0
    for r, j, idx, x, w, y in LAYOUT[side]:
        start = 0.1 + ((r * 7919 + j * 104729 + side * 31) % 997) / 997 * (BUILD - 0.6)
        shown = smooth((t - start) / 0.3)
        if shown > 0:
            stamp(layer, idx, x + w / 2, y, _k, shown)
            count += 1
    return layer, count


WD = 2 * WALL + 8                         # side wall texture width
SIDE_ROWS = sorted({y for _, _, _, _, _, y in LAYOUT[0]})


def side_texture(t):
    # text for the side walls (end 0 = left, 1 = right)
    tex = np.zeros((2, H, WD), np.float32)
    count = 0
    for end in (0, 1):
        for r, y in enumerate(SIDE_ROWS):
            for tries in range(N):
                idx = (r * 17 + end * 41 + tries * 3) % N
                ks = min(_k, (WD - 6) / SPRITES[idx].shape[1])
                if ks >= _k * 0.55:                   # allow some shrinking to fit
                    break
            start = 0.1 + ((r * 6007 + end * 911) % 997) / 997 * (BUILD - 0.6)
            shown = smooth((t - start) / 0.3)
            if shown > 0:
                a_ = sprite(idx, ks)
                hh, ww = a_.shape
                x0, y0 = int(WD / 2 - ww / 2), int(y - hh / 2)
                if 0 <= y0 and y0 + hh <= H and x0 >= 0:
                    tex[end, y0:y0 + hh, x0:x0 + ww] = np.maximum(tex[end, y0:y0 + hh, x0:x0 + ww], a_)
                    count += 1
    return tex, count


def render(t):
    # text-mapped heart rotating about the vertical axis
    front, n1 = texture(t, 0)
    back, n2 = texture(t, 1)
    side, n3 = side_texture(t)
    th = 2 * np.pi * t / TURN
    c, s = np.cos(th), np.sin(th)
    out = np.zeros((H, W, 3), np.float32)
    for y, run in RUNS:
        x = run.astype(np.float32) - CX
        z, zx, zy = Z[y, run], ZX[y, run], ZY[y, run]
        norm = np.sqrt(zx * zx + zy * zy + 1)
        # front and back faces
        X = np.concatenate([x, x])
        D = np.concatenate([z, -z])
        tex = np.concatenate([front[y, run], back[y, (2 * CX - run).clip(0, W - 1)]])
        nx = np.concatenate([-zx, zx]) / np.concatenate([norm, norm])
        ny = np.concatenate([zy, zy]) / np.concatenate([norm, norm])
        nz = np.concatenate([1 / norm, -1 / norm])
        # side walls at both ends of the run
        for end, xe in ((0, run[0]), (1, run[-1])):
            ze = max(float(Z[y, xe]), WALL * 0.8)
            zs = np.arange(-ze, ze, 0.7, dtype=np.float32)
            u = ((ze - zs) if end == 0 else (zs + ze)) / (2 * ze) * (WD - 1)
            X = np.concatenate([X, np.full(len(zs), xe - CX, np.float32)])
            D = np.concatenate([D, zs])
            tex = np.concatenate([tex, side[end, y, u.astype(int)]])
            nx = np.concatenate([nx, np.full(len(zs), -1.0 if end == 0 else 1.0)])
            ny = np.concatenate([ny, np.full(len(zs), 0.12)])
            nz = np.concatenate([nz, np.zeros(len(zs))])
        sx = X * c + D * s + CX                      # screen x
        depth = -X * s + D * c                       # towards the viewer
        nxr, nzr = nx * c + nz * s, -nx * s + nz * c # rotated normal
        ry, rx = 2 * nzr * ny, 2 * nzr * nxr         # reflection vector
        ry = np.where(nz == 0, 0.25, ry)             # walls: fixed softer light
        col_ = chrome(ry, rx)
        rim = np.clip(1 - np.abs(nzr), 0, 1)
        val = col_ * (tex * (0.95 + 0.8 * rim))[:, None]
        cols = np.round(sx).astype(int)
        ok = (cols >= 0) & (cols < W) & (nzr > -0.05)
        order = np.argsort(depth[ok])                # painter's order
        out[y, cols[ok][order]] = val[ok][order]
    return out, {"languages": N, "phrases": n1 + n2 + n3}, n1 + n2 + n3


# window

TITLE = "I LOVE YOU \u00b7 ABHI"
SIGN = "ABHI \u00b7 2026"
DIM, PINK = (120, 112, 128), (255, 122, 182)


def to_surface(img):
    return pygame.surfarray.make_surface((np.clip(img, 0, 1) * 255).astype(np.uint8).transpose(1, 0, 2))


def glow(img, k, radius, amount):
    small = cv2.resize(img, (W // k, H // k), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), max(1, radius / k))
    return cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR) * amount


def window_size():
    # shrink to fit small or scaled screens
    info = pygame.display.Info()
    k = 1.0
    if info.current_w > 0 and info.current_h > 0:
        k = min(1.0, 0.85 * info.current_h / H, 0.95 * info.current_w / W)
    return int(W * k), int(H * k)


import zipfile

_orig_texture = texture
_orig_side_texture = side_texture
_tex_cache = {}
_side_cache = None


def texture(t, side):
    if t >= 3.8:
        if side not in _tex_cache:
            _tex_cache[side] = _orig_texture(4.0, side)
        return _tex_cache[side]
    return _orig_texture(t, side)


def side_texture(t):
    global _side_cache
    if t >= 3.8:
        if _side_cache is None:
            _side_cache = _orig_side_texture(4.0)
        return _side_cache
    return _orig_side_texture(t)


def make_bg_levels(size, levels=10):
    sw, sh = size
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    r2 = ((xx - sw * 0.5) / (sw * 0.36)) ** 2 + ((yy - sh * 0.48) / (sh * 0.36)) ** 2
    halo = np.exp(-r2 * 1.45)[:, :, None]
    base = halo * np.array([0.085, 0.022, 0.056], dtype=np.float32)
    surfs = []
    for k in range(levels):
        boost = 1.0 + 0.55 * (k / max(levels - 1, 1))
        arr = (np.clip(base * boost, 0, 1) * 255).astype(np.uint8)
        surfs.append(pygame.surfarray.make_surface(arr.transpose(1, 0, 2)).convert())
    return surfs


def make_bokeh_bank():
    palette = [(255, 225, 240), (255, 160, 210), (255, 232, 196)]
    bank = []
    sz = 18
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    r2 = ((xx - (sz - 1) * 0.5) / 3.2) ** 2 + ((yy - (sz - 1) * 0.5) / 3.2) ** 2
    dot = np.exp(-r2)
    for col in palette:
        levels = []
        for lv in range(6):
            a = 0.06 + 0.22 * (lv / 5.0)
            arr = np.zeros((sz, sz, 3), dtype=np.uint8)
            for ch in range(3):
                arr[:, :, ch] = np.clip(dot * col[ch] * a, 0, 255).astype(np.uint8)
            levels.append(pygame.surfarray.make_surface(arr.transpose(1, 0, 2)).convert())
        bank.append(levels)
    return bank


def make_particles(count=42):
    rng = np.random.default_rng(18)
    return (
        rng.uniform(0.04, 0.96, count),
        rng.uniform(0.04, 0.96, count),
        rng.uniform(-0.005, 0.005, count),
        rng.uniform(-0.015, -0.004, count),
        rng.uniform(0, 2 * np.pi, count),
        rng.integers(0, 3, count),
    )


def draw_particles(dst, t, parts, bank, size):
    sw, sh = size
    px, py, vx, vy, phase, cidx = parts
    xs = ((px + vx * t) % 1.0) * sw
    ys = ((py + vy * t) % 1.0) * sh
    tw = 0.5 + 0.5 * np.sin(t * 1.5 + phase)
    for i in range(len(px)):
        lv = min(5, int(tw[i] * 6))
        dst.blit(bank[cidx[i]][lv], (int(xs[i]) - 9, int(ys[i]) - 9), special_flags=pygame.BLEND_RGB_ADD)


def heartbeat(t):
    p = (t % 1.3) / 1.3
    lub = np.exp(-((p - 0.12) / 0.045) ** 2)
    dub = 0.60 * np.exp(-((p - 0.27) / 0.055) ** 2)
    return float(lub + dub)


def make_hud(size):
    sw, sh = size
    sc = sw / float(W)
    brand_font = pygame.font.SysFont("segoeui,arial,helvetica,sans-serif", max(14, int(round(20 * sc))), bold=True)
    sub_font = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew,monospace", max(11, int(round(14 * sc))))
    dot = brand_font.render("\u25cf ", True, PINK)
    sig = brand_font.render(SIGN, True, (238, 232, 242))
    sub = sub_font.render(f"{N} languages", True, (118, 108, 128))
    w = max(dot.get_width() + sig.get_width(), sub.get_width()) + 8
    h = dot.get_height() + sub.get_height() + 8
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.blit(dot, (0, 0))
    surf.blit(sig, (dot.get_width(), 0))
    surf.blit(sub, (0, dot.get_height() + 2))
    pos = (int(56 * sc), sh - int(82 * (sh / float(H))))
    return surf, pos, sub_font


def render_heart_surf(t, trail_state, size):
    img, _, _ = render(t)
    trail_state = img if trail_state is None else np.maximum(trail_state * TRAIL, img)
    shown = trail_state + glow(trail_state, 4, 5, 0.80) + glow(trail_state, 8, 22, 0.48)
    surf = to_surface(shown)
    if size != (W, H):
        surf = pygame.transform.smoothscale(surf, size)
    return surf.convert(), trail_state


def load_cache(cache_path, n_frames):
    if not cache_path.exists():
        return None
    try:
        with zipfile.ZipFile(cache_path, "r") as zf:
            if len(zf.namelist()) != n_frames:
                return None
            out = []
            for i in range(n_frames):
                buf = np.frombuffer(zf.read(f"{i:03d}.png"), dtype=np.uint8)
                bgr = cv2.imdecode(buf, cv2.IMREAD_COLOR)
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                out.append(pygame.surfarray.make_surface(rgb.transpose(1, 0, 2)).convert())
            return out
    except Exception:
        return None


def save_cache(cache_path, frames):
    tmp = cache_path.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_STORED) as zf:
        for i, surf in enumerate(frames):
            rgb = pygame.surfarray.array3d(surf).transpose(1, 0, 2)
            bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
            ok, buf = cv2.imencode(".png", bgr, [cv2.IMWRITE_PNG_COMPRESSION, 1])
            if ok:
                zf.writestr(f"{i:03d}.png", buf.tobytes())
    tmp.replace(cache_path)


def export_mp4(window, frames, bg_levels, parts, bank, hud_surf, hud_pos, size, turn_sec):
    out_path = Path(__file__).with_name(f"abhi_heart_smooth_{int(time.time())}.mp4")
    fps = 60
    total = int(round(turn_sec * 2.0 * fps))
    sw, sh = size
    writer = cv2.VideoWriter(str(out_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (sw, sh))
    n = len(frames)
    canvas = pygame.Surface(size).convert()
    for i in range(total):
        pygame.event.pump()
        t = i / float(fps)
        beat = heartbeat(t)
        bg_idx = min(len(bg_levels) - 1, int(beat * (len(bg_levels) - 1)))
        canvas.blit(bg_levels[bg_idx], (0, 0))
        draw_particles(canvas, t, parts, bank, size)
        f_idx = int(((t / turn_sec) % 1.0) * n) % n
        canvas.blit(frames[f_idx], (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        canvas.blit(hud_surf, hud_pos)
        rgb = pygame.surfarray.array3d(canvas).transpose(1, 0, 2)
        writer.write(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
        if i % 15 == 0 or i == total - 1:
            pygame.display.set_caption(f"{TITLE}  \u00b7  Saving MP4 ({int((i + 1) * 100 / total)}%)")
    writer.release()
    pygame.display.set_caption(TITLE)
    print(f"Saved 60fps video: {out_path}")


def main():
    pygame.init()
    size = window_size()
    window = pygame.display.set_mode(size)
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    bg_levels = make_bg_levels(size)
    bank = make_bokeh_bank()
    parts = make_particles()
    hud_surf, hud_pos, status_font = make_hud(size)

    n_frames = 120
    turn_sec = float(TURN)
    t_base = 4.0
    cache_path = Path(__file__).with_name(f"abhi_heart_cache_{n_frames}_{size[0]}x{size[1]}.zip")

    cached = load_cache(cache_path, n_frames)
    if cached is not None:
        frames = cached
        bake_idx = n_frames
        bake_trail = None
    else:
        bake_trail = None
        for w in range(n_frames - 4, n_frames):
            img, _, _ = render(t_base + (w / float(n_frames)) * TURN)
            bake_trail = img if bake_trail is None else np.maximum(bake_trail * TRAIL, img)
        frames = []
        bake_idx = 0

    phase = 0.0
    sim_t = 0.0
    paused = False
    dragging, drag_x = False, 0
    intro_active = False
    intro_t = 0.0
    intro_trail = None

    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                pygame.quit()
                return
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_SPACE:
                    paused = not paused
                elif e.key == pygame.K_r:
                    intro_active = True
                    intro_t = 0.0
                    intro_trail = None
                elif e.key == pygame.K_UP:
                    turn_sec = max(2.5, turn_sec - 0.5)
                elif e.key == pygame.K_DOWN:
                    turn_sec = min(12.0, turn_sec + 0.5)
                elif e.key == pygame.K_s:
                    out_png = Path(__file__).with_name(f"abhi_heart_{int(time.time())}.png")
                    pygame.image.save(window, str(out_png))
                    print(f"Saved screenshot: {out_png}")
                elif e.key == pygame.K_v and len(frames) == n_frames:
                    export_mp4(window, frames, bg_levels, parts, bank, hud_surf, hud_pos, size, turn_sec)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                dragging, drag_x = True, e.pos[0]
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                dragging = False
            elif e.type == pygame.MOUSEMOTION and dragging and len(frames) == n_frames:
                phase = (phase + (e.pos[0] - drag_x) / float(size[0])) % 1.0
                drag_x = e.pos[0]

        dt = clock.tick(60) / 1000.0
        sim_t += dt
        beat = heartbeat(sim_t)
        bg_idx = min(len(bg_levels) - 1, int(beat * (len(bg_levels) - 1)))
        window.blit(bg_levels[bg_idx], (0, 0))
        draw_particles(window, sim_t, parts, bank, size)

        if intro_active:
            if not paused:
                intro_t += min(dt, 0.08)
            surf, intro_trail = render_heart_surf(intro_t, intro_trail, size)
            window.blit(surf, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            if intro_t >= 3.2:
                intro_active = False
                phase = ((intro_t - t_base) / TURN) % 1.0
        elif bake_idx < n_frames:
            t_frame = t_base + (bake_idx / float(n_frames)) * TURN
            surf, bake_trail = render_heart_surf(t_frame, bake_trail, size)
            frames.append(surf)
            bake_idx += 1
            window.blit(surf, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            pct = int(bake_idx * 100 / n_frames)
            st = status_font.render(f"caching {pct}%", True, (118, 108, 128))
            window.blit(st, (size[0] - st.get_width() - hud_pos[0], hud_pos[1] + 22))
            if bake_idx == n_frames:
                pygame.display.set_caption(f"{TITLE}  \u00b7  Saving cache...")
                save_cache(cache_path, frames)
                pygame.display.set_caption(TITLE)
        else:
            if not paused and not dragging:
                phase = (phase + dt / turn_sec) % 1.0
            f_idx = int(phase * n_frames) % n_frames
            window.blit(frames[f_idx], (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        window.blit(hud_surf, hud_pos)
        pygame.display.flip()


if __name__ == "__main__":
    sys.exit(main())

