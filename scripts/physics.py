"""Small 2D marble physics: discs with spin against capsules, discs and timed gates."""
import math
import numpy as np

G = 1800.0
DT = 1 / 480
FPS = 60
REFRESH = 8  # steps between neighbour searches


def seg_array(segs):
    """[(x1, y1, x2, y2, half_thickness)] -> array"""
    return np.array(segs, float).reshape(-1, 5)


class World:
    def __init__(self, segs, height, e=0.32, mu=0.35, settled=()):
        self.segs = seg_array(segs)
        self.h, self.e, self.mu = height, e, mu
        self.settled = np.array(settled, float).reshape(-1, 3)  # x, y, r

    def run(self, spawns, t_end, gate=None):
        """spawns: [{'t','x','y','vx','vy','r', ...}] sorted by t. gate(t, balls) -> extra segments."""
        balls = [dict(s, id=i, a=0.0, w=0.0, vx=s.get('vx', 0.0), vy=s.get('vy', 0.0), done=False, path=[])
                 for i, s in enumerate(spawns)]
        every = round(1 / (DT * FPS))
        for k in range(int(t_end / DT)):
            t = k * DT
            live = [b for b in balls if b['t'] <= t and not b['done']]
            extra = gate(t, live) if gate is not None else ()
            for b in live:
                if k % every == 0:
                    b['path'].append((t, b['x'], b['y'], b['a']))
                b['vy'] += G * DT
                b['x'] += b['vx'] * DT
                b['y'] += b['vy'] * DT
                b['a'] += b['w'] * DT
                if k % REFRESH == 0 or 'near' not in b:
                    self._neighbours(b)
                self._walls(b, b['near'])
                self._walls(b, extra)
                for d in b['discs']:
                    self._disc(b, *d)
                if b['y'] > self.h + 30:
                    b['path'].append((t, b['x'], b['y'], b['a']))
                    b['done'] = True
            for i, p in enumerate(live):
                for q in live[i + 1:]:
                    self._pair(p, q)
        return balls

    def _hit(self, b, nx, ny, depth):
        b['x'] += nx * depth
        b['y'] += ny * depth
        vn = b['vx'] * nx + b['vy'] * ny
        if vn >= 0:
            return
        e = self.e if vn < -70 else 0.0
        jn = -(1 + e) * vn
        tx, ty = -ny, nx
        slip = b['vx'] * tx + b['vy'] * ty - b['w'] * b['r']
        jt = max(-self.mu * jn, min(self.mu * jn, -slip / 3))
        b['vx'] += jn * nx + jt * tx
        b['vy'] += jn * ny + jt * ty
        b['w'] -= 2 * jt / b['r']

    def _neighbours(self, b):
        """Everything the marble could reach before the next refresh."""
        s, x, y = self.segs, b['x'], b['y']
        m = b['r'] + 14 + 1.5 * REFRESH * DT * math.hypot(b['vx'], b['vy'])
        near = (np.minimum(s[:, 0], s[:, 2]) - s[:, 4] - m < x) & (np.maximum(s[:, 0], s[:, 2]) + s[:, 4] + m > x) & \
               (np.minimum(s[:, 1], s[:, 3]) - s[:, 4] - m < y) & (np.maximum(s[:, 1], s[:, 3]) + s[:, 4] + m > y)
        b['near'] = s[near].tolist()
        d = self.settled
        b['discs'] = d[np.hypot(d[:, 0] - x, d[:, 1] - y) < d[:, 2] + m].tolist()

    def _walls(self, b, segs):
        r = b['r']
        for x1, y1, x2, y2, th in segs:
            dx, dy = x2 - x1, y2 - y1
            u = max(0.0, min(1.0, ((b['x'] - x1) * dx + (b['y'] - y1) * dy) / (dx * dx + dy * dy + 1e-9)))
            ex, ey = b['x'] - x1 - u * dx, b['y'] - y1 - u * dy
            d = math.sqrt(ex * ex + ey * ey)
            if 1e-6 < d < r + th:
                self._hit(b, ex / d, ey / d, r + th - d)

    def _disc(self, b, x, y, r):
        ex, ey = b['x'] - x, b['y'] - y
        d = math.sqrt(ex * ex + ey * ey)
        if 1e-6 < d < r + b['r']:
            self._hit(b, ex / d, ey / d, r + b['r'] - d)

    def _pair(self, p, q):
        dx, dy = q['x'] - p['x'], q['y'] - p['y']
        rr = p['r'] + q['r']
        if abs(dx) > rr or abs(dy) > rr:
            return
        d = math.hypot(dx, dy)
        if not 1e-6 < d < rr:
            return
        nx, ny, push = dx / d, dy / d, (rr - d) / 2
        p['x'] -= nx * push; p['y'] -= ny * push
        q['x'] += nx * push; q['y'] += ny * push
        vn = (q['vx'] - p['vx']) * nx + (q['vy'] - p['vy']) * ny
        if vn < 0:
            j = -(1 + (self.e if vn < -70 else 0)) * vn / 2
            p['vx'] -= j * nx; p['vy'] -= j * ny
            q['vx'] += j * nx; q['vy'] += j * ny


def topple(xs, w, h, first, push, t_end, dt=1 / 960):
    """Dominoes standing at pivot positions xs (bottom-right corners). Returns angle samples in degrees at FPS."""
    n = len(xs)
    th, om = np.zeros(n), np.zeros(n)
    om[first] = push
    stuck = [False] * n                 # resting on the next domino, or flat on the shelf

    def needed(i):
        """Smallest angle of domino i+1 that keeps it clear of domino i's leading corner."""
        px, py = xs[i] + h * math.sin(th[i]) - xs[i + 1], h * math.cos(th[i])
        if math.hypot(px, py) > math.hypot(h, w):
            return 0.0
        lo, hi = 0.0, math.pi / 2
        if -px >= w:
            return 0.0
        if py < w:
            return math.pi / 2 + 1
        for _ in range(24):
            m = (lo + hi) / 2
            if -px * math.cos(m) + py * math.sin(m) >= w:
                hi = m
            else:
                lo = m
        return hi

    out = []
    every = round(1 / (dt * FPS))
    for k in range(int(t_end / dt)):
        if k % every == 0:
            out.append(np.degrees(th).copy())
        for i in range(first, n):
            if (om[i] or th[i]) and not stuck[i]:
                old = th[i]
                om[i] += 1.5 * G / h * math.sin(max(th[i], 0.02)) * 0.55 * dt
                th[i] = min(th[i] + om[i] * dt, math.pi / 2)
                stuck[i] = th[i] >= math.pi / 2
                if i + 1 < n:
                    need = needed(i)
                    if need > math.pi / 2 or (stuck[i + 1] and need > th[i + 1] + 1e-4):
                        th[i], om[i], stuck[i] = old, 0.0, stuck[i + 1]
                    elif need > th[i + 1]:
                        om[i + 1] = max(om[i + 1], min((need - th[i + 1]) / dt, om[i]))
                        om[i] *= 0.985
                        th[i + 1] = need
    return np.array(out)
