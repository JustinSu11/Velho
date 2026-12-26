"""White Layer VFX generator.

Draws one effect as 4 white flipbook sheets
(glow, rim, middle, core), plus a tinted preview.

Usage:
  python wlvfx.py --shape burst --out out/
  python wlvfx.py --shape slash --frames 16 --cell 256

Outputs (in --out):
  <shape>_glow.png  _rim.png  _middle.png  _core.png
    (white on transparent, NxN flipbook grid)
  <shape>_preview.gif  (fire / lightning / poison,
    dark and bright backgrounds)
  <shape>_preview.png  (contact sheet of the GIF)
"""
import argparse
import math
import os

import cv2
import numpy as np
from PIL import Image

LAYERS = ["glow", "rim", "middle", "core"]

ELEMENTS = {
    "fire": ["#FF3A00", "#FF7A00", "#FFC23A", "#FFFFFF"],
    "lightning": ["#2A4BFF", "#5FB4FF", "#BDE8FF", "#FFFFFF"],
    "poison": ["#3D0A6B", "#7A2BD9", "#9CFF3A", "#F4FFE0"],
}


def ease_out(t):
    return 1 - (1 - t) ** 3


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)],
                    np.float32) / 255


# ---------- shapes: return a filled uint8 mask ----------

def burst_mask(s, t, rng_seed):
    """Spiky anime impact. t in [0,1]."""
    m = np.zeros((s, s), np.uint8)
    c = s / 2
    rng = np.random.default_rng(rng_seed)
    spikes = 9
    jitter = rng.uniform(0.75, 1.15, spikes)
    grow = ease_out(min(t / 0.35, 1.0))
    r_out = 0.46 * s * (0.25 + 0.75 * grow)
    r_in = r_out * (0.55 - 0.2 * t)
    pts = []
    for i in range(spikes * 2):
        a = i * math.pi / spikes + 0.15 * t
        r = r_out * jitter[i // 2] if i % 2 == 0 else r_in
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    pts = (np.array(pts) * 16).astype(np.int32)
    cv2.fillPoly(m, [pts], 255, cv2.LINE_AA, shift=4)
    return m


def slash_mask(s, t, rng_seed):
    """Crescent slash arc sweeping across."""
    m = np.zeros((s, s), np.uint8)
    c = s / 2
    sweep = ease_out(min(t / 0.4, 1.0))
    a0 = math.radians(200)
    a1 = a0 + math.radians(160) * sweep
    r = 0.34 * s
    thick = 0.16 * s * (1 - 0.5 * t)
    n = 40
    outer, inner = [], []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        taper = math.sin(math.pi * i / n) ** 0.7
        w = thick * taper
        outer.append((c + r * math.cos(a), c + r * math.sin(a)))
        inner.append((c + (r - w) * math.cos(a),
                      c + (r - w) * math.sin(a) + w * 0.3))
    pts = (np.array(outer + inner[::-1]) * 16).astype(np.int32)
    cv2.fillPoly(m, [pts], 255, cv2.LINE_AA, shift=4)
    return m


SHAPES = {"burst": burst_mask, "slash": slash_mask}


# ---------- dissipate: break into chunks ----------

def breakup(mask, t, seed):
    """After t=0.5, eat holes so it breaks into chunks."""
    if t <= 0.5:
        return mask
    k = (t - 0.5) / 0.5
    s = mask.shape[0]
    rng = np.random.default_rng(seed)
    noise = rng.random((s // 16, s // 16)).astype(np.float32)
    noise = cv2.resize(noise, (s, s), interpolation=cv2.INTER_CUBIC)
    keep = (noise > k * 0.9).astype(np.float32)
    keep = cv2.GaussianBlur(keep, (0, 0), 1.2)
    out = mask.astype(np.float32) * np.clip(keep * 1.4 - 0.2, 0, 1)
    return out.astype(np.uint8)


# ---------- the 4 white layers ----------

def layers_for(mask, t, s):
    """Return dict layer -> alpha (float 0..1)."""
    body = mask.astype(np.float32) / 255
    fade = 1.0 if t < 0.6 else max(0.0, 1 - (t - 0.6) / 0.4)

    # middle: flat body, hard edges, 2 tone steps max
    middle = body * fade

    # rim: edge band = body minus eroded body
    k = max(3, s // 40) | 1
    er = cv2.erode(mask, np.ones((k, k), np.uint8))
    rim = np.clip(body - er.astype(np.float32) / 255, 0, 1)
    rim = np.clip(rim * 1.6, 0, 1) * 0.85 * fade

    # core: thin hot center, dies first
    core_fade = 1.0 if t < 0.35 else max(0.0, 1 - (t - 0.35) / 0.3)
    # thin: only the deepest ~35% of the shape
    dist = cv2.distanceTransform((mask > 127).astype(np.uint8),
                                 cv2.DIST_L2, 5)
    core = (dist > 0.65 * max(dist.max(), 1)).astype(np.uint8) * 255
    core = cv2.GaussianBlur(core, (0, 0), 1.0)
    core = core.astype(np.float32) / 255 * core_fade

    # glow: wide, soft, low alpha, dies last
    glow_fade = 1.0 if t < 0.7 else max(0.0, 1 - (t - 0.7) / 0.3)
    big = cv2.dilate(mask, np.ones((k * 3, k * 3), np.uint8))
    glow = cv2.GaussianBlur(big.astype(np.float32) / 255, (0, 0), s / 22)
    glow = glow * 0.38 * glow_fade

    return {"glow": glow, "rim": rim, "middle": middle, "core": core}


def white_rgba(alpha):
    a = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
    rgba = np.full(alpha.shape + (4,), 255, np.uint8)
    rgba[..., 3] = a
    return rgba


def build(shape, frames, cell, seed):
    grid = int(math.ceil(math.sqrt(frames)))
    sheets = {n: np.zeros((grid * cell, grid * cell, 4), np.uint8)
              for n in LAYERS}
    per_frame = []
    for f in range(frames):
        t = f / (frames - 1)
        m = SHAPES[shape](cell, t, seed)
        m = breakup(m, t, seed + 7)
        lay = layers_for(m, t, cell)
        per_frame.append(lay)
        y, x = divmod(f, grid)
        for n in LAYERS:
            # clear 2px border so flipbook cells never bleed
            a = lay[n].copy()
            a[:2, :] = a[-2:, :] = a[:, :2] = a[:, -2:] = 0
            sheets[n][y * cell:(y + 1) * cell,
                      x * cell:(x + 1) * cell] = white_rgba(a)
    return sheets, per_frame, grid


def composite(lay, tints, bg):
    """Stack glow < rim < middle < core. Glow and core additive."""
    out = np.ones(lay["glow"].shape + (3,), np.float32) * hexrgb(bg)
    for n, tint in zip(LAYERS, tints):
        a = lay[n][..., None]
        col = hexrgb(tint)
        if n in ("glow", "core"):
            out = out + a * col
        else:
            out = out * (1 - a) + a * col
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


def preview(per_frame, out_base, cell):
    frames = []
    for lay in per_frame + per_frame[-1:] * 4:
        rows = []
        for bg in ("#0E0E16", "#C9D3DD"):
            rows.append(np.hstack([composite(lay, ELEMENTS[e], bg)
                                   for e in ELEMENTS]))
        frames.append(Image.fromarray(np.vstack(rows)))
    frames[0].save(out_base + "_preview.gif", save_all=True,
                   append_images=frames[1:], duration=40, loop=0)
    picks = np.linspace(0, len(per_frame) - 1, 6).astype(int)
    sheet = [np.vstack([np.hstack([composite(per_frame[i],
                                              ELEMENTS[e], "#0E0E16")
                                    for i in picks])])
             for e in ELEMENTS]
    Image.fromarray(np.vstack(sheet)).save(out_base + "_preview.png")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--shape", choices=SHAPES, default="burst")
    p.add_argument("--frames", type=int, default=16)
    p.add_argument("--cell", type=int, default=256)
    p.add_argument("--seed", type=int, default=3)
    p.add_argument("--out", default="out")
    a = p.parse_args()
    if math.ceil(math.sqrt(a.frames)) * a.cell > 1024:
        raise SystemExit("Sheet > 1024px: Roblox limit. "
                         "Lower --cell or --frames.")
    os.makedirs(a.out, exist_ok=True)
    sheets, per_frame, grid = build(a.shape, a.frames, a.cell, a.seed)
    base = os.path.join(a.out, a.shape)
    for n, img in sheets.items():
        Image.fromarray(img).save(f"{base}_{n}.png")
    preview(per_frame, base, a.cell)
    print(f"grid {grid}x{grid}, cell {a.cell}px -> {a.out}/")


if __name__ == "__main__":
    main()
