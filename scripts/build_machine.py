"""Build the marble machine: one SVG per floor, stacked in the README so marbles seem to fall through all of them.

Every motion is simulated here first (scripts/physics.py) and then baked into CSS keyframes, because GitHub
does not run JavaScript in a README. Nothing is hand-animated.

  pip install numpy fonttools uharfbuzz
  python scripts/build_machine.py <fonts-dir>      # needs Dela.ttf (Dela Gothic One) and Familjen.ttf, both OFL
"""
import hashlib, io, itertools, json, math, os, random, re, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from physics import World, topple, FPS

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'assets', 'machine')
W, R, TH = 1000, 16, 7
BLUE, DEEP, WHITE, YEL, AMB, CORAL, RED, INK = '#2138CC', '#15248F', '#F3F5FF', '#FFD02B', '#F2A20C', '#FF7657', '#D8402A', '#0B1140'
LEFT, RIGHT = 70, 930      # where marbles cross from one floor to the next
BALLS = {'y': (YEL, AMB), 'c': (CORAL, RED), 's': (WHITE, '#B9C4F7')}

# ------------------------------------------------------------------ lettering (all text becomes outlines)

class Face:
    def __init__(self, path, wght=None):
        f = TTFont(path)
        if wght:
            f = instancer.instantiateVariableFont(f, {'wght': wght})
        buf = io.BytesIO(); f.save(buf)
        self.f, self.gs, self.order, self.upm = f, f.getGlyphSet(), f.getGlyphOrder(), f['head'].unitsPerEm
        self.hb = hb.Font(hb.Face(buf.getvalue()))

    def shape(self, s):
        b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(self.hb, b, {'kern': True, 'liga': False})
        x, out = 0, []
        for i, p in zip(b.glyph_infos, b.glyph_positions):
            out.append((self.order[i.codepoint], x + p.x_offset)); x += p.x_advance
        return out, x / self.upm

    def path(self, s, x, y, size, anchor='start'):
        gl, adv = self.shape(s)
        x -= {'start': 0, 'middle': .5, 'end': 1}[anchor] * adv * size
        k = size / self.upm
        pen = SVGPathPen(self.gs, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.'))
        for g, gx in gl:
            self.gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x + gx * k, y)))
        return pen.getCommands()

    def outline(self, s, x, y, size):
        """Letter outlines as short straight segments, for marbles to collide with."""
        k, segs = size / self.upm, []
        P = lambda p, gx: (x + (gx + p[0]) * k, y - p[1] * k)
        for g, gx in self.shape(s)[0]:
            rec = DecomposingRecordingPen(self.gs); self.gs[g].draw(rec)
            cur = start = None
            for op, a in rec.value:
                if op == 'moveTo':
                    cur = start = a[0]
                elif op == 'lineTo':
                    segs.append((*P(cur, gx), *P(a[0], gx), 0.5)); cur = a[0]
                elif op == 'closePath':
                    segs.append((*P(cur, gx), *P(start, gx), 0.5))
                elif op in ('qCurveTo', 'curveTo'):
                    if op == 'curveTo':
                        curves = [(cur, *a)]
                    else:
                        curves, c0 = [], cur
                        for i in range(len(a) - 1):
                            end = a[i + 1] if i == len(a) - 2 else ((a[i][0] + a[i + 1][0]) / 2, (a[i][1] + a[i + 1][1]) / 2)
                            curves.append((c0, a[i], end)); c0 = end
                    for c in curves:
                        prev = c[0]
                        for j in range(1, 6):
                            u, pts = j / 5, list(c)
                            while len(pts) > 1:
                                pts = [((1 - u) * p[0] + u * q[0], (1 - u) * p[1] + u * q[1]) for p, q in zip(pts, pts[1:])]
                            segs.append((*P(prev, gx), *P(pts[0], gx), 0.5)); prev = pts[0]
                    cur = a[-1]
        return [s for s in segs if math.hypot(s[0] - s[2], s[1] - s[3]) > .01]


FONT_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'fonts')
_faces = {}
def face(n):
    if n not in _faces:
        _faces[n] = Face(os.path.join(FONT_DIR, 'Dela.ttf')) if n == 'big' else Face(os.path.join(FONT_DIR, 'Familjen.ttf'), 600)
    return _faces[n]

# ------------------------------------------------------------------ scene

n1 = lambda v: f'{v:.1f}'.rstrip('0').rstrip('.') if '.' in f'{v:.1f}' else f'{v:.1f}'

def tween(frames, t):
    """CSS value at time t, interpolating every number in the string."""
    for (t0, a), (t1, b) in zip(frames, frames[1:]):
        if t0 <= t < t1:
            u, nb = (t - t0) / (t1 - t0), iter(re.findall(NUM, str(b)))
            return re.sub(NUM, lambda m: f'{float(m[0]) + u * (float(next(nb)) - float(m[0])):.2f}', str(a))
    return frames[-1][1]

MOTION = '/*motion*/'
NUM = r'-?\d+\.?\d*'

class Scene:
    def __init__(self, slug, H, T, alt, top=False, bottom=False, start=0.0, still=5.0):
        self.slug, self.H, self.T, self.alt, self.top, self.bottom = slug, H, T, alt, top, bottom
        self.start, self.still, self.base = start, still, []   # loop time at page load; loop time shown when motion is reduced
        self.css, self.back, self.mid, self.marbles, self.front, self.segs, self.k = [], [], [], [], [], [], 0

    # -- drawing
    def text(self, x, y, s, size, font='body', fill=WHITE, anchor='start', layer=None, max_w=None, extra=''):
        w = face(font).shape(s)[1] * size
        assert w <= (max_w or W - 100), f'{self.slug}: "{s}" is {w:.0f} wide'
        (self.back if layer is None else layer).append(f'<path fill="{fill}" {extra} d="{face(font).path(s, x, y, size, anchor)}"/>')
        return w

    def title(self, x, y, name, lines, size=84, body=40, lead=48, max_w=None):
        self.text(x - 4, y, name, size, 'big', max_w=max_w)
        for i, l in enumerate(lines):
            self.text(x, y + 28 + lead * (i + 1) - 14, l, body, max_w=max_w)

    def line(self, pts, layer=None, w=2 * TH, fill=WHITE, shadow=True):
        d = 'M' + 'L'.join(f'{n1(x)} {n1(y)}' for x, y in pts)
        st = f'fill="none" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"'
        if shadow:
            self.back.append(f'<path d="{d}" {st} stroke="{DEEP}" transform="translate(0 10)"/>')
        (self.mid if layer is None else layer).append(f'<path d="{d}" {st} stroke="{fill}"/>')

    def rail(self, *pts, draw=True):
        self.segs += [(*p, *q, TH) for p, q in zip(pts, pts[1:])]
        if draw:
            self.line(pts)

    def chute(self, x, y0, y1, left=True, right=True):
        for on, dx in ((left, -37), (right, 37)):
            if on:
                self.rail((x + dx, y0), (x + dx, y1))

    # -- animation
    def key(self, frames, prop, delay=0.0, ease='linear', T=None):
        """frames: [(seconds, css value)]"""
        T = T or self.T
        self.k += 1
        n = f'k{self.k}'
        frames = sorted(frames, key=lambda f: f[0])
        at = (self.still - delay) % T
        self.base.append(f'.{n}{{{prop}:{[v for t, v in frames if t <= at][-1] if ease == "step-end" else tween(frames, at)}}}')
        delay -= self.start
        body = ''.join(f'{min(100, t / T * 100):.2f}%{{{prop}:{v}}}' for t, v in frames)
        self.css.append(f'@keyframes {n}{{{body}}}.{n}{{animation:{n} {T:g}s {ease} {delay:.2f}s infinite}}')
        return n

    def steps(self, changes, start):
        """Opacity that switches at given times: changes = [(t, 0|1)], start = value at t=0"""
        return self.key([(0, start)] + changes + [(self.T, changes[-1][1])], 'opacity', ease='step-end')

    def marble(self, path, kind='y', t0=None, extra='', still=None):
        """Bake one simulated path into keyframes that loop every T seconds."""
        t0 = path[0][0] if t0 is None else t0
        life = path[-1][0] - t0
        assert life < self.T - .02, f'{self.slug}: marble lives {life:.1f}s, loop is {self.T}s'
        pts = simplify(path)
        val = lambda p: f'translate({n1(p[1])}px,{n1(p[2])}px) rotate({math.degrees(p[3]):.0f}deg)'
        fr = [(p[0] - t0, val(p)) for p in pts]
        fr.append((self.T, fr[-1][1]))
        c = self.key(fr, 'transform', delay=t0 - self.T if t0 > 0 else 0)
        s = path[int(len(path) * (still if still is not None else .5))]
        a, b = BALLS[kind]
        self.marbles.append(f'<g class="{c}" transform="translate({n1(s[1])} {n1(s[2])}) rotate({math.degrees(s[3]):.0f})">'
                            f'<circle r="{R}" fill="{a}"/><path d="M{-R} 0A{R} {R} 0 0 0 {R} 0Z" fill="{b}"/>{extra}</g>')

    def save(self):
        r = 28
        t, b = (r if self.top else 0), (r if self.bottom else 0)
        y0, y1 = (0 if self.top else -20), (self.H if self.bottom else self.H + 20)      # bleed past flat edges; 5 stacked layers hide the browser's soft edge where floors meet
        shape = f'M0 {y0 + t}Q0 {y0} {t} {y0}H{W - t}Q{W} {y0} {W} {y0 + t}V{y1 - b}Q{W} {y1} {W - b} {y1}H{b}Q0 {y1} 0 {y1 - b}Z'
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {self.H}" preserveAspectRatio="none" width="{W}" height="{self.H}" role="img" aria-label="{self.alt}">'
               f'<style>{"".join(self.base)}{MOTION}</style>'
               + (f'<clipPath id="c"><path d="{shape}"/></clipPath><g clip-path="url(#c)">' + f'<path d="{shape}" fill="{BLUE}"/>' * 5 if t or b else '<g>' + f'<path d="M0 {y0}H{W}V{y1}H0Z" fill="{BLUE}"/>' * 5)
               + ''.join(self.back + self.mid + self.marbles + self.front) + '</g></svg>')
        os.makedirs(OUT, exist_ok=True)
        still = svg.replace(MOTION, '')
        svg = svg.replace(MOTION, f'@media (prefers-reduced-motion:no-preference){{{"".join(self.css)}}}')
        for name, data in ((self.slug, svg), (self.slug + '-still', still)):
            with open(os.path.join(OUT, name + '.svg'), 'w', encoding='utf8', newline='\n') as f:
                f.write(data)
        return f'{self.slug:14} {len(svg) / 1024:6.0f} KB  loop {self.T:g}s'


def simplify(path, tol=1.1, tol_a=.12):
    """Keep only the samples needed to replay the path within tol pixels."""
    a = np.array(path)
    keep, i = [0], 0
    while i < len(a) - 1:
        step, best = 1, i + 1
        while i + step < len(a):
            j = i + step
            u = (a[i:j + 1, 0] - a[i, 0]) / (a[j, 0] - a[i, 0] + 1e-9)
            err = np.abs(a[i:j + 1, 1:3] - (a[i, 1:3] + u[:, None] * (a[j, 1:3] - a[i, 1:3]))).max()
            erra = np.abs(a[i:j + 1, 3] - (a[i, 3] + u * (a[j, 3] - a[i, 3]))).max()
            if err > tol or erra > tol_a:
                break
            best, step = j, step + max(1, step // 3)
        keep.append(best); i = best
    return a[keep]


def stream(x, n, every, t0=0.0, **kw):
    rnd = random.Random(7)
    return [dict(t=round(t0 + i * every, 3), x=x + rnd.uniform(-9, 9), y=-R - 4, vy=420, r=R, **kw) for i in range(n)]


def spring(times, targets, t_end, k=60, c=7, x0=0.0):
    """Damped spring chasing a target that changes at given times."""
    x, v, out, dt = x0, 0.0, [], 1 / 240
    for i in range(int(t_end / dt)):
        t = i * dt
        g = x0
        for tt, val in zip(times, targets):
            if t >= tt:
                g = val
        v += (k * (g - x) - c * v) * dt; x += v * dt
        if i % 8 == 0:
            out.append((t, x))
    return out

def thin(samples, tol):
    a = simplify([(t, x, 0, 0) for t, x in samples], tol)
    return [(p[0], p[1]) for p in a]

# ------------------------------------------------------------------ floors

def hero():
    s = Scene('00-name', 840, 14, 'Chandan Kumar, security and AI engineer. Marbles pour over the letters of the name and roll into a machine. I build systems that check whether an input can be trusted, and show why.', top=True)
    f = face('big')
    letters, ramps = [], []
    cap = max(-g[1] for g in f.outline('H', 0, 0, 1))
    for word, x, y, wide, deg in (('CHANDAN', 50, 176, 800, 5.5), ('KUMAR', 325, 484, 640, -5.5)):   # the name is the first two ramps
        size = wide / f.shape(word)[1]
        ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        turn = lambda px, py: (x + px * ca - py * sa, y + px * sa + py * ca)
        letters += [(*turn(g[0], g[1]), *turn(g[2], g[3]), .5) for g in f.outline(word, 0, 0, size)]
        ramps.append((*turn(size * .3 if deg > 0 else 4, -cap * size), *turn(wide + (-6 if deg > 0 else 26), -cap * size), 1))      # KUMAR's ramp reaches the wall
        d = f.path(word, 0, 0, size)
        s.back.append(f'<path d="{d}" fill="{DEEP}" transform="translate({x} {y + 12}) rotate({deg})"/>')
        s.mid.append(f'<path d="{d}" fill="{WHITE}" transform="translate({x} {y}) rotate({deg})"/>')
    s.rail((26, 440), (26, 520), (893, 596)); s.rail((893, 596), (893, 840)); s.rail((976, 250), (976, 600), (967, 640), (967, 840))
    s.text(60, 684, 'Security and AI engineer', 50, 'big', YEL, max_w=800)
    s.text(60, 742, 'I build systems that check whether an', 42, max_w=800)
    s.text(60, 790, 'input can be trusted, and show why.', 42, max_w=800)
    segs = s.segs + letters + [(-8, -200, -8, 520, 8), (1008, -200, 1008, 520, 8)]
    rnd = random.Random(11)
    # pour marbles over the bare letters; the ones that settle in a gap below the cap line stay there for good
    pour = [dict(t=i * .05, x=60 + (i * 137) % 760, y=-20 - (i % 3) * 40, vy=200, r=R) for i in range(60)]
    pour += [dict(t=3 + i * .05, x=350 + (i * 89) % 600, y=300, vy=100, r=R) for i in range(40)]
    rest = []
    for b in World(segs, s.H).run(pour, 9):
        for x1, y1, x2, y2, _ in ramps:
            above = ((b['x'] - x1) * (y2 - y1) - (b['y'] - y1) * (x2 - x1)) / math.hypot(x2 - x1, y2 - y1)   # > 0 above the cap line
            if not b['done'] and x1 < b['x'] < x2 and -110 < above < -R + 5:
                rest.append((b['x'], b['y'], R))
    # with the gaps filled, the tops of the letters work as a ramp
    flow = [dict(t=i * .7, x=rnd.uniform(130, 210), y=-20, vy=200, vx=rnd.uniform(40, 90), r=R) for i in range(20)]
    balls = World(s.segs + ramps + [(-8, -200, -8, 520, 8)], s.H).run(flow, 27.5)
    limit = s.T - .1
    bad = [(round(b['x']), round(b['y']), b['done'], round(b['path'][-1][0] - b['t'], 1)) for b in balls if not b['done'] or b['path'][-1][0] - b['t'] >= limit]
    assert not bad, f'marbles stuck on the name: {bad} ramps {ramps}'
    for g in letters:
        assert 20 < min(g[0], g[2]) and max(g[0], g[2]) < W - 20, 'name runs off the edge'
    print(f'   name: {len(rest)} marbles settled in the gaps, slowest run {max(b["path"][-1][0] - b["t"] for b in balls):.1f}s')
    for x, y, _ in rest:
        s.mid.append(f'<g transform="translate({n1(x)} {n1(y)}) rotate({rnd.randrange(360)})"><circle r="{R}" fill="{YEL}"/><path d="M{-R} 0A{R} {R} 0 0 0 {R} 0Z" fill="{AMB}"/></g>')
    for b in balls:
        if b['done'] and b['path'][-1][0] - b['t'] <= limit:
            s.marble(b['path'], still=rnd.uniform(.05, .95))
    return s.save()


def tunnelscope():
    s = Scene('01-tunnelscope', 880, 23, start=6, still=18, alt='TunnelScope grades VPN tunnels from A to F without decrypting a packet. Eleven sealed marbles, one per demo tunnel, sort themselves into bins: four A, one B, three C, no D, two E, one F.')
    s.title(60, 118, 'TunnelScope', ['Grades VPN tunnels from A to F', 'without decrypting a packet.'], max_w=800)
    grades = 'AABCEFCEACA'                 # expectedGrade of scenarios S01 to S11 in the repo
    top, bot = [(893, -10), (893, 262), (112, 352)], [(967, -10), (967, 330), (120, 428)]
    s.rail(*top); s.rail(*bot)
    s.rail((26, 330), (26, 470))
    s.front.append(f'<path d="M900 269V262H960V324L122 420L114 360Z" fill="{INK}" opacity=".72"/>')
    ry = lambda x: 478 + .07 * (x - 26)
    bw, x0 = 146, 62
    doors, prev = [], 26
    for i in range(6):
        c = x0 + bw * (i + .5)
        doors.append((c - 44, ry(c - 44), c + 44, ry(c + 44)))
        s.rail((prev, ry(prev)), (c - 58, ry(c - 58))); prev = c + 58
    s.rail((prev, ry(prev)), (x0 + 6 * bw, ry(x0 + 6 * bw)), (x0 + 6 * bw, 470))
    floor = 720
    for i in range(7):
        x = x0 + bw * i
        s.rail((x, 590), (x, floor))
    for i, g in enumerate('ABCDEF'):
        s.text(x0 + bw * (i + .5), 678, g, 96, 'big', '#5468E6', 'middle')
    s.rail((974, 740), (974, 768)); s.rail((974, 768), (107, 838), (107, 890)); s.rail((33, 740), (33, 890))
    drain, log = 18.3, [[] for _ in range(6)]
    def gate(t, live):
        out = []
        for i, d in enumerate(doors):
            opened = any(b['g'] == i and d[0] + 24 < b['x'] < d[2] + 14 and d[1] - 60 < b['y'] < d[1] + 60 for b in live)
            if not log[i] or log[i][-1][1] != opened:
                log[i].append((t, opened))
            if not opened:
                out.append((*d, TH))
        if t < drain:
            out.append((x0, floor, x0 + 6 * bw, floor, TH))
        return out
    sp = stream(RIGHT, 11, .95)
    for b, g in zip(sp, grades):
        b['g'] = 'ABCDEF'.index(g)
    balls = World(s.segs, s.H).run(sp, 26, gate)
    got = [0] * 6
    for b in balls:
        at = next((p for p in b['path'] if p[2] > 640), None)
        got[int((at[1] - x0) // bw)] += 1
        c = s.key([(0, 1), (at[0] - b['t'] - .12, 0), (s.T, 0)], 'opacity', delay=b['t'] - s.T if b['t'] else 0, ease='step-end')
        s.marble(b['path'], 'c' if b['g'] > 3 else 'y', still=.62,
                 extra=f'<g class="{c}" opacity="0"><circle r="{R}" fill="{WHITE}"/><path d="M{-R} 0A{R} {R} 0 0 0 {R} 0Z" fill="#B9C4F7"/></g>')
    assert got == [grades.count(g) for g in 'ABCDEF'], got
    for i, d in enumerate(doors):
        ang, fr = 0, [(0, 'rotate(0deg)')]
        for t, o in log[i]:
            if t == 0: continue
            fr += [(t, f'rotate({0 if o else 78}deg)'), (t + .09, f'rotate({78 if o else 0}deg)')]
        fr.append((s.T, 'rotate(0deg)'))
        c = s.key(fr, 'transform')
        s.mid.append(f'<g transform="translate({n1(d[0])} {n1(d[1])})"><g class="{c}"><path d="M0 0L{n1(d[2] - d[0])} {n1(d[3] - d[1])}" stroke="{YEL}" stroke-width="14" stroke-linecap="round"/></g></g>')
    c = s.key([(0, 'scaleX(1)'), (drain - .05, 'scaleX(1)'), (drain + .1, 'scaleX(.02)'), (drain + 1.2, 'scaleX(.02)'), (drain + 1.5, 'scaleX(1)'), (s.T, 'scaleX(1)')], 'transform')
    for i in range(6):
        s.mid.append(f'<g transform="translate({x0 + bw * i} {floor})"><path class="{c}" d="M0 0H{bw}" stroke="{YEL}" stroke-width="14" stroke-linecap="round"/></g>')
    return s.save()


def aura():
    s = Scene('02-aura-cv', 850, 13, start=1.2, still=7, alt='AURA-CV logs every check in a hash chain. A tampered marble knocks one record over and every record after it falls, because each SHA-256 hash includes the one before.')
    recs = ['dataset accepted', 'labels accepted', 'model accepted', 'weights signed', 'batch reviewed', 'inference logged']
    def chain(rs):
        prev, out = '0' * 64, []
        for r in rs:
            prev = hashlib.sha256(json.dumps({'prev': prev, 'record': r}, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            out.append(prev[:4])
        return out
    good = chain(recs)
    bad = chain([r if i != 2 else 'model swapped' for i, r in enumerate(recs)])
    xs, dw, dh, shelf = [172 + 100 * i for i in range(6)], 52, 160, 420
    s.rail((33, -10), (33, 74)); s.rail((107, -10), (107, 40))
    door = (222, 286)
    ry = lambda x: 92 + .085 * (x - 33)
    s.rail((33, 74), (33, ry(33)), (door[0] - 12, ry(door[0] - 12))); s.rail((door[1] + 12, ry(door[1] + 12)), (893, ry(893)), (893, 860)); s.rail((967, 120), (967, 860))
    hole = (266, 326)
    s.rail((60, shelf), (hole[0], shelf)); s.rail((hole[1] + 3, shelf), (893, shelf))
    box = (222, 500, 372, 590)
    s.rail((box[0], box[1]), (box[0], box[3]), (box[2], box[3]), (box[2], box[1]))
    s.text(box[2] + 34, 562, 'quarantined', 40, fill=CORAL)
    s.title(60, 700, 'AURA-CV', ['Logs every AI model check in a hash chain,', 'so one edited record breaks all that follow.'], max_w=812)
    state = {'hit': None, 'door': [], 'land': None}
    first = 2
    def gate(t, live):
        out, bad_b = [], next((b for b in live if b['kind'] == 'c'), None)
        opened = bool(bad_b and door[0] - 14 < bad_b['x'] < door[1] + 60 and bad_b['y'] < ry(door[1]) + 50)
        if not state['door'] or state['door'][-1][1] != opened:
            state['door'].append((t, opened))
        if not opened:
            out.append((door[0], ry(door[0]), door[1], ry(door[1]), TH))
        if bad_b and state['hit'] is None and bad_b['y'] > shelf - dh - 40 and abs(bad_b['x'] - (xs[first] - dw)) < R + 12:
            state['hit'] = t; bad_b['vx'] = -40; bad_b['vy'] = -170
        for i, x in enumerate(xs):
            if state['hit'] is None or i < first:
                out += [(x - dw, shelf - dh, x - dw, shelf, .5), (x, shelf - dh, x, shelf, .5), (x - dw, shelf - dh, x, shelf - dh, .5)]
        return out
    sp = stream(LEFT, 12, .95, kind='y')
    sp[1]['kind'] = 'c'; sp[1]['x'] = LEFT
    balls = World(s.segs, s.H).run(sp, 24, gate)
    hit = state['hit']; assert hit, 'tampered marble missed'
    end = s.T - 1.9
    for b in balls:
        if b['kind'] == 'c':
            p = [q for q in b['path'] if q[0] <= end]
            assert box[0] < p[-1][1] < box[2] and p[-1][2] > box[1], p[-1]
            c = s.key([(0, 1), (end - .3 - b['t'], 1), (end - b['t'], 0), (s.T, 0)], 'opacity', delay=b['t'] - s.T)
            s.marbles.append(f'<g class="{c}">'); s.marble(p, 'c', still=.99); s.marbles.append('</g>')
        else:
            s.marble(b['path'], still=.45)
    d = door
    fr = [(0, 'rotate(0deg)')]
    for t, o in state['door'][1:]:
        fr += [(t, f'rotate({0 if o else 75}deg)'), (t + .1, f'rotate({75 if o else 0}deg)')]
    c = s.key(fr + [(s.T, 'rotate(0deg)')], 'transform')
    s.mid.append(f'<g transform="translate({d[0]} {n1(ry(d[0]))})"><path class="{c}" d="M0 0L{d[1] - d[0]} {n1(ry(d[1]) - ry(d[0]))}" stroke="{YEL}" stroke-width="14" stroke-linecap="round"/></g>')
    ang = topple(xs, dw, dh, first, 1.1, 4)
    for i, x in enumerate(xs):
        a = ang[:, i]
        body = lambda fill, h, ink: (f'<rect x="{-dw}" y="{-dh}" width="{dw}" height="{dh}" rx="10" fill="{fill}"/>'
                                     f'<path transform="translate({-dw / 2 + 14} {-dh / 2}) rotate(-90)" fill="{ink}" d="{face("big").path(h, 0, 0, 40, "middle")}"/>')
        if i < first:
            s.mid.append(f'<g transform="translate({x} {shelf - TH})">{body(WHITE, good[i], INK)}</g>'); continue
        smp = [(hit + k / FPS, v) for k, v in enumerate(a)]
        fall = [(t, f'rotate({v:.1f}deg)') for t, v in thin(smp, .5)]
        last, up = a[-1], end + .1 * (5 - i)
        fr = [(0, 'rotate(0deg)')] + fall + [(up, f'rotate({last:.1f}deg)'), (up + .35, f'rotate({last * .3:.1f}deg)'), (up + .55, 'rotate(-3deg)'), (up + .7, 'rotate(0deg)'), (s.T, 'rotate(0deg)')]
        turn = hit + next((k for k, v in enumerate(a) if v > 14), 0) / FPS
        c, o = s.key(fr, 'transform'), s.steps([(turn, 1), (up + .4, 0)], 0)
        s.mid.append(f'<g transform="translate({x} {shelf - TH})"><g class="{c}">{body(WHITE, good[i], INK)}<g class="{o}" opacity="0">{body(CORAL, bad[i], INK)}</g></g></g>')
    return s.save()


def forex():
    s = Scene('03-arbitrage', 860, 14, start=0, still=10.2, alt='Arbitrage Detector. Bellman-Ford relaxes exchange rates between five currencies until a profitable loop lights up, then a marble laps the loop and grows with every lap.')
    codes, price = ['USD', 'EUR', 'GBP', 'INR', 'JPY'], [1.0, 1.08, 1.27, .012, .0067]   # base prices from the repo
    rnd = random.Random(5)
    rate = {(i, j): price[i] / price[j] * (1 - .0010) * (1 + rnd.uniform(-.0004, .0004)) for i in range(5) for j in range(5) if i != j}
    rate[(3, 4)] *= 1.012; rate[(4, 3)] /= 1.012        # one stale INR/JPY quote, as the project's simulator injects
    dist, pred, events = [0.0] * 5, [None] * 5, []
    for _ in range(5):
        last = None
        for (i, j), r in rate.items():
            if dist[i] - math.log(r) < dist[j] - 1e-12:
                dist[j], pred[j], last = dist[i] - math.log(r), i, j
                events.append((i, j))
    assert last is not None
    v = last
    for _ in range(5): v = pred[v]
    cyc, u = [v], pred[v]
    while u != v: cyc.append(u); u = pred[u]
    cyc = cyc[::-1]; cyc.append(cyc[0])
    gain = math.prod(rate[(a, b)] for a, b in zip(cyc, cyc[1:]))
    assert gain > 1
    cx, cy, rad = 622, 366, 208
    P = [(cx + rad * math.cos(math.radians(-90 + 72 * i)) * .96, cy + rad * math.sin(math.radians(-90 + 72 * i))) for i in range(5)]
    for i, j in itertools.combinations(range(5), 2):
        s.back.append(f'<path d="M{n1(P[i][0])} {n1(P[i][1])}L{n1(P[j][0])} {n1(P[j][1])}" stroke="#4359E0" stroke-width="6"/>')
    t0, span = .5, 4.2
    step = span / len(events)
    for i, j in dict.fromkeys(events):
        on = [t0 + k * step for k, e in enumerate(events) if e == (i, j)]
        fr = [(0, 0)]
        for t in on: fr += [(t - .01, 0), (t, 1), (t + .3, 0)]
        c = s.key(sorted(set(fr)) + [(s.T, 0)], 'opacity')
        s.back.append(f'<path class="{c}" opacity="0" d="M{n1(P[i][0])} {n1(P[i][1])}L{n1(P[j][0])} {n1(P[j][1])}" stroke="{WHITE}" stroke-width="10"/>')
    found, lap, laps = t0 + span + .4, 2.3, 3
    stop = found + .5 + lap * laps
    c = s.steps([(found, 1), (stop + .9, 0)], 0)
    s.back.append(f'<path class="{c}" d="M{"L".join(f"{n1(P[k][0])} {n1(P[k][1])}" for k in cyc[:-1])}Z" fill="none" stroke="{YEL}" stroke-width="16" stroke-linejoin="round"/>')
    L = [math.dist(P[a], P[b]) for a, b in zip(cyc, cyc[1:])]
    fr, t = [(0, f'translate({n1(P[cyc[0]][0])}px,{n1(P[cyc[0]][1])}px) scale(0)'), (found, f'translate({n1(P[cyc[0]][0])}px,{n1(P[cyc[0]][1])}px) scale(0)')], found + .5
    for q in range(laps):
        for m, (a, b) in enumerate(zip(cyc, cyc[1:])):
            z = 1 + .75 * (q + m / len(L)) / laps
            fr.append((t, f'translate({n1(P[a][0])}px,{n1(P[a][1])}px) scale({z:.2f})'))
            t += lap * L[m] / sum(L)
    end = P[cyc[0]]
    fr += [(t, f'translate({n1(end[0])}px,{n1(end[1])}px) scale(1.75)'), (t + .8, f'translate({n1(end[0])}px,{n1(end[1])}px) scale(1.75)'), (t + .9, f'translate({n1(end[0])}px,{n1(end[1])}px) scale(0)'), (s.T, f'translate({n1(end[0])}px,{n1(end[1])}px) scale(0)')]
    c = s.key(fr, 'transform')
    for k, (x, y) in enumerate(P):
        s.mid.append(f'<circle cx="{n1(x)}" cy="{n1(y + 9)}" r="54" fill="{DEEP}"/><circle cx="{n1(x)}" cy="{n1(y)}" r="54" fill="{WHITE}"/>')
        s.text(x, y + 13, codes[k], 34, 'big', INK, 'middle', s.mid)
    s.back.append(f'<g class="{c}"><circle r="20" fill="{YEL}" stroke="{INK}" stroke-width="5"/></g>')      # passes behind the stations
    s.text(56, 118, 'Arbitrage', 62, 'big'); s.text(56, 186, 'Detector', 62, 'big')
    for i, l in enumerate(['Bellman-Ford', 'finds the loop of', 'currencies that', 'pays you back', 'extra.']):
        s.text(60, 250 + 46 * i, l, 38, max_w=330)
    vals = [100 * gain ** q for q in range(laps + 1)]
    times = [found] + [found + .5 + lap * (q + 1) for q in range(laps)]
    s.text(60, 520, 'after each lap', 34, fill='#C5CDFB')
    c = s.steps([(found, 0), (stop + .9, 1)], 1)
    s.back.append(f'<path class="{c}" opacity="0" fill="#C5CDFB" d="{face("big").path("100.00", 56, 592, 66)}"/>')
    for q, vv in enumerate(vals):
        off = times[q + 1] if q < laps else stop + .9
        c = s.steps([(times[q], 1), (off, 0)], 0)
        s.back.append(f'<path class="{c}" opacity="{1 if q == laps else 0}" fill="{YEL}" d="{face("big").path(f"{vv:.2f}", 56, 592, 66)}"/>')
    s.rail((893, -10), (893, 668), (107, 742), (107, 870)); s.rail((967, -10), (967, 738), (107 + 74, 812)); s.rail((33, 690), (33, 870))
    s.segs.append((181, 812, 107, 818, 1))
    s.segs = [g for g in s.segs if g[:4] != (107, 742, 107, 870)]
    for b in World(s.segs, s.H).run(stream(RIGHT, 15, .93), 26):
        s.marble(b['path'], still=.6)
    print('   loop', ' > '.join(codes[k] for k in cyc), f'x{gain:.4f}', len(events), 'relaxations')
    return s.save()


def nutrisense():
    s = Scene('04-nutrisense', 880, 14, start=0.8, still=10.6, alt='NutriSense AI finds nutrient gaps and picks Indian foods to help close them. Five tubes fill toward the daily target as each food is added.')
    foods = json.load(open(os.path.join(HERE, 'foods.json'), encoding='utf8'))
    need = {'iron': 29, 'b12': 2.5, 'calcium': 1000, 'fiber': 27, 'protein': 55}   # RDA rules from src/engine/nutrition.js
    label = {'iron': 'Iron', 'b12': 'B12', 'calcium': 'Calcium', 'fiber': 'Fiber', 'protein': 'Protein'}
    by = {f['id']: f for f in foods}
    have = {k: sum(by[i][k] for i in ('poha', 'idli', 'sambar', 'masala_dosa')) for k in need}
    level, picks = [{k: have[k] / need[k] for k in need}], []
    pool = [f for f in foods if f['indian'] and f['diet'] in ('veg', 'vegan') and f['kcal'] <= 420 and len(f['name']) < 22]
    for _ in range(4):                                             # greedy: whichever food closes the most gap
        now = level[-1]
        best = max((f for f in pool if f not in picks), key=lambda f: sum(min(max(0, 1 - now[k]), f[k] / need[k]) for k in need))
        picks.append(best); level.append({k: now[k] + best[k] / need[k] for k in need})
    print('   picks', [p['name'] for p in picks], {k: round(v, 2) for k, v in level[-1].items()})
    s.rail((33, -10), (33, 90), (893, 168), (893, 890)); s.rail((107, -10), (107, 30)); s.rail((967, 120), (967, 890))
    s.title(60, 280, 'NutriSense AI', ['Spots nutrient gaps in your meals and', 'picks Indian food to help close them.'], size=76, max_w=800)
    x0, full, y0, dy, hh = 232, 560, 440, 66, 44
    times = [1.2 + 2.4 * i for i in range(4)]
    for r, k in enumerate(need):
        y = y0 + r * dy
        s.text(60, y + 34, label[k], 38)
        s.back.append(f'<rect x="{x0}" y="{y}" width="{full + 80}" height="{hh}" rx="10" fill="{DEEP}"/>')
        lv = [min(l[k], 1.13) for l in level]
        sm = spring(times + [12.4], lv[1:] + [lv[0]], s.T, x0=lv[0])
        c = s.key([(t, f'scaleX({max(v, .01):.3f})') for t, v in thin([(t, v * 300) for t, v in sm], .8) for v in [v / 300]] + [(s.T, f'scaleX({lv[0]:.3f})')], 'transform')
        s.back.append(f'<clipPath id="t{r}"><rect x="{x0}" y="{y}" width="{full + 80}" height="{hh}" rx="10"/></clipPath><g clip-path="url(#t{r})"><g transform="translate({x0} {y})"><rect class="{c}" width="{full}" height="{hh}" fill="{YEL}" transform="scale({lv[-1]:.3f} 1)"/></g></g>')
    s.back.append(f'<path d="M{x0 + full} {y0 - 14}V{y0 + 4 * dy + hh + 14}" stroke="{WHITE}" stroke-width="6" stroke-dasharray="2 14" stroke-linecap="round"/>')
    for i, p in enumerate(picks):
        t = times[i] - .45
        y1 = 838
        fr = [(0, 'translateY(-60px)'), (t, 'translateY(-60px)'), (t + .12, 'translateY(-36px)'), (t + .3, 'translateY(0px)'), (t + .4, 'translateY(-9px)'), (t + .5, 'translateY(0px)'), (s.T, 'translateY(0px)')]
        c, o = s.key(fr, 'transform'), s.steps([(t, 1), (times[i] + 1.9 if i < 3 else 12.4, 0)], 0)
        s.front.append(f'<g class="{o}" opacity="{int(i == 3)}"><g class="{c}"><path fill="{YEL}" d="{face("big").path("+ " + p["name"], 56, y1, 44)}"/></g></g>')
        assert face('big').shape('+ ' + p['name'])[1] * 44 < 800, p['name']
    for b in World(s.segs, s.H).run(stream(LEFT, 15, .93), 26):
        s.marble(b['path'], still=.4)
    return s.save()


def credit():
    s = Scene('05-creditclarity', 900, 14, start=0.6, still=11, alt='CreditClarity shows why a credit score moves. Features drop onto a balance scale: production costs, competition and sentiment on one side, deliveries and energy growth on the other. It settles level, so the score is stable.')
    s.rail((967, -10), (967, 90), (107, 168), (107, 910)); s.rail((893, -10), (893, 30)); s.rail((33, 120), (33, 910))
    px, py, L, hang = 545, 292, 235, 262
    drops = [(+1, 'Deliveries', .4), (-1, 'Costs', .3), (-1, 'Competition', .2), (+1, 'Energy growth', .2), (-1, 'Sentiment', .1)]   # demo issuer in src/lib/mock-data.ts
    times = [.8 + 1.7 * i for i in range(5)]
    reset = 12.2
    th = w = 0.0
    ang, dt = [], 1 / 480
    for i in range(int(s.T / dt)):
        t = i * dt
        tq = sum(sd * v for (sd, _, v), tt in zip(drops, times) if tt + .28 <= t < reset)
        w += (20 * tq * math.cos(th) - 34 * math.sin(th) - 2.6 * w) * dt; th += w * dt
        if i % 8 == 0: ang.append((t, th))
    s.line([(px, py), (px, 640)]); s.line([(px - 110, 646), (px + 110, 646)])
    c = s.key([(t, f'rotate({v / 100:.2f}deg)') for t, v in thin([(t, math.degrees(v) * 100) for t, v in ang], 25)] + [(s.T, 'rotate(0deg)')], 'transform')
    s.mid.append(f'<g transform="translate({px} {py})"><g class="{c}"><path d="M{-L} 0H{L}" stroke="{WHITE}" stroke-width="18" stroke-linecap="round"/><path d="M0 0V-62" stroke="{YEL}" stroke-width="12" stroke-linecap="round"/></g><circle r="20" fill="{YEL}"/></g>')
    for side in (-1, 1):
        pan = [(t, side * L * math.sin(v)) for t, v in ang]
        c = s.key([(t, f'translateY({n1(v)}px)') for t, v in thin(pan, .8)] + [(s.T, 'translateY(0px)')], 'transform')
        bw = 290
        x = px + side * L
        g = [f'<path d="M0 0L{-bw / 2 + 12} {hang}M0 0L{bw / 2 - 12} {hang}" stroke="#8D9BF2" stroke-width="5"/>']
        y = hang - 7
        for (sd, name, v), t in zip(drops, times):
            if sd != side: continue
            h = 34 + 100 * v
            y -= h
            fall = [(t + .28 * (q / 6), y - 185 * (1 - (q / 6) ** 2)) for q in range(7)]
            fr = [(0, f'translateY({n1(y - 185)}px)')] + [(a, f'translateY({n1(b)}px)') for a, b in fall] + [(reset, f'translateY({n1(y)}px)'), (reset + .01, f'translateY({n1(y)}px)'), (s.T, f'translateY({n1(y)}px)')]
            k, o = s.key(fr, 'transform'), s.key([(0, 0), (t, 0), (t + .1, 1), (reset, 1), (reset + .3, 0), (s.T, 0)], 'opacity')
            g.append(f'<g class="{o}"><g class="{k}" transform="translate(0 {n1(y)})"><rect x="{-bw / 2 + 14}" y="3" width="{bw - 28}" height="{n1(h - 6)}" rx="10" fill="{YEL if sd > 0 else CORAL}"/>'
                     f'<path fill="{INK}" d="{face("body").path(name, 0, h / 2 + 12, 36, "middle")}"/></g></g>')
        g.append(f'<path d="M{-bw / 2} {hang}H{bw / 2}" stroke="{WHITE}" stroke-width="14" stroke-linecap="round"/>')
        s.mid.append(f'<g transform="translate({x} {py})"><g class="{c}">{"".join(g)}</g></g>')
    s.title(160, 758, 'CreditClarity', ['Credit scores that show every reason', 'they went up or down.'], max_w=800)
    for b in World(s.segs, s.H).run(stream(RIGHT, 15, .93), 26):
        s.marble(b['path'], still=.4)
    return s.save()


def elysian():
    s = Scene('06-elysian', 800, 14, start=3, still=8.6, alt='Elysian Charity holds donations in a smart contract. Marbles pile up in a glass vault and are released only when the receiving NGO has been verified.')
    s.rail((33, -10), (33, 84), (560, 140)); s.rail((107, -10), (107, 30))
    vx0, vx1, vy0, vy1, gx = 600, 940, 190, 440, 770
    g = 40
    s.rail((vx0, vy0), (vx0, vy1), (gx - g, vy1 + 66)); s.rail((vx1, 90), (vx1, vy1), (gx + g, vy1 + 66))
    s.back.append(f'<path d="M{vx0} {vy0}V{vy1}L{gx - g} {vy1 + 66}H{gx + g}L{vx1} {vy1}V{vy0}Z" fill="{DEEP}"/>')
    s.title(60, 270, 'Elysian', ['Donations wait in a', 'smart contract until', 'the NGO is verified.'], size=92, max_w=520)
    opened = 9.6
    s.rail((gx - 90, 640), (893, 690), (893, 810)); s.rail((967, 560), (967, 810)); s.rail((gx - 90, 640), (gx - 90, 590))
    def gate(t, live):
        return [] if t >= opened else [(gx - g, vy1 + 66, gx + g, vy1 + 66, TH)]
    sp = stream(LEFT, 15, .48)
    balls = World(s.segs, s.H).run(sp, 24, gate)
    assert all(b['done'] for b in balls)
    c = s.key([(0, 'translateX(0px)'), (opened - .08, 'translateX(0px)'), (opened + .05, 'translateX(92px)'), (12.9, 'translateX(92px)'), (13.2, 'translateX(0px)'), (s.T, 'translateX(0px)')], 'transform')
    s.mid.append(f'<path class="{c}" d="M{gx - g} {vy1 + 66}H{gx + g}" stroke="{YEL}" stroke-width="16" stroke-linecap="round"/>')
    for txt, fill, ink, st in (('not verified', CORAL, INK, [(opened - .5, 0), (13.1, 1)]), ('NGO verified', YEL, INK, [(opened - .5, 1), (13.1, 0)])):
        c = s.steps(st, 1 - st[0][1])
        s.mid.append(f'<g class="{c}" opacity="{st[0][1]}"><rect x="56" y="560" width="400" height="92" rx="10" fill="{fill}"/><path fill="{ink}" d="{face("big").path(txt, 256, 622, 44, "middle")}"/></g>')
    for b in balls:
        s.marble(b['path'], still=.5)
    return s.save()


def toolbox():
    s = Scene('07-toolbox', 860, 14, 'Tools I build with: Python, TypeScript, React, Next.js, FastAPI, Java, Solidity, Flutter, Three.js and Docker. Marbles bounce down across them and out of the machine.', bottom=True)
    s.title(60, 118, 'Built with', [], max_w=800)
    rows = [(225, [('TypeScript', 235, 5), ('Python', 700, 7)]), (355, [('React', 160, 7), ('Next.js', 480, -6), ('Java', 820, -8)]),
            (485, [('FastAPI', 300, 6), ('Solidity', 715, -5)]), (615, [('Flutter', 175, 7), ('Three.js', 500, 5), ('Docker', 825, -7)])]
    s.rail((967, -10), (967, 60), (930, 130), (850, 160)); s.rail((893, -10), (893, 50))
    size, hh = 46, 74
    for y, row in rows:
        for name, x, deg in row:
            w = face('big').shape(name)[1] * size + 44
            a = math.radians(deg)
            r = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
            c = [r(-w / 2, -hh / 2), r(w / 2, -hh / 2), r(w / 2, hh / 2), r(-w / 2, hh / 2)]
            s.segs += [(*p, *q, 1) for p, q in zip(c, c[1:] + c[:1])]
            shape = f'<rect x="{n1(-w / 2)}" y="{-hh / 2}" width="{n1(w)}" height="{hh}" rx="10"'
            s.back.append(f'<g transform="translate({x} {y + 11}) rotate({deg})">{shape} fill="{DEEP}"/></g>')
            s.mid.append(f'<g transform="translate({x} {y}) rotate({deg})">{shape} fill="{WHITE}"/><path fill="{INK}" d="{face("big").path(name, 0, 16, size, "middle")}"/></g>')
    s.rail((26, 690), (26, 720), (440, 780)); s.rail((974, 690), (974, 720), (560, 780))
    s.segs += [(-8, 0, -8, 900, 8), (1008, 0, 1008, 900, 8)]
    s.back.append(f'<path d="M440 780H560V870H440Z" fill="{INK}"/>')
    rnd = random.Random(3)
    sp = stream(RIGHT, 17, .82)
    for b in sp: b['vx'] = rnd.uniform(-60, 60)
    for _ in range(12):
        balls = World(s.segs, s.H).run(sp, 28)
        late = [b for b in balls if not b['done'] or b['path'][-1][0] - b['t'] > 13.5]
        if not late: break
        for b in late:
            sp[b['id']]['vx'] = rnd.uniform(-90, 90); sp[b['id']]['x'] = RIGHT + rnd.uniform(-14, 14)
    print('   toolbox retries left', len(late))
    for b in balls:
        if b not in late: s.marble(b['path'], still=rnd.uniform(.2, .9))
    return s.save()


FLOORS = [hero, tunnelscope, aura, forex, nutrisense, credit, elysian, toolbox]

if __name__ == '__main__':
    only = sys.argv[2].split(',') if len(sys.argv) > 2 else None
    jobs = [f for f in FLOORS if not only or f.__name__ in only]
    with ProcessPoolExecutor(max_workers=max(2, min(8, (os.cpu_count() or 4) // 2))) as ex:
        futs = [(f.__name__, ex.submit(f)) for f in jobs]
        for n, f in futs:
            try:
                print(f.result())
            except Exception as e:
                print('FAILED', n, type(e).__name__, e)
