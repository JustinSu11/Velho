"""The Last Watch, greybox. Plain numbers only: where things stand and how big they are.
Run `python3 layout.py` for the checks. 1 unit = 1 stud. x right, y away from the arrival, z up."""
import math
import numpy as np

SPEED, EYE = 18.0, 4.6      # walk speed from Config.luau, eye height of a player
SPAWN, EXIT = (0, -100), (0, 98)
RX, RY = 112, 106           # the fight area, a rounded rectangle: as wide as 45 players are tall

def edge(x, y):
    """0 in the middle, 1 at the foot of the cliffs."""
    return (abs(x / RX) ** 3 + abs(y / RY) ** 3) ** (1 / 3)

def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

ACID, WELL, CAMP, MID = (58, 22), (-20, 12), (62, -56), (0, 4)
RING = 36                   # the round square in the middle

def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = 2.6 * smooth(40, 105, abs(x)) + .9 * np.sin(x * .06 + 1) * np.cos(y * .07)
    h = h * smooth(9, 22, abs(x)) * smooth(RING + 1, RING + 14, np.hypot(x - MID[0], y - MID[1]))   # road and square stay flat
    h = h - 3.6 * (1 - smooth(14, 27, np.hypot(x - ACID[0], y - ACID[1])))   # the acid hollow
    land = (1 - smooth(15, 36, abs(x))) * (1 - smooth(-90, -63, y))      # the arrival landing, up 10
    h = h * (1 - land) + 10 * land
    e = (abs(x / RX) ** 3 + abs(y / RY) ** 3) ** (1 / 3)
    rise = smooth(1.04, 1.32, e) * (26 + 7 * np.sin(x * .035) * np.cos(y * .03))
    gate = (1 - smooth(14, 20, abs(x))) * (y > 70)                       # the way out stays level
    return h + rise * (1 - gate)

def road(x, y):
    """Above 0 on the stone road and the round square in the middle."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    return np.maximum(np.maximum(9 - abs(x), RING - np.hypot(x - MID[0], y - MID[1])), np.minimum(15 - abs(x), -64 - y))

def track(x, y):
    """Above 0 on trodden earth: the camp, the towers, the poisoned hollow."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    def seg(a, b, w):
        ax, ay, bx, by = *a, *b
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        return w - np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay))
    spot = lambda p, w: w - np.hypot(x - p[0], y - p[1])
    return np.max([seg((8, -44), CAMP, 5), spot(CAMP, 18), spot(ACID, 28), seg((-24, -24), (-68, -40), 5), spot((-68, -40), 16),
        seg((-30, 24), (-64, 48), 6), spot((-62, 50), 13), spot(OIL, 13), seg((28, 30), (44, 74), 4.5), spot((46, 78), 11)], 0) + .9 * np.sin(x * .55 + 1.7 * np.sin(y * .4)) + .7 * np.sin(y * .7 + 1.3 * np.sin(x * .5))

OIL = (-46, 12)
# name: x, y, width, depth, height, turn in degrees. The part before # is the piece. Everything here is cover or a landmark.
BOXES = {
    "exit_tower":     (0, 116, 45, 27, 112, 0),
    "deck_tower":     (-70, -42, 18, 18, 17, 12),       # climb it by the ramp: the high ground
    "deck_ramp":      (-51.1, -37.5, 22, 6.5, 9, 12),
    "fallen_tower":   (-60, 42, 62, 16, 14, 28),        # lies across the left side, a wooden ramp
    "fallen_cabin":   (-29, 63, 16, 16, 12, 20),
    "blight_tree":    (92, 30, 32, 32, 135, 0),
    "root_a":         (60, 57, 40, 9, 13, 18),
    "root_b":         (72, -14, 34, 8, 11, -34),
    "warden_head":    (-86, 2, 19, 17, 17, 35),         # one of the six fell. Its head and hand lie here
    "warden_hand":    (34, -72, 14, 11, 10, -30),
    "well":           (-20, 12, 11, 11, 4.2, 0),
    "stone_a#1":      (34, 24, 8.5, 5.5, 13, -58),
    "stone_b#1":      (20, 39, 8.5, 5.5, 12, -32),
    "stone_c#1":      (-20, 39, 8.5, 5.5, 15, 30),
    "stone_d":        (-40, 32, 11, 6, 6.5, 62),
    "stone_a#2":      (-38, -10, 8.5, 5.5, 13, 290),
    "stone_c#2":      (-21, -30, 8.5, 5.5, 15, 150),
    "stone_b#2":      (21, -30, 8.5, 5.5, 12, 30),
    "stone_a#3":      (39, -8, 8.5, 5.5, 13, 70),
    "tent#1":         (74, -62, 14, 12, 10, -30),
    "tent#2":         (56, -78, 14, 12, 10, 24),
    "wagon":          (46, -50, 11, 6, 6.5, 24),
    "logs#1":         (27, -52, 9, 4.6, 4.4, -12),
    "logs#2":         (-30, -62, 9, 4.6, 4.4, 40),
    "logs#3":         (-88, -66, 9, 4.6, 4.4, -20),
    "logs#4":         (84, -34, 9, 4.6, 4.4, 70),
    "crates#1":       (-14, -50, 6, 5, 5.5, 10),
    "crates#2":       (48, 82, 7, 5, 5.5, -16),
    "crates#3":       (-58, -56, 7, 5, 5.5, 30),
    "crates#4":       (13, 62, 6, 5, 5.5, 80),
    "crates#5":       (88, -72, 7, 5, 5.5, 10),
    "barrels#1":      (-50, 7, 6, 5, 4, 0),             # oil, next to the wood that burns
    "barrels#2":      (40, 66, 6, 5, 4, 90),
    "barrels#3":      (30, -40, 6, 5, 4, 200),
    "wall_a#1":       (-52, 82, 17, 4, 10, -14),
    "wall_b#1":       (70, 80, 20, 4, 11, 24),
    "wall_c#1":       (-98, 32, 18, 4, 11, 80),
    "wall_a#2":       (-42, -82, 17, 4, 10, 18),
    "wall_c#2":       (98, -46, 18, 4, 11, 100),
    "wall_b#2":       (-66, -14, 20, 4, 11, -24),
    "wall_a#3":       (54, -22, 17, 4, 10, 40),
    "bouldera#1":     (26, 58, 8, 7, 7, 30),
    "bouldera#2":     (-90, -24, 8, 7, 7, 80),
    "bouldera#3":     (14, -66, 6, 5, 5, 10),
    "bouldera#4":     (-12, 78, 8, 7, 7, 140),
    "bouldera#5":     (92, 70, 9, 8, 8, 200),
    "bouldera#6":     (-74, 84, 9, 8, 8, 20),
    "stump#1":        (-66, -84, 11, 11, 6, 0),
    "stump#2":        (-10, 58, 8, 8, 4.5, 50),
    "stump#3":        (88, 90, 11, 11, 6, 90),
    "shrine":         (-88, 74, 9, 8, 9, 48),
    "lamp#1":         (-22, -80, 5, 5, 10, 0),
    "lamp#2":         (22, -80, 5, 5, 10, 0),
}
SCALE = {"exit_tower": 1.7, "deck_tower": 1.3, "deck_ramp": 1.3, "fallen_tower": 1.6, "fallen_cabin": 1.5, "blight_tree": 1.9, "root_a": 1.75, "root_b": 1.6, "well": 1.2, "stone_a": 1.65, "stone_b": 1.65,
    "stone_c": 1.65, "stone_d": 1.6, "wall_a": 1.35, "wall_b": 1.35, "wall_c": 1.35, "shrine": 1.3, "lamp": 1.4, "bouldera": 1.35, "stump": 1.2}
ENEMY_SPAWNS = [(-70, 74), (44, 92), (-92, -10), (92, 74), (98, -20), (-24, 86), (72, -36), (-60, -70)]   # points only, never models
# the wardens: giants of stone round the edge, facing the middle. x, y, height, is its bowl lit
WARDENS = [(-46, 119, 84, True), (46, 119, 84, True), (-122, 66, 78, False), (-126, -20, 78, False), (124, -62, 78, False), (-84, -112, 74, False)]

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
    for n, p in dict(exit=EXIT, middle=(0, 4), deck=(-38, -35), fallen=(-44, 24), acid=(42, 16), camp=(60, -56), far_right=(80, 84)).items():
        out["seconds_from_arrival"][n] = round(float(D[int(p[1] + RY), int(p[0] + RX)]) / SPEED, 1)
    H = height(X, Y); gy, gx = np.gradient(H); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    out["steepest_walkable_deg"] = round(float(slope[free & (edge(X, Y) < .93)].max()), 1)
    out["widest_empty_circle_radius"] = round(float(np.where(inside, np.minimum(near, (1 - edge(X, Y)) * RY + 5), 0).max()), 1)
    out["farthest_from_cover_mean"] = round(float(near[free].mean()), 1)
    out["ground_taken_share"] = round(float((solid & inside).sum() / inside.sum()), 2)
    eye = float(height(*SPAWN)) + EYE
    look = {"exit gate": ((0, 100), 9, ["exit_tower"]), "exit fire": ((0, 108), 96, ["exit_tower"]), "deck tower": ((-70, -42), 18, ["deck_tower"]), "fallen tower": ((-60, 42), 13, ["fallen_tower"]),
        "acid": (ACID, 1.5, []), "blight tree": ((92, 30), 60, ["blight_tree"]), "camp": ((74, -62), 9, ["tent#1"]), "fallen head": ((-86, 2), 14, ["warden_head"])}
    out["seen_from_arrival"] = {n: bool(sees(SPAWN, p, eye, float(height(*p)) + z, k)) for n, (p, z, k) in look.items()}
    out["enemy_spawns_seen_from_arrival"] = [bool(sees(SPAWN, p, eye, float(height(*p)) + 3)) for p in ENEMY_SPAWNS]
    pts = [(x, y) for x in range(-90, 91, 18) for y in range(-72, 91, 18) if edge(x, y) < .9 and all(outside(b, x, y) > 1.2 for b in BOXES.values())]
    pairs = [sees(a, b, float(height(*a)) + EYE, float(height(*b)) + 3) for i, a in enumerate(pts) for b in pts[i + 1:] if math.dist(a, b) > 70]
    out["long_shots_open_share"] = round(sum(pairs) / len(pairs), 2)
    names = list(BOXES); out["touching"] = [(a, b) for i, a in enumerate(names) for b in names[i + 1:] if min(outside(BOXES[a], *map(np.array, zip(*corners(BOXES[b]))))) < .5 and "ramp" not in a + b and "fallen" not in a + b]
    return out

if __name__ == "__main__":
    import json; print(json.dumps(checks(), indent=1))
