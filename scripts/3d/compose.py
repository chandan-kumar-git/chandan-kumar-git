"""Turns the rendered frames into animated SVGs. No JavaScript, no external files: each SVG carries its own pictures.
The heavy 3D is one ray-traced still; only small sprites and vector parts move, with CSS keyframes.
usage: python compose.py <out_dir> [--at seconds] [scene_view ...]      --at writes still frames for checking"""
import base64, io, json, math, os, random, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFilter, ImageOps
import numpy as np
import theme
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

HERE = os.path.dirname(os.path.abspath(__file__)); R = HERE + '/out/'
AZ, EL = math.radians(30), math.radians(25)
CREAM, SOFT, AMBER, INK, RED, GREEN, LILAC = '#F6F0E2', '#D9D8D2', '#F5B32E', '#17181A', '#E5503C', '#7BE08A', '#8E9194'
FILES = {'pixel': HERE + '/fonts/SpecialGothicExpandedOne.ttf', 'body': HERE + '/fonts/SpecialGothic-Medium.ttf',
         'bold': HERE + '/fonts/SpecialGothic-Bold.ttf', 'vt': HERE + '/fonts/SpecialGothicCondensedOne.ttf', 'shr': HERE + '/fonts/Shrikhand-Regular.ttf'}
TRACK = {'pixel': -.02}   # big type is set tight


def P(x, y, z):
    """world point to the flat drawing: the camera is orthographic, so this is exact"""
    return (x * math.cos(AZ) + y * math.sin(AZ), -(-math.sin(EL) * math.sin(AZ) * x + math.sin(EL) * math.cos(AZ) * y + math.cos(EL) * z))


def n(v, d=3):
    s = f'{v:.{d}f}'.rstrip('0').rstrip('.') if d else f'{v:.0f}'
    return '0' if s in ('-0', '') else s


class Ints(BasePen):
    """glyph outlines as whole numbers with relative commands: much smaller than decimals"""
    def __init__(self, gs, k, straight): super().__init__(gs); self.k, self.straight, self.dx, self.out, self.cur = k, straight, 0, [], (0, 0)
    def q(self, p): return (round((p[0] + self.dx) * self.k), -round(p[1] * self.k))
    def rel(self, c, *ps):
        ps = [self.q(p) for p in ps]; v = [(p[0] - self.cur[0], p[1] - self.cur[1]) for p in ps]; e = v[-1]
        if c == 'l' and e == (0, 0): return
        self.out.append(f'h{e[0]}' if c == 'l' and e[1] == 0 else f'v{e[1]}' if c == 'l' and e[0] == 0 else c + ' '.join(f'{a} {b}' for a, b in v)); self.cur = ps[-1]
    def _moveTo(self, p): self.rel('m', p); self.start = self.cur
    def _lineTo(self, p): self.rel('l', p)
    def _curveToOne(self, a, b, c): self.rel('l', c) if self.straight else self.rel('c', a, b, c)
    def _qCurveToOne(self, a, b): self.rel('l', b) if self.straight else self.rel('q', a, b)
    def _closePath(self): self.out.append('z'); self.cur = self.start
    def path(self): return ''.join(self.out).replace(' -', '-')


class Face:
    def __init__(self, path, track=0):
        self.track = track; self.f = TTFont(path); self.gs = self.f.getGlyphSet(); self.order = self.f.getGlyphOrder(); self.upm = self.f['head'].unitsPerEm
        self.hb = hb.Font(hb.Face(open(path, 'rb').read()))

    def shape(self, s):
        b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(self.hb, b, {'kern': True, 'liga': False}); x, out = 0, []
        for i, p in zip(b.glyph_infos, b.glyph_positions): out.append((self.order[i.codepoint], x + p.x_offset)); x += p.x_advance + self.track * self.upm
        return out, x / self.upm

    def width(self, s, size): return self.shape(s)[1] * size

    def path(self, s, x, y, size, anchor='start', d=1, grid=None):
        """attributes for a <path>: pixel faces sit on their own grid, other faces on tenths of a pixel"""
        gl, adv = self.shape(s); x -= {'start': 0, 'middle': .5, 'end': 1}[anchor] * adv * size; g = grid or self.upm / size / (10 if size > 5 else 1000)
        pen = Ints(self.gs, 1 / g, bool(grid))
        for name, gx in gl: pen.dx = gx; self.gs[name].draw(pen)
        return f'transform="translate({n(x, d)} {n(y, d)})scale({size * g / self.upm:.4g})" d="{pen.path()}"'


_faces = {}
def face(k):
    if k not in _faces: _faces[k] = Face(FILES[k], TRACK.get(k, 0))
    return _faces[k]


def wrap(s, font, size, maxw):
    """fewest lines that fit, then as even as possible"""
    def go(w):
        lines, cur = [], ''
        for word in s.split():
            t = (cur + ' ' + word).strip()
            if cur and face(font).width(t, size) > w: lines.append(cur); cur = word
            else: cur = t
        return lines + [cur]
    best = go(maxw); lo, hi = maxw * .5, maxw
    for _ in range(12):
        mid = (lo + hi) / 2; t = go(mid)
        if len(t) == len(best) and all(face(font).width(l, size) <= mid for l in t): hi = mid
        else: lo = mid
    return go(hi)


def clean(im):
    """rendered shadows carry sampling noise that costs more bytes than the object: smooth them, leave the object alone"""
    a = np.asarray(im.getchannel('A'), float); solid = np.asarray(im.getchannel('A').point(lambda v: 255 if v > 215 else 0).filter(ImageFilter.MaxFilter(7))) > 0; w = (~solid).astype(float)
    g = np.exp(-np.arange(-7, 8) ** 2 / (2 * 2.2 ** 2)); g /= g.sum()
    def blur(m):
        for ax in (0, 1): p = np.pad(m, [(7, 7) if i == ax else (0, 0) for i in (0, 1)], 'edge'); m = sum(k * (p[i:i + m.shape[0]] if ax == 0 else p[:, i:i + m.shape[1]]) for i, k in enumerate(g))
        return m
    soft = blur(a * w) / np.maximum(blur(w), 1e-3); a2 = np.where(solid, a, soft); a2[a2 < 5] = 0
    c = np.asarray(im.convert('RGB')).copy(); c[~solid] = (14, 6, 20); return Image.fromarray(np.dstack([c, a2.round().astype('uint8')]).astype('uint8'))


def webp(im, q):
    def enc(i):
        b = io.BytesIO(); i.save(b, 'WEBP', quality=q, method=6, **({'alpha_quality': 76} if i.mode == 'RGBA' else {})); return b.getvalue()
    d = enc(im)
    if im.mode == 'RGBA': d = min(d, enc(clean(im)), key=len)
    return 'data:image/webp;base64,' + base64.b64encode(d).decode()


GRID = {}
VIEWS = {'gh': {'views': {'d': {'W': 846, 'H': 560}, 'p': {'W': 600, 'H': 760}}}}   # drawn here, not rendered
DEF = {'x': 0, 'y': 0, 'r': 0, 's': 1, 'sx': 1, 'sy': 1, 'o': 1}


def fit_phone(im, W): return im.resize((760, round(im.height * 760 / im.width)), Image.LANCZOS) if W == 600 and im.width > 760 else im   # twice the size a phone shows it at


class Scene:
    def __init__(self, name, view, T, still, q=66):
        self.name, self.view, self.T, self.still = name, view, T, AT if AT is not None else still
        self.m = VIEWS[name] if name in VIEWS else json.load(open(R + name + '.json')); v = self.m['views'][view] if 'views' in self.m else self.m[view]
        self.W, self.H = v['W'], v['H']; self.k = v.get('k', 1)
        if 'cx' in v: self.ox, self.oy = self.W / 2 - v['cx'] * self.k, self.H / 2 - v['cy'] * self.k
        self.css, self.kf, self.cls, self.defs, self.body, self.ids = [], {}, {}, [], [], 0
        if name != 'he' and name not in VIEWS:
            im = fit_phone(Image.open(R + f'{name}_{view}.png').convert('RGB'), self.W)
            if name == 'gl' and view.endswith('-m'): im = im.point(lambda a: int(a * .86))   # mustard glass is too light for cream text
            self.body.append(f'<image href="{webp(im, q)}" width="{self.W}" height="{self.H}" preserveAspectRatio="none"/>')

    def loop(self, T, still): self.T = T; self.still = AT if AT is not None else still

    def id(self): self.ids += 1; return 'i%d' % self.ids

    # ---- animation: frames are (time, {x,y,r,s,sx,sy,o,e}); e = easing until the next frame
    def an(self, inner, frames, T=None, delay=0, ease='linear', once=False, extra=''):
        T = T or self.T; keys = [k for k in DEF if any(k in q for _, q in frames)]; cur = dict(DEF); fr = []
        for t, q in frames: cur.update({k: v for k, v in q.items() if k != 'e'}); fr.append((t, dict(cur), q.get('e')))
        if fr[0][0] > 0: fr.insert(0, (0, fr[0][1], None))
        if fr[-1][0] < T: fr.append((T, fr[-1][1], None))
        tk = [k for k in keys if k != 'o']
        def tr(q, u):
            a = []
            if 'x' in tk or 'y' in tk: a.append(f"translate({n(q['x'])}px,{n(q['y'])}px)" if u else f"translate({n(q['x'])} {n(q['y'])})")
            if 'r' in tk: a.append(f"rotate({n(q['r'])}deg)" if u else f"rotate({n(q['r'])})")
            if 's' in tk: a.append(f"scale({n(q['s'])})")
            if 'sx' in tk or 'sy' in tk: a.append(f"scale({n(q['sx'])},{n(q['sy'])})" if u else f"scale({n(q['sx'])} {n(q['sy'])})")
            return ' '.join(a)
        def css(q, e):
            d = []
            if tk: d.append('transform:' + tr(q, True))
            if 'o' in keys: d.append('opacity:' + n(q['o']))
            if e: d.append('animation-timing-function:' + e)
            return ';'.join(d)
        body = ''.join(f'{n(t / T * 100)}%{{{css(q, e)}}}' for t, q, e in fr)
        if body not in self.kf: self.kf[body] = 'k%d' % len(self.kf); self.css.append(f'@keyframes {self.kf[body]}{{{body}}}')
        rule = f"animation:{self.kf[body]} {n(T)}s {ease} {n(delay)}s {'1' if once else 'infinite'} both"
        if rule not in self.cls: self.cls[rule] = 'c%d' % len(self.cls); self.css.append(f'.{self.cls[rule]}{{{rule}}}')
        # the resting pose, used when animation is off or unsupported
        t = self.still - delay; t = min(max(t, 0), T) if once else (t % T if t >= 0 else 0); a = fr[0]; b = fr[-1]
        for i in range(len(fr) - 1):
            if fr[i][0] <= t <= fr[i + 1][0]: a, b = fr[i], fr[i + 1]
            if fr[i][0] <= t < fr[i + 1][0]: break
        hold = 'step' in (a[2] or ease) and 'steps' not in (a[2] or ease); u = 0 if hold or b[0] == a[0] else (t - a[0]) / (b[0] - a[0]); q = {k: a[1][k] + (b[1][k] - a[1][k]) * u for k in DEF}
        at = (f' transform="{tr(q, False)}"' if tk else '') + (f' opacity="{n(q["o"])}"' if 'o' in keys and n(q['o']) != '1' else '')
        return f'<g class="{self.cls[rule]}"{at}{extra}>{inner}</g>'

    def show(self, inner, spans, T=None, delay=0, fade=0, once=False):
        """visible only inside the given time spans"""
        T = T or self.T; fr = [(0, {'o': 1 if spans[0][0] <= 0 else 0})]
        for a, b in spans:
            if a > 0: fr += [(a, {'o': 0}), (a + fade, {'o': 1})] if fade else [(a, {'o': 1})]
            if b < T: fr += [(b, {'o': 1}), (b + fade, {'o': 0})] if fade else [(b, {'o': 0})]
        return self.an(inner, fr, T, delay, 'linear' if fade else 'step-end', once)

    # ---- space
    def world(self, inner): self.body.append(f'<g transform="translate({n(self.ox)} {n(self.oy)}) scale({n(self.k, 4)})">{inner}</g>')

    @staticmethod
    def on(o, inner, ax=(1, 0, 0), ay=(0, 0, 1)):
        """draw inner on a plane in the scene: local x runs along ax, local y runs down against ay"""
        O = P(*o); A = P(*(o[i] + ax[i] for i in range(3))); B = P(*(o[i] + ay[i] for i in range(3)))
        return f'<g transform="matrix({n(A[0] - O[0], 4)} {n(A[1] - O[1], 4)} {n(O[0] - B[0], 4)} {n(O[1] - B[1], 4)} {n(O[0])} {n(O[1])})">{inner}</g>'

    @classmethod
    def flat(cls, o, inner): return cls.on(o, inner, (1, 0, 0), (0, 1, 0))

    def clip(self, inner, shapes):
        i = self.id(); self.defs.append(f'<clipPath id="{i}">{shapes}</clipPath>'); return f'<g clip-path="url(#{i})">{inner}</g>'

    def spr(self, name, q=78, ref=False, dens=1):
        """a rendered moving part, cropped to its visible pixels, placed where it was rendered"""
        s = self.m['spr'][name]; im = Image.open(R + f'{self.name}~{name}.png').convert('RGBA'); bx = im.getchannel('A').point(lambda a: 255 if a > 5 else 0).getbbox()
        u = s['w'] / im.width; c = im.crop(bx); z = (c.width, c.height); a = f'x="{n(s["x"] + bx[0] * u)}" y="{n(s["y"] + bx[1] * u)}" width="{n(z[0] * u)}" height="{n(z[1] * u)}"'
        if name == 'lit': g = ImageOps.colorize(ImageOps.autocontrast(c.convert('L'), cutoff=2), '#9A4E0C', '#FFBE62', mid='#EE8F22').convert('RGBA'); g.putalpha(c.getchannel('A')); c = g   # the page's amber, whatever the tone mapping did
        if dens < 1: c = c.resize((round(z[0] * dens), round(z[1] * dens)), Image.LANCZOS)
        t = f'<image href="{webp(c, q)}" {a} preserveAspectRatio="none"'
        if ref: i = self.id(); self.defs.append(t + f' id="{i}"/>'); return f'<use href="#{i}"/>'
        return t + '/>'

    # ---- type
    @staticmethod
    def tx(s, x, y, size, font='vt', fill=INK, anchor='start', d=3, extra=''): return f'<path {face(font).path(s, x, y, size, anchor, d, GRID.get(font))} fill="{fill}"{extra}/>'

    def copy(self, x, y, title, text, maxw, ts, bs, lh, gap):
        """panel copy: name in the pixel face, one plain sentence under it"""
        o = []; fg = INK if theme.BG.get(self.name) in theme.LIGHT else CREAM; title = title if isinstance(title, (list, tuple)) else [title]
        while max(face('pixel').width(t, ts) for t in title) > maxw: ts -= 1
        for t in title if isinstance(title, (list, tuple)) else [title]:
            w = face('pixel').width(t, ts); assert w <= maxw + 1, (self.name, self.view, t, round(w), maxw); o.append(self.tx(t, x, y, ts, 'pixel', fg, d=1)); y += ts * .98
        y += gap - ts * .98 + bs
        for l in wrap(text, 'body', bs, maxw): o.append(self.tx(l, x, y, bs, 'body', fg, d=1)); y += lh
        self.body.append(''.join(o)); self.bottom = y - lh; return self.bottom

    def svg(self, animate=True):
        r = getattr(self, 'r', 16 if self.W == 846 else 23)
        st = f'<style>{"".join(self.css)}</style>' if animate and AT is None else ''
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.W} {self.H}" width="{self.W}" height="{self.H}">{st}'
                f'<defs><clipPath id="r"><rect width="{self.W}" height="{self.H}" rx="{r}"/></clipPath>{"".join(self.defs)}</defs><g clip-path="url(#r)">{"".join(self.body)}</g></svg>')


AT = None
RECT = lambda x, y, w, h, r=0, **k: f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}"' + (f' rx="{n(r)}"' if r else '') + ''.join(f' {a.replace("_", "-")}="{v}"' for a, v in k.items()) + '/>'
CIRC = lambda x, y, r, **k: f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}"' + ''.join(f' {a.replace("_", "-")}="{v}"' for a, v in k.items()) + '/>'
# Phosphor "lock-simple" (fill), MIT licence
LOCK = 'M208,80H176V56a48,48,0,0,0-96,0V80H48A16,16,0,0,0,32,96V208a16,16,0,0,0,16,16H208a16,16,0,0,0,16-16V96A16,16,0,0,0,208,80ZM96,56a32,32,0,0,1,64,0V80H96Z'
BIG = 60


def ts(v):
    """Sealed parcels go through the scanner and come out with a grade. The window shows what it could read without opening them."""
    s = Scene('ts', v, 1, 0); vx = 1.15; half = s.W / 2 / s.k; cx = s.m['views'][v]['cx']; xa = (cx - half) / .866 - 1.5; xb = (cx + half) / .866 + 1.7; N = 5 if v == 'd' else 3
    s.T = T = (xb - xa) / vx; s.still = AT if AT is not None else (2.6 if v == 'd' else 2.2); sx = s.m['spx']; par = s.spr('parcel', 78, True); out = []; ray = []
    info = {'A': 'AES-256-GCM', 'F': '3DES + MD5', 'C': 'SHA1, NO PFS', 'B': 'AES-256-CBC', 'E': 'IKEv1, DH 2'}
    bx, by = P(sx, 0, 2.32); tp = (3.05 - xa) / vx; lock = f'<path d="{LOCK}" transform="translate(-.27 -.45) scale(.0021)" fill="{CREAM}"/>'
    for i, g in enumerate('AFCBE'[:N]):
        tag = s.spr('tag' + g); dl = -i * T / N
        pop = s.an(f'<g transform="translate({n(-bx)} {n(-by)})">{tag}</g>', [(0, {'s': 0}), (tp, {'s': 0, 'e': 'cubic-bezier(.2,.9,.3,1)'}), (tp + .22, {'s': 1.14}), (tp + .36, {'s': .96}), (tp + .48, {'s': 1})], delay=dl)
        out.append(s.an(par + f'<g transform="translate({n(bx)} {n(by)})">{pop}</g>', [(0, {'x': (xa - sx) * .86603, 'y': (xa - sx) * .21131}), (T, {'x': (xb - sx) * .86603, 'y': (xb - sx) * .21131})], delay=dl))
        ray.append(s.an(RECT(-.72, -.52, 1.44, 1.04, .06, fill=AMBER, fill_opacity='.13', stroke=AMBER, stroke_width='.035') + lock + s.tx(info[g], 0, .4, .235, 'vt', AMBER, 'middle'), [(0, {'x': xa + 1.126}), (T, {'x': xb + 1.126})], delay=dl))
    a = P(2.0, -.725, 2.32); b = P(2.0, .725, 2.32)
    s.world(s.on((0, -1.95, 2.62), s.clip(''.join(ray), RECT(-1.44, -.62, 2.64, 1.24, .08))) + s.clip(''.join(out), RECT(-BIG, -BIG, BIG - 2.57, 2 * BIG) + f'<path d="M{n(a[0])} {BIG}V{n(a[1])}L{n(b[0])} {n(b[1])}V-{BIG}H{BIG}V{BIG}Z"/>'))
    t = 'Grades an IPsec VPN tunnel from A to F by reading its traffic, without decrypting anything. Then it writes the fix.'
    s.copy(*((466, 82, 'TunnelScope', t, 344, 46, 20, 29, 22) if v == 'd' else (44, 96, 'TunnelScope', t, 512, 62, 32, 42, 20))); return s


def nf(v):
    """Four suspicious packets on the tape, four alerts, four lines on the evidence slip."""
    s = Scene('nf', v, 16, 12.6); vx = 1.5; L = vx * s.T; hits = [2.4, 4.9, 7.4, 9.9]; rnd = random.Random(7); red = [L - vx * t for t in hits]; x = .05; d = []
    while x < L - .1:
        w = rnd.uniform(.05, .15); h = rnd.choice((.2, .3, .3, .42, .52))
        if all(abs(x + w / 2 - q) > .26 for q in red): d.append(f'M{n(x)} {n(-h / 2)}h{n(w)}v{n(h)}h{n(-w)}z')
        x += w + rnd.uniform(.06, .13)
    i = s.id(); s.defs.append(f'<g id="{i}"><path d="{"".join(d)}" fill="#333538"/>' + ''.join(RECT(q - .085, -.31, .17, .62, .02, fill=RED) for q in red) + '</g>')
    tape = s.an(f'<use href="#{i}"/><use href="#{i}" x="{n(L)}"/>', [(0, {'x': -L}), (s.T, {'x': 0})])
    spoke = ''.join(f'<path d="M.4 -.16A.43 .43 0 0 1 .4 .16L.66 .27A.71 .71 0 0 0 .66 -.27Z" transform="rotate({a})"/>' for a in (0, 120, 240))
    reel = lambda x: f'<g transform="translate({x} 0)">' + s.an(f'<g fill="#151617" fill-opacity=".8" stroke="#8E9194" stroke-opacity=".5" stroke-width=".02">{spoke}</g>', [(0, {'r': 0}), (3.2, {'r': 360})], T=3.2) + '</g>'
    lampf = s.on((0, -1.935, 2.1), s.show(CIRC(0, 0, .2, fill=RED, fill_opacity='.35') + CIRC(0, 0, .085, fill='#FF6A52'), [(t - .06, t + .5) for t in hits]))
    top = 6.35; lines = [('PORT SCAN', 95), ('BRUTE FORCE', 100), ('C2 BEACON', 100), ('EXFILTRATION', 90)]
    tx = ''.join(s.tx(a, 0, .27 + j * .6, .225, 'vt', INK, 'middle') + s.tx(f'RISK {b}', 0, .5 + j * .6, .225, 'vt', '#B8301F', 'middle') for j, (a, b) in enumerate(lines))
    step = lambda f: {'y': (1 - f) * 2.55 * .9063}; fr = [(0, {**step(-.02), 'o': 1, 'y': 2.62 * .9063})]
    for j, t in enumerate(hits): fr += [(t + .15, step(j / 4 if j else -.02)), (t + .75, step((j + 1) / 4 if j < 3 else .98))]
    fr += [(14.4, {**step(.98), 'e': 'cubic-bezier(.5,0,.9,.5)'}), (14.95, {'y': -1.1, 'o': 0}), (15, {'y': 2.62 * .9063, 'o': 0}), (15.05, {'o': 1})]
    slip = s.an(s.spr('slip') + s.on((3.35, -.565, top), tx), fr); a = P(2.5, -.55, 3.83); b = P(4.2, -.55, 3.83)
    s.world(s.on((0, -1.6, 1.5), s.clip(tape, RECT(-1.6, -.34, 1.08, .68) + RECT(.33, -.34, 1.27, .68))) + s.on((0, -1.68, 1.5), reel(-3.05) + reel(3.05)) + lampf
            + s.clip(slip, f'<path d="M{n(a[0])} {n(a[1])}L{n(b[0])} {n(b[1])}V-{BIG}H{n(a[0])}Z"/>'))
    t = 'Turns a raw packet capture into a case: what happened, which hosts were hit, and the evidence behind every alert.'
    if v == 'd':
        s.copy(40, 92, ['Net', 'Forensics'], t, 296, 52, 20, 29, 24)
        s.body.append(s.tx('25,844 packets', 40, 436, 24, 'pixel', CREAM, d=1) + s.tx('analysed in 15.2 seconds on a laptop', 40, 462, 16.5, 'body', CREAM, d=1))
    else: s.copy(44, 96, 'Net Forensics', t, 512, 62, 32, 42, 20)
    return s


def au(v):
    """The scanner ring climbs the stack of signed records and stops at the one that was edited."""
    s = Scene('au', v, 14, 8); Z = s.m['z']; hop = .85; t0 = .9; ti = [t0 + i * hop for i in range(5)]; stop = ti[4]; end = 11.6
    low = .24; fr = [(0, {'y': -.9063 * .5}), (t0 - .5, {'y': -.9063 * .5, 'e': 'ease-in-out'})]
    for i in range(5): fr += [(ti[i], {'y': -.9063 * (Z[i] - low)}), (ti[i] + .28, {'y': -.9063 * (Z[i] - low), 'e': 'ease-in-out'})]
    fr += [(end, {'y': -.9063 * (Z[4] - low), 'e': 'cubic-bezier(.6,0,.3,1)'}), (end + 1.4, {'y': -.9063 * .5})]
    lo, hi = 1.985, 2.86; pa, pb = 2.13, 2.295; strip = ''.join(RECT(a, -BIG, b - a, 2 * BIG) for a, b in ((-hi, -pb), (-pa, -lo), (lo, pa), (pb, hi)))
    back = s.clip(s.an(s.spr('ringB'), fr), strip); front = s.an(s.spr('ringF'), fr); jolt = stop + .16
    p = s.show(s.spr('p0'), [(0, jolt + .04), (end + .46, s.T)]) + s.show(s.spr('p2'), [(jolt + .04, end + .46)])
    led = []; q = lambda c: RECT(-.1, -.1, .2, .2, .05, fill=c)
    for i in range(7):
        at = (1.02, -1.45 - .055, Z[i]); a14 = math.radians(14); g = '<g>' + q('#5A5168')
        if i < 4: led.append(s.on(at, g + s.show(q(GREEN), [(ti[i] + .1, end + .9)]) + '</g>'))
        elif i > 4: led.append(s.on(at, g + s.show(q('#FF5A45'), [(jolt + .25 + (i - 5) * .25, end + .4)]) + '</g>'))
        else:
            c, e = math.cos(a14), math.sin(a14); r = (1.02 * c + 1.505 * e, 1.02 * e - 1.505 * c, Z[i])
            led.append(s.show(s.on(r, q('#FF5A45'), (c, e, 0)), [(jolt + .07, end + .43)]))
    s.world(back + p + ''.join(led) + front)
    s.copy(44, 96, 'AURA-CV', 'Signs every AI decision into a chained log. Edit one record later and the break shows up at that exact spot.', 512, 62, 32, 42, 20); return s


def rn(v):
    """Reports arrive as blips. A serious one sets off the beacon."""
    s = Scene('rn', v, 8, 5.7); T = s.T; g = '#59C79A'; wed = []
    for j in range(14):
        a0, a1 = math.radians(-j * 6), math.radians(-(j + 1) * 6 - .6); r = 1.13; wed.append(f'<path d="M0 0L{n(r * math.cos(a0))} {n(r * math.sin(a0))}A{r} {r} 0 0 0 {n(r * math.cos(a1))} {n(r * math.sin(a1))}Z" fill-opacity="{n(.5 * (1 - j / 14) ** 1.5)}"/>')
    grid = f'<g fill="none" stroke="{g}" stroke-opacity=".45" stroke-width=".018">' + ''.join(CIRC(0, 0, r) for r in (.38, .76, 1.13)) + '<path d="M-1.13 0H1.13M0 -1.13V1.13"/></g>'
    sweep = s.an(f'<g fill="{g}">{"".join(wed)}</g>', [(0, {'r': 0}), (T / 2, {'r': 360})], T=T / 2); bl = []
    for ang, r, big in ((40, .62, 0), (128, .9, 0), (205, .45, 0), (300, .8, 1)):
        t = ang / 360 * T / 2; x, y = r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang)); c = '#FF6A52' if big else '#C8F5DE'
        spans = [(t, t + 1.6), (t + T / 2, t + T / 2 + 1.6)] if not big else [(t + T / 2 - .02, T - .3)]
        fr = [(0, {'o': 0})]
        for a, b in spans: fr += [(max(a - .02, 0), {'o': 0}), (a, {'o': 1}), (min(b, T), {'o': 0 if not big else 1})]
        if big: fr += [(T, {'o': 0})]
        bl.append(s.an((CIRC(x, y, .15, fill='none', stroke=c, stroke_width='.03') if big else '') + CIRC(x, y, .075, fill=c), fr))
    al = 300 / 360 * T / 2; i = s.id(); s.defs.append(f'<radialGradient id="{i}"><stop offset="0" stop-color="#FF8A6E" stop-opacity=".95"/><stop offset=".3" stop-color="#FF5A3C" stop-opacity=".55"/><stop offset="1" stop-color="#FF5A3C" stop-opacity="0"/></radialGradient>')
    fr = [(0, {'o': 0}), (al, {'o': 0})]
    for j in range(5): fr += [(al + .1 + j * .84, {'o': 1}), (al + .5 + j * .84, {'o': .12})]
    bx, by = P(2.6, 1.35, 1.74); fr = [(t, q) for t, q in fr if t < T - .1] + [(T, {'o': 0})]
    s.world(s.flat((-1.75, -.35, 1.568), grid + sweep + ''.join(bl)) + s.an(CIRC(bx, by, 1.05, fill=f'url(#{i})'), fr))
    s.copy(44, 96, 'Raksha Netra', 'Defence staff report a suspicious message or file. It scores the risk and escalates the serious ones.', 512, 62, 32, 42, 20); return s


def tile(s, title, text): s.copy(44, 92, title, text, 512, TS, 32, 42, 18); return s
TS = 47


def cv(v):
    """Each fader is a word from the report, set to how much it really pushed the prediction."""
    s = Scene('cv', v, 12, 7); m = s.m; f0 = m['f0']; fad = s.spr('fader', 78, True); W = m['words']; tt = [1, 1.9, 2.8, 3.7]; out = []; end = 10.4
    for i, (w, val) in enumerate(W):
        a = (m['fx'][i][0] - f0[0], m['fx'][i][1] - f0[1]); b = (m['fv'][i][0] - f0[0], m['fv'][i][1] - f0[1]); e = 'cubic-bezier(.3,0,.1,1)'
        out.append(s.an(fad, [(0, {'x': a[0], 'y': a[1]}), (tt[i], {'x': a[0], 'y': a[1], 'e': e}), (tt[i] + .7, {'x': b[0], 'y': b[1]}), (end, {'x': b[0], 'y': b[1], 'e': e}), (end + .8, {'x': a[0], 'y': a[1]})]))
    c, t = math.cos(math.radians(17)), math.sin(math.radians(17)); z = .4; o = (0, -z * t - .35, z * c + .95)
    lab = s.on(o, ''.join(s.tx(w, -2.28 + i * 1.52, 1.62, .37, 'vt', '#EFE6D2', 'middle') for i, (w, _) in enumerate(W)), (1, 0, 0), (0, c, t))
    pt = lambda a, r: (r * math.cos(math.radians(a)), -r * math.sin(math.radians(a))); arc = []
    for (nm, a0, a1, col) in (('LOW', 160, 126, '#9A90A8'), ('MEDIUM', 124, 91, '#D6A857'), ('HIGH', 89, 56, '#DF7A33'), ('CRITICAL', 54, 20, '#CF3B2A')):
        p, q = pt(a0, 1.42), pt(a1, 1.42); l = pt((a0 + a1) / 2, {'LOW': 1.62, 'CRITICAL': 1.6}.get(nm, 1.72)); arc.append(f'<path d="M{n(p[0])} {n(p[1])}A1.42 1.42 0 0 1 {n(q[0])} {n(q[1])}" fill="none" stroke="{col}" stroke-width=".2"/>' + s.tx(nm, l[0], l[1] + .02, .34, 'vt', '#333538', {'LOW': 'end', 'CRITICAL': 'start'}.get(nm, 'middle')))
    ang = [128, 78, 60, 38, 41]; r = lambda a: {'r': 90 - a}; e = 'cubic-bezier(.3,0,.2,1.25)'; fr = [(0, r(ang[0]))]
    for i, t1 in enumerate(tt): fr += [(t1 + .1, {**r(ang[i]), 'e': e}), (t1 + .85, r(ang[i + 1]))]
    fr += [(end, {**r(ang[4]), 'e': 'ease-in-out'}), (end + .9, r(ang[0]))]
    needle = s.an(f'<path d="M-.05 0L-.02 -1.3H.02L.05 0Z" fill="{INK}"/>', fr) + CIRC(0, 0, .13, fill=INK)
    s.world(s.on((0, 1.645, 2.62), ''.join(arc) + needle) + lab + ''.join(out))
    return tile(s, 'CVE Explainer', 'Predicts how severe a vulnerability is from its report, and shows which words decided it.')


def dial():
    A = lambda q: 210 - 2.4 * q; pt = lambda a, r: (r * math.cos(math.radians(a)), -r * math.sin(math.radians(a))); arc = []
    for a, b, col in ((0, 20, '#7FA877'), (20, 50, '#D6B457'), (50, 75, '#DF8436'), (75, 100, '#CF3B2A')):
        p, q = pt(A(a) - (1.2 if a else 0), 1.08), pt(A(b) + (1.2 if b < 100 else 0), 1.08); arc.append(f'<path d="M{n(p[0])} {n(p[1])}A1.08 1.08 0 0 1 {n(q[0])} {n(q[1])}" fill="none" stroke="{col}" stroke-width=".2"/>')
    return ''.join(arc), A
NEEDLE = f'<path d="M-.045 .16L-.016 -.92H.016L.045 .16Z" fill="{INK}"/>'


def ur(v):
    """Every warning sign is a weight. The needle is the score."""
    s = Scene('ur', v, 13, 8.2); T = s.T; val = [0, 30, 50, 65, 75, 85]; tt = [.9 + i * .95 for i in range(5)]; end = 11.2; out = []
    for i in range(5):
        out.append(s.an(s.spr(f'w{i}'), [(0, {'y': -3.4, 'o': 0}), (tt[i] - .3, {'y': -3.4, 'o': 0, 'e': 'cubic-bezier(.55,0,.9,.6)'}), (tt[i] - .15, {'o': 1, 'y': -1.9, 'e': 'linear'}), (tt[i], {'y': 0, 'e': 'ease-out'}), (tt[i] + .09, {'y': -.1, 'e': 'ease-in'}), (tt[i] + .18, {'y': 0}), (end + .05 * i, {'y': 0, 'o': 1, 'e': 'ease-in'}), (end + .45 + .05 * i, {'y': -1.4, 'o': 0})]))
    arc, A = dial(); r = lambda q: {'r': 90 - A(q)}; fr = [(0, r(0))]
    for i, t in enumerate(tt): fr += [(t, {**r(val[i]), 'e': 'cubic-bezier(.3,0,.2,1.3)'}), (t + .55, r(val[i + 1]))]
    fr += [(end + .1, {**r(85), 'e': 'ease-in-out'}), (end + .9, r(0))]
    needle = s.an(NEEDLE, fr) + CIRC(0, 0, .12, fill=INK); num = []
    for i, q in enumerate(val): num.append(s.show(s.tx(str(q), 0, .82, .54, 'pixel', '#B8301F' if q >= 75 else INK, 'middle'), [(0 if i == 0 else tt[i - 1] + .1, tt[i] + .1 if i < 5 else end + .4)] + ([(end + .4, T)] if i == 0 else [])))
    s.world(s.on((0, -1.6, 2.02), arc + needle + ''.join(num)) + ''.join(out))
    return tile(s, 'URL Shield', 'Scores a link from 0 to 100 and lists every warning sign it found.')


def vi(v):
    """The photo goes in with its GPS pin and comes out without it."""
    s = Scene('vi', v, 11, 7.4); T = s.T; ph = s.spr('photo'); cl = s.spr('clean'); pin = s.spr('pin'); e = 'cubic-bezier(.3,0,.2,1)'; up = lambda dz: -dz * .9063
    photo = s.an(ph, [(0, {'y': up(.45), 'o': 0, 'e': e}), (.8, {'y': 0, 'o': 1}), (2.7, {'y': 0, 'e': 'cubic-bezier(.5,0,.6,1)'}), (4.1, {'y': -up(2.85)}), (4.12, {'o': 0})])
    a = P(-3, -.08, 2.93); b = P(3, -.08, 2.93); photo = s.clip(photo, f'<path d="M{n(a[0])} {n(a[1])}L{n(b[0])} {n(b[1])}V-{BIG}H{n(a[0])}Z"/>')
    A, B = (.42, .02, 4.25), (3.15, -.75, 1.05); p0 = P(*A); fr = [(0, {'x': p0[0], 'y': p0[1] + up(.45), 'o': 0, 'e': e}), (.8, {'x': p0[0], 'y': p0[1], 'o': 1}), (1.5, {'x': p0[0], 'y': p0[1], 'e': 'ease-out'}), (1.65, {'y': p0[1] - .22, 'e': 'ease-in'}), (1.8, {'y': p0[1]}), (2.2, {'y': p0[1]})]
    for j in range(1, 11):
        u = j / 10; w = [A[i] + (B[i] - A[i]) * u for i in range(3)]; w[2] += 4 * 1.25 * u * (1 - u); q = P(*w); fr.append((2.2 + u * .95, {'x': q[0], 'y': q[1], 'o': 1}))
    fr += [(3.17, {'o': 0})]; pins = s.an(pin, fr)
    c0 = P(-3, -1.4, .24); c1 = P(3, -1.4, .24); dy = P(0, 2.75, 0)
    clean = s.clip(s.an(cl, [(0, {'x': dy[0], 'y': dy[1]}), (4.5, {'x': dy[0], 'y': dy[1], 'e': 'cubic-bezier(.2,.6,.2,1)'}), (5.7, {'x': 0, 'y': 0}), (T - .7, {'x': 0, 'y': 0, 'o': 1}), (T - .2, {'o': 0})]), f'<path d="M{n(c0[0])} {n(c0[1])}L{n(c1[0])} {n(c1[1])}V{BIG}H{n(c0[0])}Z"/>')
    msg = [('DROP A PHOTO', '#B9AEC6', [(0, .9), (T - .3, T)]), ('GPS FOUND', '#FF8A70', [(.9, 2.7)]), ('REMOVING', AMBER, [(2.7, 4.7)]), ('LOCATION REMOVED', GREEN, [(4.7, T - .3)])]
    st = s.on((0, -1.315, 1.95), ''.join(s.show(s.tx(m, 0, 0, .3, 'vt', c, 'middle'), sp) for m, c, sp in msg))
    s.world(photo + st + clean + pins); return tile(s, 'Virasat Shield', 'Strips the location and camera details out of a photo before it gets shared.')


def ar(v):
    """The coin runs the profitable loop the app really found."""
    s = Scene('ar', v, 9, 7.6); T = s.T; TR, TZ = 1.95, 1.46; A = [math.radians(a) for a in (90, 162, 234)]; pos = [P(TR * math.cos(a), TR * math.sin(a), TZ) for a in A]; o = P(0, 0, TZ); e = 'cubic-bezier(.45,0,.25,1)'
    q = lambda i: {'x': pos[i][0] - o[0], 'y': pos[i][1] - o[1]}; leg = [(.8, 2.2), (2.7, 4.1), (4.6, 6.0)]; fr = [(0, q(0))]
    for i, (a, b) in enumerate(leg):
        m = {'x': (q(i)['x'] + q((i + 1) % 3)['x']) / 2, 'y': (q(i)['y'] + q((i + 1) % 3)['y']) / 2 - .42}; fr += [(a, {**q(i), 'e': 'cubic-bezier(.4,.2,.7,.8)'}), ((a + b) / 2, {**m, 'e': 'cubic-bezier(.3,.2,.6,.8)'}), (b, q((i + 1) % 3))]
    coin = s.an(s.spr('coin'), fr); lab = []; x = -2.44
    for i, (w, on) in enumerate((('EUR', (0, 2.2)), ('USD', (2.2, 4.1)), ('JPY', (4.1, 6.0)), ('EUR', (6.0, T)))):
        lab.append(s.tx(w, x, .15, .46, 'vt', '#93877B') + s.show(s.tx(w, x, .15, .46, 'vt', '#8A3B08'), [on])); x += .55
        if i < 3: lab.append(f'<path d="M{n(x + .07)} -.02h.16m-.07 -.07l.07 .07l-.07 .07" fill="none" stroke="#93877B" stroke-width=".04"/>'); x += .27
    lab.append(s.show(s.tx('+0.247%', 2.44, .16, .54, 'vt', '#2F7A3B', 'end'), [(6.0, T)]))
    s.world(s.on((0, -3.005, .56), ''.join(lab)) + coin); return tile(s, 'Arbitrage Detector', 'Finds a loop of currency trades that ends with more money than it started with.')


def cr(v):
    """A split-flap board that never shows a score without its reason."""
    s = Scene('cr', v, 15, 3); T = s.T; C, RW, cw, ch = 13, 4, .44, .62; rnd = random.Random(5); f = face('bold')
    msgs = [['MICROSOFT 850', 'UP 15 POINTS', 'ACTIVISION', 'DEAL CLOSED'], ['TESLA     680', 'DOWN 30', 'PRICE CUTS', ''], ['JPMORGAN  790', 'TREND IS DOWN', 'LAST 90 DAYS', '']]
    size = .47; cap = .335; glyph = {}
    def cell(r, c, ch_, col):
        if ch_ == ' ': return ''
        if ch_ not in glyph: i = s.id(); s.defs.append(f'<path id="{i}" {f.path(ch_, 0, cap / 2, size, "middle", 3)}/>'); glyph[ch_] = i
        x = -(C - 1) / 2 * cw + c * cw; y = -((RW - 1) / 2 - r) * (ch + .1); return f'<use href="#{glyph[ch_]}" x="{n(x)}" y="{n(y)}" fill="{col}"/>'
    D = T / 3; cols = []
    for c in range(C):
        dl = c * .055 - 1.4
        def layer(txt, spans, col=None): g = ''.join(cell(r, c, (txt[r].ljust(C))[c], col or (AMBER if r == 0 and c > 9 else CREAM)) for r in range(RW)); return s.show(g, spans, delay=dl) if g else ''
        for j, m in enumerate(msgs): cols.append(layer(m, [(j * D + .27, (j + 1) * D)]))
        for q in range(3): cols.append(layer([''.join(rnd.choice('ABCDEFGHKLNOPRSTUVXYZ0123456789') for _ in range(C)) for _ in range(RW)], [(j * D + q * .09, j * D + (q + 1) * .09) for j in range(3)], '#A79CB5'))
    split = ''.join(RECT(-(C * cw) / 2, -((RW - 1) / 2 - r) * (ch + .1) - .012, C * cw, .024, fill='#15111C') for r in range(RW))
    s.world(s.on((0, -.515, 2.35), ''.join(cols) + split)); return tile(s, 'CreditClarity', 'A credit score that always shows the reason it moved.')


def gr(v):
    """The buyer's payment waits in the escrow box, the energy token is delivered, then the seller is paid."""
    s = Scene('gr', v, 12, 4.8); T = s.T; e = 'cubic-bezier(.4,0,.2,1)'; q = lambda x: {'x': x * .86603, 'y': x * .21131}
    coin = s.an(s.spr('coin'), [(0, {**q(1.75), 'o': 0}), (.6, {**q(1.75), 'o': 0}), (.9, {'o': 1, 'e': e}), (2.3, q(0)), (6.9, {**q(0), 'e': e}), (8.3, {**q(-1.75), 'o': 1}), (8.7, {'o': 0})])
    win = ''.join(RECT(x - .25, -.25, .5, .5, .02) for x in (-.5, .5)); dark = s.on((2.35, .55 - .992, 1.27), s.an(f'<g fill="#2A2336">{win}</g>', [(0, {'o': .93}), (6.1, {'o': .93}), (6.18, {'o': .2}), (6.26, {'o': .8}), (6.36, {'o': 0}), (11.2, {'o': 0}), (11.6, {'o': .93})]))
    path = 'M-2.35 .42V1.78H2.35V.42'; wire = f'<path d="{path}" fill="none" stroke="#2E3B2A" stroke-width=".07" stroke-linejoin="round"/>'; seg = [(-2.35, .42), (-2.35, 1.78), (2.35, 1.78), (2.35, .42)]; L = [0, 1.36, 6.06, 7.42]
    def at(d):
        for i in range(3):
            if d <= L[i + 1]: u = (d - L[i]) / (L[i + 1] - L[i]); return {'x': seg[i][0] + (seg[i + 1][0] - seg[i][0]) * u, 'y': seg[i][1] + (seg[i + 1][1] - seg[i][1]) * u}
        return {'x': seg[3][0], 'y': seg[3][1]}
    dots = ''
    for j in range(5):
        a = 2.7 + j * .42; fr = [(0, {**at(0), 'o': 0}), (a, {**at(0), 'o': 0}), (a + .05, {'o': 1})] + [(a + .05 + d / 4.4, at(d)) for d in L[1:]]; fr += [(fr[-1][0] + .03, {'o': 0})]; dots += s.an(CIRC(0, 0, .1, fill='#FFC25A'), fr)
    s.world(s.flat((0, 0, .39), wire + dots) + dark + coin); return tile(s, 'GridMatrix', 'Neighbours trade solar power. Payment waits in escrow until the energy token is delivered.')


GLYPH = {'F': '11111100001000011110100001000010000', 'G': '01110100011000010111100011000101110', 'W': '10001100011000110101101011101110001', 'X': '10001100010101000100010101000110001', 'A': '0111010001100011111110001100011000 1', 'B': '11110100011000111110100011000111110', 'C': '01110100011000010000100001000101110', 'D': '11110100011000110001100011000111110',
         'E': '11111100001000011110100001000011111', 'H': '10001100011000111111100011000110001', 'I': '111010010010010010111', 'K': '10001100101010011000101001001010001', 'L': '10000100001000010000100001000011111',
         'M': '10001110111010110101100011000110001', 'N': '10001100011100110101100111000110001', 'P': '11110100011000111110100001000010000', 'R': '11110100011000111110101001001010001',
         'S': '01111100001000001110000010000111110', 'T': '11111001000010000100001000010000100', 'U': '10001100011000110001100011000101110'}


# the board runs one short program: it says hello, then loops for ever
LINES = ['CHANDAN KUMAR', 'WHILE TRUE', 'BREAK THINGS', 'FIX THEM', 'SHIP IT', 'SLEEP LATER']
ROLES = ['AI agents', 'ML pipelines', 'MCP servers', 'zero-trust security', 'RAG search', 'smart contracts', 'full-stack apps']


# the lamp goes out for one app, then comes back
SCREENS = ['nf', 'aura', 'arb', 'grid']   # real screenshots, one after another on the monitor


def wisp(seed):
    """one curl of steam, blurred here so the browser has no filter to run"""
    im = Image.new('L', (120, 260), 0); px = im.load(); a = np.zeros((260, 120))
    yy, xx = np.mgrid[0:260, 0:120]; u = yy / 260; c = 60 + 20 * np.sin(u * 5.2 + seed) * (1 - u * .5); w = 5 + 9 * (1 - u); a = np.exp(-((xx - c) / w) ** 2) * np.clip(np.sin(u * math.pi), 0, 1) ** 1.1
    al = Image.fromarray((a * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(4)); o = Image.new('RGBA', al.size, (255, 255, 255, 0)); o.putalpha(al); return o.resize((60, 130), Image.LANCZOS)


def he(v):
    """The desk at night. The lamp pulls its own cord: the room goes dark for one app, then the light comes back."""
    d = v == 'd'; N = len(SCREENS); T = 11.2; seg = T / N; s = Scene('he', v, T, 2.2); q = s.m[v]; nc, nr = q['board'][2:4]; (x0, y0), (x1, y1) = q['dot0'], q['dot1']; pit = (x1 - x0) / (nc - 1); on = .25
    pull = [i * seg for i in range(1, N)] + [T - .75]; off_, on_ = pull[1], pull[2]
    def room(sfx, ql):
        """one lighting state, with its tape reels cut out and turning"""
        im = fit_phone(Image.open(R + f'he_{v}{sfx}.png').convert('RGB'), s.W); u = im.width / s.W; o = [f'<image href="{webp(im, ql)}" width="{s.W}" height="{s.H}" preserveAspectRatio="none"/>']
        for rx, ry, r0 in q['reels']:
            r = r0 / .71 * .97; z = round(r * u * 2); c = im.transform((z, z), Image.AFFINE, (1, 0, rx * u - z / 2, 0, 1, ry * u - z / 2), Image.BICUBIC); a = Image.new('L', (z * 4, z * 4), 0); ImageDraw.Draw(a).ellipse((2, 2, z * 4 - 3, z * 4 - 3), fill=255); c.putalpha(a.resize((z, z), Image.LANCZOS))
            o.append(put(rx, ry, s.an(f'<image href="{webp(c, 70)}" x="{n(-r)}" y="{n(-r)}" width="{n(2 * r)}" height="{n(2 * r)}"/>', [(0, {'r': 0}), (5.6, {'r': 360})], T=5.6)))
        return ''.join(o)
    s.body.append(room('', 62 if d else 46)); s.body.append(s.an(room('_off', 58 if d else 40), [(0, {'o': 0}), (off_, {'o': 0}), (off_ + .09, {'o': 1}), (on_, {'o': 1}), (on_ + .06, {'o': .45}), (on_ + .3, {'o': 0})]))
    # the cord
    cx, cy = q['cord']; L = 50 if d else 42; fr = [(0, {'y': 0})]; g = s.id(); s.defs.append(f'<radialGradient id="{g}" cx=".38" cy=".32" r=".75"><stop offset="0" stop-color="#E9C98C"/><stop offset=".45" stop-color="#A87C3A"/><stop offset="1" stop-color="#4A3212"/></radialGradient>')
    for t in (off_, on_): fr += [(t - .28, {'y': 0, 'e': 'ease-out'}), (t - .02, {'y': 11, 'e': 'cubic-bezier(.3,1.3,.5,1)'}), (t + .3, {'y': 0})]
    s.body.append(s.clip(s.an(f'<path d="M{n(cx)} {n(cy - 24)}V{n(cy + L)}" stroke="#8C7347" stroke-width="{1 if d else 1.5}"/>' + CIRC(cx, cy + L, 3.4 if d else 4.8, fill=f'url(#{g})'), fr), RECT(0, cy, s.W, s.H)))
    # monitor: a new app slides up every 2.8 s. The other screens get a moving scan
    scr = q['screens']; k_nf = 1 if d else 0
    def unit(c, w, h): (a, b), (e, f), (g, i) = c; return f'matrix({n((e - a) / w, 5)} {n((f - b) / w, 5)} {n((g - a) / h, 5)} {n((i - b) / h, 5)} {n(a)} {n(b)})'
    W_, H_ = 160, 97; pics = []; sl = 'cubic-bezier(.6,0,.15,1)'
    for i, nm in enumerate(SCREENS):
        im = Image.open(HERE + f'/tex/{nm}.webp').convert('RGB'); im = im.crop((0, 0, im.width, min(im.height, round(im.width * H_ / W_)))).resize((336, 204), Image.LANCZOS) if d else im.crop((0, 0, im.width, min(im.height, round(im.width * H_ / W_)))).resize((330, 200), Image.LANCZOS)
        t0 = pull[i - 1] if i else 0; t1 = pull[i]; g = f'<image href="{webp(im, 48)}" width="{W_}" height="{H_}" preserveAspectRatio="none"/>'
        f = [(0, {'y': 0}), (t1, {'y': 0, 'e': sl}), (t1 + .5, {'y': -H_}), (T - .02, {'y': -H_}), (T - .01, {'y': 0})] if i == 0 else [(0, {'y': H_}), (t0, {'y': H_, 'e': sl}), (t0 + .5, {'y': 0}), (t1, {'y': 0, 'e': sl}), (t1 + .5, {'y': -H_})]
        if i == 0: u_ = s.id(); s.defs.append(g.replace('<image', f'<image id="{u_}"')); g = f'<use href="#{u_}"/>'
        pics.append(s.an(g, f))
        if i == 0: pics.append(s.an(g, [(0, {'y': H_}), (pull[-1], {'y': H_, 'e': sl}), (pull[-1] + .5, {'y': 0}), (T, {'y': 0})]))
    s.body.append(f'<g transform="{unit(scr[k_nf], W_, H_)}">{s.clip("".join(pics) + s.an(RECT(-2, -16, W_ + 4, 16, fill="#FFFFFF", fill_opacity=".10"), [(0, {"y": 0}), (2.8, {"y": H_ + 20})], T=2.8), RECT(0, 0, W_, H_))}</g>')
    if d:
        for j, (T2, col) in ((0, (3.2, '#2C7C98')), (2, (2.4, '#2C7C98'))):
            rows = [(z, {'y': 46 + 9 * k}) for k, z in enumerate(T2 * k / 5 for k in range(5))]
            s.body.append(f'<g transform="{unit(scr[j], 100, 62)}">{s.clip(s.an(RECT(0, -20, 100, 7, fill=col, fill_opacity=".16"), rows, T=T2, ease="step-end").replace("y=\"-20\"", "y=\"-14\"") + s.an(RECT(0, -9, 100, 9, fill="#FFFFFF", fill_opacity=".13"), [(0, {"y": 0}), (T2, {"y": 74})], T=T2), RECT(0, 0, 100, 62))}</g>')
    # the deck: the meters bounce
    (tx0, ty0), (tx1, ty1) = q['tape']; tw, th = tx1 - tx0, ty1 - ty0; rnd = np.random.RandomState(4); bars = []; nb = 6; bw = tw * .3 / nb
    for side in (0, 1):
        ox = tx0 + tw * (.055 if side == 0 else .655); bars.append(RECT(ox - bw * .5, ty0 + th * .06, bw * (nb + .75), th * .88, 2, fill=INK))
        for b in range(nb):
            hs = rnd.uniform(.2, 1, 7); f = [(1.4 * k / 7, {'sy': hs[k % 7], 'sx': 1, 'e': 'ease-in-out'}) for k in range(8)]
            bars.append(put(ox + b * bw + bw * .12, ty1 - th * .16, s.an(RECT(0, -th * .68, bw * .66, th * .68, fill='#B8452F' if b == nb - 1 else '#D39A3C' if b == nb - 2 else '#86A886'), f, T=1.4)))
    s.body.append(''.join(bars))
    # coffee steam
    mx, my = q['mug']; z = 1 if d else 1.35
    for k in range(3):
        w_ = webp(wisp(k * 2.1), 50); TS_ = 3.6; f = [(0, {'x': -4 + 4 * k, 'y': 6, 's': .55, 'o': 0, 'e': 'ease-out'}), (.9, {'x': -7 + 6 * k, 'y': -8, 's': .75, 'o': 1}), (2.2, {'x': 2 + 3 * k, 'y': -26, 's': .98, 'o': .65}), (3.4, {'x': -8 + 9 * k, 'y': -44, 's': 1.2, 'o': 0})]
        s.body.append(put(mx, my - 2, s.an(f'<image href="{w_}" x="-20" y="-86" width="40" height="86" preserveAspectRatio="none"/>', f, T=TS_, delay=-1.2 * k), z))
    # the dot board
    def word(lines):
        o = []
        for l, r0 in lines:
            w = sum((3 if c in 'I ' else 5) + 1 for c in l) - 1; c0 = (nc - w) // 2 if d else 2
            for c in l:
                g = GLYPH.get(c, '').replace(' ', ''); gw = 3 if c in 'I ' else 5
                for i, b in enumerate(g):
                    if b == '1': o.append(f'M{c0 + i % gw} {r0 + i // gw}h0')
                c0 += gw + 1
        return f'<path d="{"".join(o)}"/>'
    one = lambda a: [(a, 2)] if d else [(w, 2 + 8 * i) for i, w in enumerate(a.split(' '))]
    seq = [(l, 0 if i == 0 else 3.2 + 1.6 * (i - 1), 3.2 + 1.6 * i) for i, l in enumerate(LINES)]; sw = .36; w = nc + 1; st = f'steps({(nc + 2) // 3})'; out = []; i = s.id(); s.defs.append(f'<clipPath id="{i}"><rect x="-.5" y="-.5" width="{w}" height="{nr}"/></clipPath>')
    for a, t0, t1 in seq:
        fr = lambda sg: ([(0, {'x': -sg * w})] if t0 else []) + [(t0, {'x': -sg * w, 'e': st}), (t0 + sw, {'x': 0}), (t1, {'x': 0, 'e': st}), (min(t1 + sw, s.T), {'x': sg * w})] + ([(s.T - .02, {'x': sg * w}), (s.T - .01, {'x': -sg * w})] if t1 + sw < s.T - .05 else [])
        out.append(s.an(f'<g clip-path="url(#{i})">' + s.an(word(one(a)), fr(-1), delay=on) + '</g>', fr(1), delay=on))
    fl = s.an(s.show(f'<path d="{"".join(f"M0 {r}h0" for r in range(nr))}" stroke-width=".62" stroke-opacity=".55"/>', [(t, t + sw) for _, t, _ in seq] + [(s.T - sw, s.T - .04)], delay=on), [z_ for _, t, _ in seq + [('', s.T - sw, 0)] for z_ in ((t, {'x': 0, 'e': st}), (min(t + sw, s.T - .01), {'x': nc}))], delay=on)
    s.body.append(f'<g transform="translate({n(x0)} {n(y0)}) scale({n(pit, 4)})" fill="none" stroke="#F2BE45" stroke-width=".74" stroke-linecap="round">{"".join(out)}{fl}</g>')
    # on the wall: "I build" stays, the rest rolls over like a departure board
    F_ = face('pixel'); pre = 'I build'; rd = T / 8; TR = rd * len(ROLES)
    if d: z = 31; ax = 176; lim = s.W - 40; dx = F_.width(pre + ' ', z) + z * .1; ay = 212; z = min(z, z * (lim - ax) / (dx + max(F_.width(w_, z) for w_ in ROLES))); dx = F_.width(pre + ' ', z) + z * .1; dy = 0; sz = z
    else: z = 44; ax = 226; ay = 340; dx = 0; sz = 40; dy = 48
    duo = lambda tx_, x, y, zz: s.tx(tx_, x, y, zz, 'pixel', CREAM, d=1); lh = sz * 1.5; rl = []
    for i_, w_ in enumerate(ROLES):
        t0 = i_ * rd; ez = 'cubic-bezier(.65,0,.2,1)'; sw_ = .3   # the old line and the new one move as one strip, so they never touch
        go = [(t0 + rd - sw_, {'y': 0, 'e': ez}), (t0 + rd, {'y': -lh})]
        fr = [(0, {'y': 0})] + go + [(TR - sw_ - .01, {'y': -lh}), (TR - sw_, {'y': lh, 'e': ez}), (TR, {'y': 0})] if i_ == 0 else [(0, {'y': lh}), (t0 - sw_, {'y': lh, 'e': ez}), (t0, {'y': 0})] + go
        zz = sz if d else min(sz, sz * (s.W - ax - 24) / F_.width(w_, sz)); rl.append(s.an(duo(w_, ax + dx, ay + dy, zz), fr, T=TR))
    s.body.append(duo(pre, ax, ay, z) + s.clip(''.join(rl), RECT(ax + dx - 6, ay + dy - sz * (.98 if d else .8), s.W, sz * (1.36 if d else 1.18))))
    return s


# what each project on the page is built with, read from its package.json, requirements.txt, pom.xml or Dockerfile
USES = [('TunnelScope', 'typescript react tailwindcss vite framer firebase'), ('AURA-CV', 'python typescript react tailwindcss vite fastapi numpy threedotjs'), ('CVE Explainer', 'python flask docker scikitlearn langchain jupyter pandas html5'),
        ('Raksha Netra', 'python typescript react tailwindcss vite fastapi framer supabase googlegemini zod'), ('URL Shield', 'javascript nodedotjs express mongodb'), ('Arbitrage Detector', 'java springboot mysql typescript react vite'),
        ('CreditClarity', 'typescript react nextdotjs tailwindcss firebase googlegemini zod'), ('Virasat Shield', 'typescript react vite framer capacitor android'), ('GridMatrix', 'solidity ethereum typescript react vite supabase')]


def kb(v): return keyboard('kb', v, 9)
def kp(v): return keyboard('kp', v, 6)
def keyboard(name, v, cols):
    """a project types itself: its keys rise and light up while the display shows its name. Then one wave over all of them"""
    from s_keys_names import ORDER
    d = 2.1; wv = 2.6; T = d * len(USES) + wv; s = Scene(name, v, T, d + 1.2, q=54); big = v == 'd'; up = s.m['up']; body = []; dn = .64 if big else .6
    for i, k in enumerate(ORDER):
        r, c = divmod(i, cols); ev = []
        for j, (_, u) in enumerate(USES):
            u = u.split()
            if k in u: ev.append((j * d + .12 + .085 * u.index(k), (j + 1) * d - .16))
        w0 = d * len(USES) + .1 + .075 * (c + (r if big else r * .8)); ev.append((w0, w0 + .62)); f = [(0, {'o': 0})]; g = [(0, {'x': -up[0], 'y': -up[1]})]
        for a, b in ev: f += [(a, {'o': 0}), (a + .05, {'o': 1}), (b, {'o': 1}), (b + .08, {'o': 0})]; g += [(a, {'x': -up[0], 'y': -up[1], 'e': OUT_}), (a + .2, {'x': 0, 'y': 0}), (b - .16, {'x': 0, 'y': 0, 'e': IN_}), (b, {'x': -up[0], 'y': -up[1]})]
        body.append(s.an(s.an(s.spr(f'k{i}', 40, dens=dn), g), f))
    lw = s.m['lw']; tl = math.radians(40); z = .72 if big else .84; scr = []
    for j, (a, u) in enumerate(USES + [(f'{len(ORDER)} tools', '')]):
        t0 = j * d; t1 = (j + 1) * d - .06 if u else T - .06; w = face('pixel').width(a, z); zz = z * min(1, (lw - 1) / w); w = face('pixel').width(a, zz); ch = max(6, len(a)); tw = .035 * ch; x0 = -lw / 2 + .42; st = f'steps({ch})'
        tx = s.tx(a, x0, zz * .35, zz, 'pixel', AMBER); cur = RECT(x0 + w + .14, -zz * .42, zz * .34, zz * .8, fill=AMBER)
        ww = w + .12; fr = lambda g: [(0, {'x': -g * ww}), (t0 + .06, {'x': -g * ww, 'e': st}), (t0 + .06 + tw, {'x': 0}), (T, {'x': 0})]
        crs = s.an(cur, [(0, {'x': -w}), (t0 + .06, {'x': -w, 'e': st}), (t0 + .06 + tw, {'x': 0}), (T, {'x': 0})]); scr.append(s.show(s.an(s.clip(s.an(tx, fr(-1)), RECT(x0 - .04, -.62, ww, 1.24)), fr(1)) + crs, [(t0, t1)]))
    s.world(''.join(body) + s.on(tuple(s.m['lcd']), ''.join(scr), (1, 0, 0), (0, math.cos(tl), math.sin(tl))))
    if big:
        s.body.append(s.tx('Tech stack', 36, 72, 52, 'pixel', INK, d=1)); y = 596
        for l in wrap('A project types itself, and the tools behind it light up.', 'body', 20, 300): s.body.append(s.tx(l, 36, y, 20, 'body', INK, d=1)); y += 27
        s.bottom = y - 27
    else: s.copy(44, 96, 'Tech stack', 'A project types itself, and the tools behind it light up.', 512, 66, 31, 41, 20)
    return s


BIO = 'Maths for proof, philosophy for doubt, code for both. Some of my loops are infinite on purpose.'
PLINTHS = [['Smart India', 'Hackathon', '2025 finalist'], ['national', 'hackathon', 'stages'], ['teams', 'led'], ['infinite loop,', 'still running'],
           ['1st place', 'HackIndia', '13th Protocol'], ['1st place', 'Blockchain track', 'KR Mangalam'], ['1st place', 'Noor Hackathon', 'Manav Rachna'], ['2nd place', 'of 3,821 teams', 'HackShastra']]


def bio(name, v):
    """The ball visits every result, knocks each one, then runs its infinite loop."""
    s = Scene(name, v, 8, 6, q=54); d = v == 'd'; sp = s.m['spots']; tops = s.m['tops']; A = 1.12; order = [4, 5, 6, 7, 0, 1, 2] if d else [4, 5, 6, 7, 0, 1, 2]
    def lp(t): q = 1 + math.sin(t) ** 2; return A * math.cos(t) / q, 1.35 * A * math.sin(t) * math.cos(t) / q
    x3, y3, h3 = sp[3]; base = P(x3 + lp(0)[0], y3 - .12, h3 + 1.02)
    pt = lambda i: P(sp[i][0] + (.2 if i == 0 else 0), sp[i][1] - .1, sp[i][2] + tops[i] + .3); hop = .55; t = .35; path = []; hit = {}
    def arc(a, b, t0, dur, lift):
        for k in range(1, 9): u = k / 8; path.append((t0 + dur * u, a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - lift * 4 * u * (1 - u)))
    p = pt(order[0]); path.append((0, p[0], p[1] - 1.2)); path.append((.12, p[0], p[1] - .9)); path.append((t, p[0], p[1])); hit[order[0]] = t
    for a, b in zip(order, order[1:]): arc(pt(a), pt(b), t, hop, 1.0); t += hop; hit[b] = t
    arc(pt(order[-1]), base, t, hop, .9); t += hop; l0 = t; laps = 2; dur = s.T - .75 - l0
    for k in range(1, 24 * laps + 1): a, b = lp(k / 24 * math.tau); q = P(x3 + a, y3 - .12, h3 + 1.02 + b); path.append((l0 + dur * k / (24 * laps), q[0], q[1]))
    e = pt(order[0]); arc(base, (e[0], e[1] - 1.2), s.T - .75, .75, 1.3); ball = [(tt, {'x': x - base[0], 'y': y - base[1]}) for tt, x, y in path]
    z = .4 if d else .42; lab = ''.join(s.on((X, Y - 1.055, H), ''.join(s.tx(l, -1.26, .6 + j * z * 1.04, min(z, z * 2.5 / face('bold').width(l, z)), 'bold', AMBER if i > 3 and j == 0 else CREAM) for j, l in enumerate(ls))) for i, ((X, Y, H), ls) in enumerate(zip(sp, PLINTHS)))
    things = []
    for i in (4, 5, 6, 7, 0, 1, 2, 3):
        im = s.spr(f'n{i}', 60, dens=.72 if d else .72)
        if i in hit:
            b = P(sp[i][0], sp[i][1], sp[i][2]); h = hit[i]; f = [(0, {'sx': 1, 'sy': 1}), (h, {'sx': 1, 'sy': 1, 'e': OUT_}), (h + .08, {'sx': 1.07, 'sy': .86, 'e': IO}), (h + .24, {'sx': .97, 'sy': 1.07, 'e': IO}), (h + .4, {'sx': 1.01, 'sy': .98}), (h + .52, {'sx': 1, 'sy': 1})]
            im = put(b[0], b[1], s.an(put(-b[0], -b[1], im), f))
        things.append(im)
        if i == 7: things.append(lab)
    s.world(''.join(things) + s.an(s.spr('ball', 74), ball))
    if d:
        y = 60
        for l in ('I do maths,', 'philosophy', 'and code.'): s.body.append(s.tx(l, 470, y, 44, 'pixel', INK, d=1)); y += 43
        y = 728
        for l in wrap(BIO, 'body', 18, 330): s.body.append(s.tx(l, 36, y, 18, 'body', INK, d=1)); y += 24.5
        s.bottom = y
    else: s.copy(44, 92, ['I do maths,', 'philosophy', 'and code.'], BIO, 512, 62, 29, 38, 20)
    return s


def ab(v): return bio('ab', v)
def ap(v): return bio('ap', v)


def gh(v):
    """the last twelve months on GitHub, one column a day. Heights are on a log scale: one day alone holds half the total"""
    g = json.load(open(HERE + '/contrib.json')); d = v == 'd'; s = Scene('gh', v, 9, 6); bg = theme.BG['gh']; s.body.append(RECT(0, 0, s.W, s.H, fill=bg)); NW = len(g['weeks']); c = 1; top = math.log1p(max(q for w in g['weeks'] for _, q in w)); HM = 11 if d else 13
    k = (s.W - (64 if d else 56)) / P(NW, 0, 0)[0] * (.93 if d else .915); s.k = k; ga = .14
    RAMP = [('#2B6579', '#22566A', '#1C4A5C'), ('#A8701A', '#7E5211', '#61400E'), ('#CB8A1E', '#9A6713', '#785010'), ('#EBA82C', '#B57C18', '#8E6012'), ('#FFCB5C', '#D09427', '#A3721B')]
    poly = lambda pts, col: f'<path d="M{"L".join(f"{n(a, 2)} {n(b, 2)}" for a, b in pts)}Z" fill="{col}"/>'; body = []; floor = []
    dep = P(0, 7, 0); s.ox = (32 if d else 28); s.oy = (196 if d else 340)
    plate = [P(-.6, 7.5, 0), P(NW + .5, 7.5, 0), P(NW + .5, -.6, 0), P(-.6, -.6, 0)]; q_ = [P(-.6, -.6, 0), P(NW + .5, -.6, 0), P(NW + .5, -.6, -1.1), P(-.6, -.6, -1.1)]; r_ = [P(NW + .5, -.6, 0), P(NW + .5, 7.5, 0), P(NW + .5, 7.5, -1.1), P(NW + .5, -.6, -1.1)]
    floor += [poly(plate, '#1A4454'), poly(q_, '#123441'), poly(r_, '#0E2A35')]; tiles = {i: [] for i in range(1)}
    for w in range(NW):
        wk = dict(map(tuple, g['weeks'][w]))
        for day in range(7):       # Sunday at the back
            if day not in wk: continue
            q = wk[day]; x, y = w, 6 - day; a, b, e, f = x + ga / 2, x + 1 - ga / 2, y + ga / 2, y + 1 - ga / 2; floor.append(poly([P(a, e, 0), P(b, e, 0), P(b, f, 0), P(a, f, 0)], RAMP[0][0]))
    for w in range(NW):
        wk = dict(map(tuple, g['weeks'][w])); t0 = .25 + w * .05
        for day in range(7):
            q = wk.get(day, 0)
            if not q: continue
            u = math.log1p(q) / top; h = .7 + HM * u ** 1.5; L_ = RAMP[min(4, 1 + int(u * 3.999))]; x, y = w, 6 - day; a, b, e, f = x + ga / 2, x + 1 - ga / 2, y + ga / 2, y + 1 - ga / 2
            col = poly([P(a, e, h), P(b, e, h), P(b, f, h), P(a, f, h)], L_[0]) + poly([P(a, e, 0), P(b, e, 0), P(b, e, h), P(a, e, h)], L_[1]) + poly([P(b, e, 0), P(b, f, 0), P(b, f, h), P(b, e, h)], L_[2]); o = P(x + .5, e, 0); oy = P(b, e, 0)[1]
            body.append(put(o[0], oy, s.an(put(-o[0], -oy, col), [(0, {'sx': 1, 'sy': 0}), (t0, {'sx': 1, 'sy': 0, 'e': 'cubic-bezier(.2,1.5,.4,1)'}), (t0 + .55, {'sx': 1, 'sy': 1}), (8.45, {'sy': 1, 'e': IN_}), (8.8, {'sy': 0})])))
    mon = []; seen = None; import datetime as dt; d0 = dt.date.fromisoformat(g['from'])
    for w in range(NW - 1):
        m = (d0 + dt.timedelta(days=7 * w)).month
        if m != seen and (seen is not None) and (d or m % 2 == 1): mon.append(s.on((w, -.6, 0), s.tx('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[m - 1], 0, 2.35 if d else 2.9, 1.15 if d else 1.7, 'body', SOFT)))
        seen = m
    s.world(''.join(floor) + ''.join(body) + ''.join(mon)); num = f"{g['total']:,}"
    if d:
        X = 452; s.body.append(s.tx(num, X, 88, 72, 'pixel', AMBER, d=1) + s.tx('contributions in the last 12 months', X, 120, 21, 'body', CREAM, d=1) + s.tx('Bar height is on a log scale', X, 145, 16, 'body', SOFT, d=1) + s.tx(str(g['repos']), 600, 497, 72, 'pixel', AMBER, d=1) + s.tx('public repositories', 600, 526, 21, 'body', CREAM, d=1)); bx_, by_, bw, bz, rh = 36, 418, 190, 18, 27
    else:
        s.body.append(s.tx(num, 44, 112, 100, 'pixel', AMBER, d=1) + s.tx('contributions in the last 12 months', 44, 156, 30, 'body', CREAM, d=1) + s.tx('Bar height is on a log scale', 44, 190, 24, 'body', SOFT, d=1)); bx_, by_, bw, bz, rh = 44, 574, 250, 27, 38
    s.body.append(s.tx('Code in the projects on this page', bx_, by_ - rh * .2, bz, 'bold', CREAM, d=1)); mx = g['langs'][0][1]; lw = max(face('body').width(a.replace(' Notebook', ''), bz) for a, _ in g['langs'][:4]) + 14
    for i, (a, p) in enumerate(g['langs'][:4]):
        yy = by_ + rh * (i + 1); a = a.replace(' Notebook', ''); w = max(3, bw * p / mx); s.body.append(s.tx(a, bx_, yy, bz, 'body', CREAM, d=1) + put(bx_ + lw, yy - bz * .68, s.an(RECT(0, 0, w, bz * .66, 3, fill=AMBER), [(0, {'sx': 0, 'sy': 1}), (.4 + .15 * i, {'sx': 0, 'e': OUT_}), (1.2 + .15 * i, {'sx': 1})])) + s.tx(f'{p:.0f}%', bx_ + lw + w + 9, yy, bz, 'body', CREAM, d=1))
    s.bottom = by_ + rh * 4; return s


# ---- glass: reeded glass over flat colour in the still, text as outlines
KEYS = {'linkedin': ('LinkedIn', 'Connect with me'), 'resume': ('R\u00e9sum\u00e9', 'Open the PDF'), 'portfolio': ('3D portfolio', 'Walk through my room')}
BTN = {'demo': 'Live demo', 'code': 'Code', 'walk': '3D demo'}
NOTES = {'about': ('About', 'Three first places, 2nd of 3,821 teams at HackShastra, and a finalist at Smart India Hackathon 2025. Interning at Elpis AI and Pharmabix. B.Tech in computer science, 2028.'),
         'net-forensics': ('Net Forensics', 'Twelve detectors. Every alert states the measurement behind it and its MITRE ATT&CK technique. The demo replays recorded captures, one of them the public CTU-13 botnet set.'),
         'tunnelscope': ('TunnelScope', 'Reads the IKE version, cipher suite, forward secrecy, packet sizes and timing, then shows the strongSwan fix for each problem. TypeScript and React, all in the browser.'),
         'aura-cv': ('AURA-CV', 'A hash-chained, Ed25519-signed audit log with a policy engine, for computer-vision models. Detectors are still being built, so the demo uses sample values. Python and React.'),
         'raksha-netra': ('Raksha Netra', 'Built with euphoric-habromaniac for Smart India Hackathon 2025: file sandbox, evidence vault, escalation rules. React and FastAPI. The demo is front end only.'),
         'cve-explainer': ('CVE Explainer', 'XGBoost for the severity, SHAP for the reasons, and retrieval over the NVD for a plain summary. 69% accuracy across four classes on 9,903 CVEs. Python and Flask.'),
         'url-shield': ('URL Shield', 'An API that explains its score: lookalike brands, risky domains, bait words and missing HTTPS. Express and MongoDB.'),
         'virasat-shield': ('Virasat Shield', 'A digital-safety kit for community archives: photo metadata scanner, sensitivity check and an incident drill. Web and Android.'),
         'arbitrage-detector': ('Arbitrage Detector', 'Turns exchange rates into a graph and hunts for negative cycles with Bellman-Ford. Java Swing, Spring Boot, MySQL and sockets.'),
         'creditclarity': ('CreditClarity', 'Shows the features and news events behind each score, in plain language. Runs on demo data. Next.js and Genkit.'),
         'gridmatrix': ('GridMatrix', 'A marketplace, staking and standing orders for energy tokens on Ethereum. First in the Crypto and Blockchain track at the K.R. Mangalam University Hackathon. Solidity and React.')}
LONG = {'net-forensics', 'cve-explainer', 'url-shield'}   # one button beside the note instead of two


SCENE = {'about': 'ab', 'net-forensics': 'nf', 'tunnelscope': 'ts', 'aura-cv': 'au', 'raksha-netra': 'rn', 'cve-explainer': 'cv', 'url-shield': 'ur', 'virasat-shield': 'vi', 'arbitrage-detector': 'ar', 'creditclarity': 'cr', 'gridmatrix': 'gr'}
PANE = {k: {theme.TOMATO: 't', theme.PETROL: 'p', theme.MUSTARD: 'm', theme.BOTTLE: 'b'}[theme.BG[v]] for k, v in SCENE.items()}   # the strip of colour in a note matches its project


class Tok:
    """the parts of one small object, each centred on 0,0. 1 unit = 1 px of a note"""
    def __init__(s, sc, name): s.sc, s.name, s.m = sc, name, json.load(open(R + 'tk.json'))[name]; s.box = {}

    def im(s, k, shadow=True, q=56, px=1.55):
        im = Image.open(R + f'tk~{s.name}~{k}.png').convert('RGBA'); u = s.m['u'] * 100 / im.width; bx = im.getchannel('A').point(lambda a: 255 if a > 5 else 0).getbbox(); c = im.crop(bx)
        x, y, w, h = bx[0] * u - s.m['u'] * 50, bx[1] * u - s.m['u'] * 50, c.width * u, c.height * u; s.box[k] = (x, y, w, h); o = ''
        if shadow:   # a soft shadow on the glass, a few hundred bytes
            z = 4; g = Image.new('L', (round((w + 40) / z), round((h + 40) / z)), 0); g.paste(c.getchannel('A').resize((max(1, round(w / z)), max(1, round(h / z)))), (round(20 / z), round(20 / z))); g = g.filter(ImageFilter.GaussianBlur(1.7)).point(lambda a: int(a * .5)); d = Image.new('RGBA', g.size, (6, 8, 9, 0)); d.putalpha(g)
            o = f'<image href="{webp(d, 40)}" x="{n(x - 14)}" y="{n(y - 11)}" width="{n(w + 40)}" height="{n(h + 40)}" preserveAspectRatio="none"/>'
        c = c.resize((max(1, round(w * px)), max(1, round(h * px))), Image.LANCZOS); return o + f'<image href="{webp(c, q)}" x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" preserveAspectRatio="none"/>'

    def spin(s, times, px, q=62):
        """rendered turn: frames sit side by side in one strip and a window steps along it. times = [(second, frame)]"""
        F = [Image.open(R + f'tk~{s.name}~{i:02d}.png').convert('RGBA') for i in range(0, s.m['n'], 2)]; N = len(F); b = [f.getchannel('A').point(lambda a: 255 if a > 5 else 0).getbbox() for f in F]; bx = (min(q_[0] for q_ in b), min(q_[1] for q_ in b), max(q_[2] for q_ in b), max(q_[3] for q_ in b))
        u = s.m['u'] * 100 / F[0].width; w, h = (bx[2] - bx[0]) * u, (bx[3] - bx[1]) * u; a, e = round(w * px), round(h * px); strip = Image.new('RGBA', (a * N, e)); [strip.paste(f.crop(bx).resize((a, e), Image.LANCZOS), (i * a, 0)) for i, f in enumerate(F)]
        g = s.sc.an(f'<image href="{webp(strip, q)}" width="{n(w * N)}" height="{n(h)}" preserveAspectRatio="none"/>', [(t, {'x': -f * w}) for t, f in times], ease='step-end'); return put(bx[0] * u - s.m['u'] * 50, bx[1] * u - s.m['u'] * 50, s.sc.clip(g, RECT(.5, 0, w - 1, h)))


put = lambda x, y, g, k=1: f'<g transform="translate({n(x)} {n(y)})' + (f' scale({n(k)})' if k != 1 else '') + f'">{g}</g>'
OUT_, IN_, IO = 'cubic-bezier(.2,.8,.3,1)', 'cubic-bezier(.6,0,.9,.4)', 'ease-in-out'


def flip(s, a, b, t0, t1, w=.16):
    """one side turns into the other at t0 and back at t1"""
    return (s.an(a, [(0, {'sx': 1, 'sy': 1}), (t0, {'sx': 1, 'e': IN_}), (t0 + w, {'sx': 0}), (t1 + w, {'sx': 0, 'e': OUT_}), (t1 + 2 * w, {'sx': 1})])
            + s.an(b, [(0, {'sx': 0, 'sy': 1}), (t0 + w, {'sx': 0, 'e': OUT_}), (t0 + 2 * w, {'sx': 1}), (t1, {'sx': 1, 'e': IN_}), (t1 + w, {'sx': 0})]))


# ---- what each object does. Every function returns the drawing and sets the loop length and the resting second
def t_about(s, k):
    """a medal, still swinging"""
    s.loop(3.6, .9); return put(0, -58, s.an(put(0, 58, k.im('medal')), [(0, {'r': -9, 'e': IO}), (1.8, {'r': 9, 'e': IO}), (3.6, {'r': -9})]))
def t_nf(s, k):
    """the lens finds the packet that does not belong"""
    s.loop(5, 2.4); e = 'cubic-bezier(.5,0,.2,1)'
    return put(-2, 0, k.im('pk') + s.an(k.im('bad'), [(0, {'s': 1}), (1.35, {'s': 1, 'e': OUT_}), (1.6, {'s': 1.32}), (3.7, {'s': 1.32, 'e': IO}), (3.95, {'s': 1})]) + s.an(CIRC(0, 0, 27, fill='#FFFFFF', fill_opacity='.2') + k.im('lens'), [(0, {'x': -34, 'y': 4}), (.7, {'x': -34, 'y': 4, 'e': e}), (1.4, {'x': 0, 'y': 0}), (3.8, {'x': 0, 'y': 0, 'e': e}), (4.6, {'x': -34, 'y': 4})]))
def t_ts(s, k):
    """the lock stays shut, the grade goes from F to A"""
    s.loop(5.4, 3.4); return put(-9, -2, k.im('lock')) + put(28, 34, flip(s, k.im('F'), k.im('A'), 2, 5))
def t_au(s, k):
    """one record is changed, and the chain shows it"""
    s.loop(4.6, 3); j = s.an(s.show(k.im('ok'), [(0, 1.7), (4.3, s.T)]) + s.show(k.im('bad'), [(1.7, 4.3)]), [(0, {'x': 0}), (1.7, {'x': 0}), (1.76, {'x': -4}), (1.83, {'x': 4}), (1.9, {'x': -3}), (1.97, {'x': 2}), (2.05, {'x': 0})]); return j
def t_rn(s, k):
    """the eye keeps watch"""
    s.loop(5.2, 1.6); e = 'cubic-bezier(.3,0,.1,1)'; ir = s.an(k.im('iris', False), [(0, {'x': 0}), (.8, {'x': 0, 'e': e}), (1, {'x': -13}), (2.1, {'x': -13, 'e': e}), (2.35, {'x': 13}), (3.5, {'x': 13, 'e': e}), (3.7, {'x': 0})])
    return s.an(k.im('eye') + ir, [(0, {'sx': 1, 'sy': 1}), (4.2, {'sy': 1}), (4.29, {'sy': .1}), (4.4, {'sy': 1}), (4.52, {'sy': 1}), (4.6, {'sy': .1}), (4.72, {'sy': 1})])
def t_cv(s, k):
    """the bug is caught and pinned down"""
    s.loop(4.8, 3); w = [(0, {'r': 0})] + [(.15 * i, {'r': (6 if i % 2 else -6)}) for i in range(1, 11)] + [(1.72, {'r': 0}), (4.4, {'r': 0})]
    return s.an(k.im('bug'), w) + s.an(k.im('pin', False), [(0, {'y': -120}), (1.45, {'y': -120, 'e': IN_}), (1.68, {'y': 4}), (1.76, {'y': 0}), (4.2, {'y': 0, 'e': IN_}), (4.5, {'y': -120})])
def t_ur(s, k):
    """the hook swings in and bounces off"""
    s.loop(4.2, 1.3); hit = 2; sh = s.an(k.im('shield'), [(0, {'s': 1}), (hit, {'s': 1}), (hit + .07, {'s': .92, 'e': OUT_}), (hit + .3, {'s': 1.05}), (hit + .5, {'s': 1})])
    return put(-4, 0, sh) + s.an(k.im('hook', False), [(0, {'x': 46, 'y': -110, 'r': 0, 'e': OUT_}), (.8, {'x': 46, 'y': -22, 'r': -8, 'e': IO}), (1.3, {'x': 46, 'y': -26, 'r': 9, 'e': IO}), (1.75, {'x': 48, 'y': -24, 'r': -6, 'e': IN_}), (hit, {'x': 22, 'y': 0, 'r': 14, 'e': OUT_}), (hit + .5, {'x': 92, 'y': -70, 'r': 80})])
def t_vi(s, k):
    """the location is lifted off the photo"""
    s.loop(4.6, .8); return put(0, 8, k.im('photo') + put(14, -2, s.an(k.im('pin'), [(0, {'y': 0, 'o': 1, 'sy': 1, 'sx': 1}), (1.5, {'y': 0, 'sy': 1, 'e': IO}), (1.66, {'y': 0, 'sy': .86, 'e': OUT_}), (1.95, {'y': -46, 'sy': 1.05, 'o': 1}), (2.1, {'y': -62, 'o': 0}), (3.9, {'y': -62, 'o': 0, 'e': IN_}), (4.15, {'y': 0, 'o': 1, 'sy': .9}), (4.3, {'sy': 1})])))
def t_ar(s, k):
    """each trade round the loop leaves one more coin"""
    s.loop(5.4, 4.6); d = 1.4; w = .14; o = []; f = s.id(); s.defs.append(f'<g id="{f}">{k.im("flat")}</g>')
    for i in range(3): t = (i + 1) * d; o.append(s.an(f'<use href="#{f}"/>', [(0, {'y': 8 - 11 * i, 'o': 0}), (t, {'y': 8 - 11 * i, 'o': 0, 'e': IN_}), (t + .05, {'o': 1}), (t + .26, {'y': 44 - 11 * i}), (5.05, {'y': 44 - 11 * i, 'o': 1}), (5.25, {'o': 0})]))
    for i, c in enumerate('edy'):
        a, b = i * d, (i + 1) * d; fr = [(0, {'sx': 1 if i == 0 else 0, 'sy': 1})] + ([(a + w, {'sx': 0, 'e': OUT_}), (a + 2 * w, {'sx': 1})] if i else []) + [(b, {'sx': 1, 'e': IN_}), (b + w, {'sx': 0})] + ([(4.2 + w, {'sx': 0, 'e': OUT_}), (4.2 + 2 * w, {'sx': 1})] if i == 0 else []); o.append(put(0, -25, s.an(k.im(c, False), fr)))
    return ''.join(o)
def t_cr(s, k):
    """a question turns into its answer"""
    s.loop(4.6, 3); return flip(s, k.im('q'), k.im('x'), 1.7, 4.2, .18)
def t_gr(s, k):
    """the sun fills the battery"""
    s.loop(4.8, 3.6); return put(-26, -34, s.an(k.im('sun'), [(0, {'r': 0}), (4.8, {'r': 90})])) + put(0, 6, k.im('batt') + ''.join(s.an(k.im(f'c{i}', False), [(0, {'o': 0}), (.8 + .8 * i, {'o': 0}), (.95 + .8 * i, {'o': 1}), (4.3, {'o': 1}), (4.5, {'o': 0})]) for i in range(3)))
def t_demo(s, k):
    """press play, and the ring runs like a video"""
    s.loop(5, 2.9); r = 84; a, m, b = .35, 2.45, 4.55; st = f'fill="none" stroke="{CREAM}" stroke-width="7"'
    h = lambda sw, x, t0, t1: s.clip(s.an(f'<path d="M0 {-r}A{r} {r} 0 0 {sw} 0 {r}" {st}/>', [(0, {'r': -4}), (t0, {'r': -4}), (t1, {'r': 180})]), RECT(x, -r - 5, r + 5, 2 * r + 10))
    return s.an(h(0, 0, a, m) + h(1, -r - 4.6, m, b), [(0, {'o': 1}), (4.6, {'o': 1}), (4.85, {'o': 0})]) + put(5, 0, s.an(k.im('play'), [(0, {'s': 1, 'e': IN_}), (.14, {'s': .84, 'e': OUT_}), (.42, {'s': 1.05}), (.6, {'s': 1})]))
def t_code(s, k):
    """the brackets open and the slash turns over"""
    s.loop(3.4, 0); f = lambda d: [(0, {'x': 0}), (.6, {'x': 0, 'e': OUT_}), (.85, {'x': 9 * d}), (1.45, {'x': 9 * d, 'e': IN_}), (1.62, {'x': -3 * d}), (1.75, {'x': 0})]
    return s.an(k.im('lt'), f(-1)) + s.an(k.im('gt'), f(1)) + s.an(k.im('sl'), [(0, {'r': 0}), (.6, {'r': 0, 'e': 'cubic-bezier(.5,0,.2,1)'}), (1.6, {'r': 360})])
def t_walk(s, k):
    """the cube turns to its next side"""
    s.loop(2.4, 0); N = k.m['n'] // 2; ez = lambda u: u * u * (3 - 2 * u); tm = []; f0 = -1
    for i in range(41):
        f = round(ez(i / 40) * N) % N
        if f != f0: tm.append((1.2 + .75 * i / 40 if i else 0, f)); f0 = f
    return k.spin(tm, 1.15, 55)
def t_linkedin(s, k):
    """add, then connected"""
    s.loop(5.6, 4); b = put(50, -46, s.an(flip(s, k.im('add'), k.im('yes'), 2, 5.2, .13), [(0, {'x': 70, 'y': -70}), (.6, {'x': 70, 'y': -70, 'e': IN_}), (.9, {'x': 0, 'y': 0}), (4.85, {'x': 0, 'y': 0, 'e': IN_}), (5.1, {'x': 70, 'y': -70})]))
    return s.an(k.im('in'), [(0, {'r': 0}), (.9, {'r': 0}), (.97, {'r': -5, 'e': OUT_}), (1.2, {'r': 2}), (1.4, {'r': 0})]) + b
def t_resume(s, k):
    """a pen writes the page"""
    s.loop(6, 4.6); o = k.im('page'); pen = [(0, {'x': 34, 'y': -30, 'e': IO})]; t = .5
    for i in range(4):
        g = k.im(f'l{i}', False); x, y, w, h = k.box[f'l{i}']; d = .28 + w / 160; o += put(x, 0, s.an(put(-x, 0, g), [(0, {'sx': 0, 'sy': 1}), (t, {'sx': 0}), (t + d, {'sx': 1}), (5.6, {'sx': 1}), (5.8, {'sx': 0})])); pen += [(t, {'x': x, 'y': y + h / 2}), (t + d, {'x': x + w, 'y': y + h / 2, 'e': IO})]; t += d + .2
    pen += [(t + .25, {'x': 34, 'y': -30}), (6, {'x': 34, 'y': -30})]; return o + s.an(k.im('pen', False), pen)
def t_portfolio(s, k):
    """the room turns to show both walls"""
    s.loop(6, 0); N = (k.m['n'] + 1) // 2; ez = lambda u: u * u * (3 - 2 * u); tm = [(0, 0)]; f0 = 0
    for t0, up in ((1.8, 1), (4.8, 0)):
        for i in range(61):
            f = round((ez(i / 60) if up else 1 - ez(i / 60)) * (N - 1))
            if f != f0: tm.append((t0 + .9 * i / 60, f)); f0 = f
    return k.spin(tm, .9, 40)


def token(s, name, x, y, k=1): return put(x, y, globals()['t_' + name](s, Tok(s, {'walk': 'cube', 'portfolio': 'room'}.get(name, name))), k)


def gl(v):
    ph = v.endswith('-phone'); b = v.removesuffix('-phone'); k = v
    if b in NOTES:
        hd = b not in ('about', 'net-forensics', 'tunnelscope'); lines = wrap(NOTES[b][1], 'body', 29, 382); need = 52 * hd + 38 * len(lines) + 56
        k = (f'note-phone-{next(i for i, h in enumerate((300, 370, 440)) if need <= h)}' if ph else 'note-full' if b == 'about' else 'note-long' if b in LONG else 'note') + '-' + PANE[b]
    s = Scene('gl', k, 7, 0, q=58); s.k = 1; s.r = s.m['views'][k]['r']; o = s.body; W, H = s.W, s.H
    T = lambda t, x, y, size, f='body', c=CREAM if k.endswith('-m') else SOFT, a='start': o.append(s.tx(t, x, y, size, f, c, a, d=1))
    if b in KEYS: T(KEYS[b][0], 236, 98, 39, 'pixel', CREAM); T(KEYS[b][1], 237, 141, 28.5); o.append(token(s, b, 101, 101 if b != 'portfolio' else 98, .88 if b == 'portfolio' else .92))
    elif b in BTN: T(BTN[b], W / 2, 222, 35, 'bold', CREAM, 'middle'); o.append(token(s, b, W / 2, 94, {'walk': 1.02, 'demo': .84, 'code': 1}[b]))
    else:
        t, tx = NOTES[b]
        if ph:
            y = (H - (52 * hd + 38 * len(lines))) / 2 + (34 if hd else 29)
            if hd: T(t, 44, y, 40, 'bold', CREAM); y += 50
            for l in lines: T(l, 44, y, 29); y += 38
            o.append(token(s, SCENE[b] if b != 'about' else 'about', W - 86, H / 2, 1.4))
        else:
            fs, lh = (16, 21) if hd else (17, 24); ls = wrap(tx, 'body', fs, W - 24 - 126)
            while len(ls) > 3 and fs > 14.6: fs -= .25; lh = fs * 1.34; ls = wrap(tx, 'body', fs, W - 24 - 126)
            y = (H - (28 * hd + lh * len(ls))) / 2 + 18; assert len(ls) < 4, (b, ls)
            if hd: T(t, 24, y, 20, 'bold', CREAM); y += 26
            for l in ls: T(l, 24, y, fs); y += lh
            o.append(token(s, SCENE[b] if b != 'about' else 'about', W - 58, H / 2, .72 if b == 'about' else .98))
    return s


ALL = {'he': 'dp', 'nf': 'dp', 'ts': 'dp', 'au': 'p', 'rn': 'p', 'cv': 'p', 'ur': 'p', 'vi': 'p', 'ar': 'p', 'cr': 'p', 'gr': 'p', 'kb': 'd', 'kp': 'p', 'gh': 'dp',
       'ab': 'd', 'ap': 'p', 'gl': [*KEYS, *BTN, *NOTES, *(k + '-phone' for k in NOTES)]}
OUTN = {'he': 'room', 'nf': 'net-forensics', 'ts': 'tunnelscope', 'au': 'aura-cv', 'rn': 'raksha-netra', 'cv': 'cve-explainer', 'ur': 'url-shield', 'vi': 'virasat-shield', 'ar': 'arbitrage-detector', 'cr': 'creditclarity', 'gr': 'gridmatrix', 'kb': 'tech-stack', 'kp': 'tech-stack-phone', 'gh': 'contributions', 'ab': 'about', 'ap': 'about-phone'}


def glass_name(v): b = v.removesuffix('-phone'); return ('contact-' + v if b in KEYS else 'button-' + v if b in BTN else v.replace(b, b + '-notes') if b in NOTES else v)


def job(a):
    name, v, out, at = a; global AT; AT = at; s = globals()[name](v); fn = glass_name(v) if name == 'gl' else OUTN[name] + ('-phone' if v == 'p' and len(ALL[name]) > 1 else ''); r = []
    import gzip
    for sfx, anim in (((('', True), ('-still', False)) if s.css else (('', False),)) if at is None else ((f'@{at:g}', False),)):
        t = s.svg(anim); open(f'{out}/{fn}{sfx}.svg', 'w', encoding='utf8', newline='\n').write(t); r.append((fn + sfx, len(t) / 1024, len(gzip.compress(t.encode(), 6)) / 1024))
    return r, round(getattr(s, 'bottom', 0)), round(getattr(s, 'T', 0), 2)


if __name__ == '__main__':
    av = sys.argv[1:]; at = None
    if '--at' in av: i = av.index('--at'); at = [float(x) for x in av[i + 1].split(',')]; del av[i:i + 2]
    out = av[0]; os.makedirs(out, exist_ok=True); want = av[1:]
    jobs = [(k, v, out, t) for k, vs in ALL.items() for v in vs if not want or k in want or f'{k}_{v}' in want for t in (at or [None])]
    with ProcessPoolExecutor(max_workers=min(4, len(jobs))) as ex:
        tot = 0
        for r, b, T in ex.map(job, jobs):
            for f, raw, gz in r: print(f'{f:28s} {raw:7.0f} KB  gz {gz:6.0f} KB   text ends y={b}  loop {T}s'); tot += gz
        print('total gz', round(tot), 'KB')
