"""The Last Watch, greybox. Plain numbers only: where things stand and how big they are.
Run `python3 layout.py` for the checks. 1 unit = 1 stud. x right, y away from the arrival, z up."""
import math
import numpy as np

SPEED, EYE = 18.0, 4.6      # walk speed from Config.luau, eye height of a player
SPAWN, EXIT = (0, -57), (0, 55)
RX, RY = 64, 62             # the fight area, a rounded rectangle

def edge(x, y):
    """0 in the middle, 1 at the foot of the cliffs."""
    return (abs(x / RX) ** 3 + abs(y / RY) ** 3) ** (1 / 3)

def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

ACID, WELL, CAMP = (31, 9), (-3, 6), (38, -31)

def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = 1.6 * smooth(20, 60, abs(x)) + .5 * np.sin(x * .11 + 1) * np.cos(y * .13)
    h = h * smooth(7, 16, abs(x - 3 * np.sin(y * .05)))                 # the road stays flat
    h = h - 2.6 * (1 - smooth(8, 17, np.hypot(x - ACID[0], y - ACID[1])))  # the acid hollow
    land = (1 - smooth(9, 21, abs(x))) * (1 - smooth(-52, -37, y))      # the arrival landing, up 5
    h = h * (1 - land) + 5 * land
    e = (abs(x / RX) ** 3 + abs(y / RY) ** 3) ** (1 / 3)
    rise = smooth(1.03, 1.3, e) * (15 + 4 * np.sin(x * .06) * np.cos(y * .05))
    gate = (1 - smooth(8, 12, abs(x))) * (y > 40)                       # the way out stays level
    return h + rise * (1 - gate)

def road(x, y):
    """Above 0 on the stone road and the round square in the middle."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    line = 6.5 - abs(x - 3 * np.sin(y * .05) * (abs(y) < 60))
    ring = 17 - np.hypot(x - WELL[0], y - WELL[1])
    return np.maximum(np.maximum(line, ring), np.minimum(11 - abs(x), -40 - y))

def track(x, y):
    """Above 0 on trodden earth: the camp, the towers, the poisoned hollow."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    def seg(a, b, w):
        ax, ay, bx, by = *a, *b
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        return w - np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay))
    return np.max([seg((8, -20), CAMP, 4), 13 - np.hypot(x - CAMP[0], y - CAMP[1]),
        17.5 - np.hypot(x - ACID[0], y - ACID[1]), seg((-12, -10), (-42, -24), 4),
        12 - np.hypot(x + 42, y + 24), seg((-14, 14), (-40, 30), 4.5), 9 - np.hypot(x + 38, y - 30)], 0)

# name: x, y, width, depth, height, turn in degrees. Everything here is cover or a landmark.
BOXES = {
    "exit_tower":   (0, 66, 26, 16, 66, 0),
    "deck_tower":   (-42, -25, 14, 14, 13, 12),      # climb it by the ramp: the high ground
    "deck_ramp":    (-27.5, -21.5, 17, 5, 7, 12),
    "fallen_tower": (-33, 21, 40, 10, 9, 28),        # lies across the left side, a wooden ramp
    "fallen_cabin": (-12.5, 32, 11, 11, 8, 20),
    "well":         (-3, 6, 9, 9, 3.4, 0),
    "stone_a":      (-16, -4, 5, 3.4, 8, 30),
    "stone_b":      (10, -6, 5, 3.4, 7, -28),
    "stone_c":      (10, 19, 5, 3.4, 9, 40),
    "stone_d":      (-11, 18, 6, 3.4, 4, -20),
    "blight_tree":  (50, 14, 17, 17, 70, 0),
    "root_a":       (31, 27, 22, 5, 7, 18),
    "root_b":       (43, -7, 18, 5, 6, -34),
    "tent":         (44, -36, 14, 12, 10, -30),
    "wagon":        (25, -36, 11, 6, 6.5, 24),
    "logs_a":       (24, -23, 9, 4.6, 4.4, -12),
    "logs_b":       (-19, -36, 9, 4.6, 4.4, 40),
    "crates_a":     (-10, -23, 6, 5, 5.5, 10),
    "crates_b":     (19, 41, 7, 5, 5.5, -16),
    "barrels":      (-24, 6, 6, 5, 4, 0),            # oil, next to the wood that burns
    "wall_a":       (-26, 44, 13, 3, 6, -14),
    "wall_b":       (36, 41, 15, 3, 6.5, 20),
    "lamp_l":       (-13, -46, 3.4, 3.4, 7, 0),
    "lamp_r":       (13, -46, 3.4, 3.4, 7, 0),
    "stump":        (-38, -46, 8, 8, 4.5, 0),
    "shrine":       (-46, 39, 7, 6, 7, 38),
    "boulder":      (30, -13, 6, 5, 4.5, 30),
    "wall_c":       (-54, 2, 3, 14, 7, 6),
}
ENEMY_SPAWNS = [(-40, 38), (24, 50), (-50, -8), (48, 34), (54, -14), (-6, 44)]   # points only, never models

def corners(b):
    x, y, w, d, _, t = b
    c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
    return [(x + u * w / 2 * c - v * d / 2 * s, y + u * w / 2 * s + v * d / 2 * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

def outside(b, px, py):
    """Distance from points to a box, 0 inside."""
    x, y, w, d, _, t = b
    c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
    u, v = (px - x) * c + (py - y) * s, -(px - x) * s + (py - y) * c
    return np.hypot(np.maximum(abs(u) - w / 2, 0), np.maximum(abs(v) - d / 2, 0))

def sees(a, b, za, zb, skip=()):
    t = np.linspace(.02, .98, 240); x, y, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, za + (zb - za) * t
    if (height(x, y) > z).any(): return False
    return not any(((outside(box, x, y) == 0) & (z < height(box[0], box[1]) + box[4])).any() for n, box in BOXES.items() if n not in skip)

def checks():
    X, Y = np.meshgrid(np.arange(-RX, RX + 1.), np.arange(-RY, RY + 1.)); inside = edge(X, Y) < .97
    solid = np.zeros_like(X, bool); near = np.full_like(X, 1e9)
    for n, b in BOXES.items():
        o = outside(b, X, Y); solid |= (o < 1.2) & (n != "deck_ramp"); near = np.minimum(near, o)
    free = inside & ~solid
    # routes: flood from the arrival, 8 ways
    import heapq
    D = np.full(X.shape, 1e9); s = (int(SPAWN[1] + RY), int(SPAWN[0] + RX)); D[s] = 0; q = [(0, s)]
    while q:
        d, (i, j) = heapq.heappop(q)
        if d > D[i, j]: continue
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                a, b = i + di, j + dj
                if 0 <= a < X.shape[0] and 0 <= b < X.shape[1] and free[a, b] and d + math.hypot(di, dj) < D[a, b]:
                    D[a, b] = d + math.hypot(di, dj); heapq.heappush(q, (D[a, b], (a, b)))
    out = {"reachable_share": round(float((D[free] < 1e9).mean()), 3), "seconds_from_arrival": {}}
    for n, p in dict(exit=EXIT, well=(-3, -2), deck=(-19, -20), fallen=(-28, 12), acid=(22, 4), camp=(35, -24), crates_b=(19, 36)).items():
        out["seconds_from_arrival"][n] = round(float(D[int(p[1] + RY), int(p[0] + RX)]) / SPEED, 1)
    H = height(X, Y); gy, gx = np.gradient(H); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    out["steepest_walkable_deg"] = round(float(slope[free & (edge(X, Y) < .93)].max()), 1)
    out["widest_empty_circle_radius"] = round(float(np.where(inside, np.minimum(near, (1 - edge(X, Y)) * RY + 4), 0).max()), 1)
    out["farthest_from_cover_mean"] = round(float(near[free].mean()), 1)
    out["ground_taken_share"] = round(float((solid & inside).sum() / inside.sum()), 2)
    eye = float(height(*SPAWN)) + EYE
    look = {"exit gate": ((0, 57), 6, ["exit_tower"]), "exit fire": ((0, 60), 58, ["exit_tower"]), "well": (WELL, 3, ["well"]), "deck tower": ((-42, -25), 12, ["deck_tower"]),
        "fallen tower": ((-33, 21), 8, ["fallen_tower"]), "acid": (ACID, 1.2, []), "blight tree": ((50, 14), 30, ["blight_tree"]), "tent": ((44, -36), 9, ["tent"])}
    out["seen_from_arrival"] = {n: bool(sees(SPAWN, p, eye, float(height(*p)) + z, k)) for n, (p, z, k) in look.items()}
    out["enemy_spawns_seen_from_arrival"] = [bool(sees(SPAWN, p, eye, float(height(*p)) + 3)) for p in ENEMY_SPAWNS]
    pts = [(x, y) for x in range(-50, 51, 10) for y in range(-40, 51, 10) if edge(x, y) < .9 and all(outside(b, x, y) > 1.2 for b in BOXES.values())]
    pairs = [sees(a, b, float(height(*a)) + EYE, float(height(*b)) + 3) for i, a in enumerate(pts) for b in pts[i + 1:] if math.dist(a, b) > 40]
    out["long_shots_open_share"] = round(sum(pairs) / len(pairs), 2)
    names = list(BOXES); out["touching"] = [(a, b) for i, a in enumerate(names) for b in names[i + 1:] if min(outside(BOXES[a], *map(np.array, zip(*corners(BOXES[b]))))) < .5 and "ramp" not in a + b and "fallen" not in a + b]
    return out

if __name__ == "__main__":
    import json; print(json.dumps(checks(), indent=1))
