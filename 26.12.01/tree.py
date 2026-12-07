import colorsys
import math
import os
import random
import shutil
import sys
import time

FPS = 60
PITCH = 0.15                                   # 카메라가 내려다보는 각도(라디안)
CP, SP = math.cos(PITCH), math.sin(PITCH)
RAMP = "-=+o0O#%@"
LIGHT = (-0.70, 0.45, 0.55)                    # 카메라 기준 조명 방향 (왼쪽 위 앞)
_n = math.sqrt(sum(v * v for v in LIGHT))
LIGHT = tuple(v / _n for v in LIGHT)
BULBS = [(255, 80, 80), (255, 205, 80), (90, 160, 255), (200, 110, 255), (90, 255, 170), (255, 120, 200)]
MESSAGE = "MERRY CHRISTMAS 2026"
# 트리 단: (바닥 높이, 꼭대기 높이, 반지름)  — 높이 0~1, 반지름 1=맨 아래 단
TIERS = [(0.05, 0.34, 1.00), (0.22, 0.52, 0.82), (0.40, 0.69, 0.64), (0.57, 0.85, 0.45), (0.74, 1.00, 0.27)]


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def mul(c, k):
    return (int(clamp(c[0] * k, 0, 255)), int(clamp(c[1] * k, 0, 255)), int(clamp(c[2] * k, 0, 255)))


def mix(a, b, k):
    return (int(a[0] + (b[0] - a[0]) * k), int(a[1] + (b[1] - a[1]) * k), int(a[2] + (b[2] - a[2]) * k))


def hsv(h, s=1.0, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))


def ease(x):
    return 1 - (1 - clamp(x)) ** 3


def norm(x, y, z):
    d = math.sqrt(x * x + y * y + z * z) or 1.0
    return x / d, y / d, z / d


# ----------------------------------------------------------------- 화면 버퍼
class Screen:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.ch = [[" "] * w for _ in range(h)]
        self.fg = [[(255, 255, 255)] * w for _ in range(h)]
        self.bg = []
        for y in range(h):
            k = y / max(1, h - 1)
            self.bg.append([[4 + 5 * k, 7 + 7 * k, 20 + 12 * k] for _ in range(w)])

    def put(self, x, y, c, fg):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.ch[y][x] = c
            self.fg[y][x] = fg

    def text(self, x, y, s, fg):
        for i, c in enumerate(s):
            self.put(x + i, y, c, fg)

    def glow(self, cx, cy, col, rx, ry, k=1.0):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            if not 0 <= y < self.h:
                continue
            for x in range(int(cx - rx), int(cx + rx) + 1):
                if not 0 <= x < self.w:
                    continue
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if d < 1:
                    f = k * (1 - d) ** 2
                    b = self.bg[y][x]
                    b[0] += col[0] * f
                    b[1] += col[1] * f
                    b[2] += col[2] * f

    def render(self):
        out = []
        for y in range(self.h):
            row = ["\x1b[%d;1H" % (y + 1)]
            pb = pf = None
            for x in range(self.w):
                b = self.bg[y][x]
                bg = (min(255, int(b[0])) >> 2 << 2, min(255, int(b[1])) >> 2 << 2, min(255, int(b[2])) >> 2 << 2)
                if bg != pb:
                    row.append("\x1b[48;2;%d;%d;%dm" % bg)
                    pb = bg
                c = self.ch[y][x]
                if c != " ":
                    fg = self.fg[y][x]
                    if fg != pf:
                        row.append("\x1b[38;2;%d;%d;%dm" % fg)
                        pf = fg
                row.append(c)
            out.append("".join(row))
        return "".join(out) + "\x1b[0m"


# ----------------------------------------------------------------- 장면
class Scene:
    def __init__(self, w, h, seed=11):
        self.w, self.h = w, h
        self.rnd = random.Random(seed)
        r = self.rnd
        self.cx = w // 2
        # --- 레이아웃 (카메라 기울기 때문에 바닥 타원이 아래로 나옴)
        Ht = int(h * 0.92)
        self.star_r = max(4, int(h * 0.075))
        for _ in range(3):
            Rw = max(8, min(int(Ht * 1.3), int(w * 0.46)))
            gz = int(Rw * 0.5 * SP * 1.1) + 1
            base = h - 4 - gz
            Ht = max(10, min(Ht, base - self.star_r * 2 - 1))
        self.Ht, self.Rw, self.base = Ht, Rw, base
        self.kz = Rw * 0.5 * SP                          # 깊이 -> 화면 세로 이동

        self.stars = [(r.randrange(w), r.randrange(h - 3), r.random() * 6.28) for _ in range(int(w * h / 90))]
        self.snow = [[r.random() * w, r.random() * h, 2 + r.random() * 5, r.random() * 6.28]
                     for _ in range(int(w * h / 90))]
        self._build_tree()
        self._build_garland()
        self._build_ground()
        self._build_gifts()
        self._build_star()
        self.bursts, self.next_burst = [], 6.5

    # ---- 지오메트리 -------------------------------------------------
    def _lobe(self, phi, k):
        return 1.0

    def _build_tree(self):
        """3D 원뿔 5단을 칸마다 광선으로 풀어 (깊이, 높이, 법선) 을 미리 계산해 둔다."""
        w, h, cx, base, Rw, Ht = self.w, self.h, self.cx, self.base, self.Rw, self.Ht
        r = self.rnd
        best = {}
        for k, (b_, t_, R) in enumerate(TIERS):
            Rp = R * Rw / 2                              # 물리 반지름(줄 단위)
            hh = (t_ - b_) * Ht
            alpha = Rp * t_ / (t_ - b_)
            beta = Rp / ((t_ - b_) * Ht)
            c = -beta * SP / CP
            A = 1 - c * c
            for sy in range(max(0, base - Ht - 6), min(h, base + int(Rw * 0.5 * SP * 1.5) + 4)):
                v = base - sy
                a = alpha - beta * v / CP
                if a <= 0:
                    continue
                dmax = int(2 * a / math.sqrt(A)) + 1
                for dx in range(-dmax, dmax + 1):
                    sx = cx + dx
                    if not 0 <= sx < w:
                        continue
                    xr = dx / 2.0
                    disc = a * a - A * xr * xr
                    if disc < 0:
                        continue
                    z = (a * c + math.sqrt(disc)) / A
                    rho = a + c * z
                    if rho < 0:
                        continue
                    yr = (v + z * SP) / CP
                    y = yr / Ht
                    if not (b_ <= y <= t_):
                        continue
                    zx = z / (Rw / 2)
                    i = sy * w + sx
                    if i in best and best[i][0] >= zx:
                        continue
                    rr = math.hypot(xr, z) or 1.0
                    nx, ny, nz = norm(hh * xr / rr, Rp * 0.6, hh * z / rr)
                    lam0 = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
                    sfrac = (t_ - y) / (t_ - b_)             # 0=꼭대기 1=가지 끝
                    best[i] = (zx, sx, sy, y, lam0, math.atan2(z, xr), k, sfrac, r.random())
        self.cells = list(best.values())
        # 줄기
        self.trunk = []
        for _ in range(int(Ht * 14)):
            a_ = r.random() * 6.283
            y = r.random() * 0.12
            self.trunk.append((0.07 * math.cos(a_), y, 0.07 * math.sin(a_), math.cos(a_), 0.0, math.sin(a_),
                               (120, 78, 42), 2, r.random()))
        self.tree = []

    def _surface_r(self, y, phi):
        best = 0.0
        for k, (b, t, R) in enumerate(TIERS):
            if b <= y <= t:
                best = max(best, R * (t - y) / (t - b) * self._lobe(phi, k))
        return best

    def _build_garland(self):
        """나선으로 감긴 금빛 띠 + 전구 + 큰 장식구."""
        r, Ht = self.rnd, self.Ht
        turns = 4.5
        n = int(turns * self.Rw * 2.4)
        self.garland, self.bulbs, self.baubles = [], [], []
        k_bulb = max(5, int(n / (Ht * 0.9)))
        for i in range(n):
            tau = i / n
            y = 0.07 + 0.86 * tau
            phi = tau * turns * 6.2832
            rad = self._surface_r(y, phi) * 1.04 + 0.015
            x, z = rad * math.cos(phi), rad * math.sin(phi)
            if i % k_bulb == 0:
                self.bulbs.append((tau, x, y, z, BULBS[(i // k_bulb) % len(BULBS)], i))
            else:
                self.garland.append((tau, x, y, z))
        for i in range(max(8, int(Ht * 0.5))):
            tau = 0.10 + 0.78 * r.random()
            y = 0.07 + 0.86 * tau
            phi = r.random() * 6.2832
            rad = self._surface_r(y, phi) * 1.06 + 0.02
            self.baubles.append((tau, rad * math.cos(phi), y, rad * math.sin(phi), BULBS[i % len(BULBS)]))
        self.garland.sort()
        self.bulbs.sort()
        self.baubles.sort()

    def _build_ground(self):
        r = self.rnd
        self.ground = []
        for _ in range(int(self.Rw * 20)):
            a = r.random() * 6.2832
            d = 1.55 * math.sqrt(r.random())
            f = clamp(1.0 - (d / 1.55) ** 2.2)
            self.ground.append((d * math.cos(a), 0.0, d * math.sin(a), 0.0, 1.0, 0.0,
                                mul((175, 195, 230), 0.25 + 0.75 * f), 3, r.random()))

    def _build_gifts(self):
        Rw, Ht = self.Rw, self.Ht
        W = max(6, int(Rw * 0.32))
        Hh = max(2, int(Ht * 0.085))
        specs = [  # (각도, 거리, 폭, 높이, 깊이, 몸통색, 리본색, 회전)
            (0.55, 1.12, W, Hh + 1, W, (210, 55, 65), (250, 215, 120), 0.4),
            (2.35, 1.20, W - 1, Hh, W - 1, (65, 125, 225), (240, 242, 255), 1.0),
            (3.85, 1.10, W - 2, Hh - 1 if Hh > 2 else Hh, W - 2, (70, 185, 120), (255, 150, 175), 0.2),
            (5.30, 1.22, W, Hh, W - 2, (235, 190, 75), (215, 55, 65), 0.8),
        ]
        self.gifts = []
        step = 0.5
        for ang, dist, w, h, d, body, rib, yaw in specs:
            gx, gz = dist * math.cos(ang), dist * math.sin(ang)
            ca, sa = math.cos(yaw), math.sin(yaw)
            pts = []

            def add(lx, ly, lz, n, col):
                nx = n[0] * ca - n[2] * sa
                nz = n[0] * sa + n[2] * ca
                wx = lx * ca - lz * sa
                wz = lx * sa + lz * ca
                pts.append((gx + wx / Rw, ly / Ht, gz + wz / Rw, nx, n[1], nz, col, 9 if col == rib else 2, 0.5))

            def ribbon(lx, lz):
                return abs(lx) < 0.9 or abs(lz) < 0.9
            lx = -w / 2
            while lx <= w / 2:                                   # 윗면
                lz = -d / 2
                while lz <= d / 2:
                    add(lx, h, lz, (0, 1, 0), rib if ribbon(lx, lz) else body)
                    lz += step
                lx += step
            for (n, ax) in (((0, 0, 1), 'z+'), ((0, 0, -1), 'z-'), ((1, 0, 0), 'x+'), ((-1, 0, 0), 'x-')):
                u = -(w if ax[0] == 'z' else d) / 2
                span = (w if ax[0] == 'z' else d) / 2
                while u <= span:
                    ly = 0.0
                    while ly <= h:
                        col = rib if abs(u) < 0.9 or abs(ly - h / 2) < 0.7 else body
                        if ax == 'z+':
                            add(u, ly, d / 2, n, col)
                        elif ax == 'z-':
                            add(u, ly, -d / 2, n, col)
                        elif ax == 'x+':
                            add(w / 2, ly, u, n, col)
                        else:
                            add(-w / 2, ly, u, n, col)
                        ly += step * 0.6
                    u += step
            for bx in (-1.6, 1.6):                               # 리본 매듭
                add(bx, h + 0.8, 0.0, (0, 1, 0), rib)
                add(bx * 0.6, h + 0.4, 0.0, (0, 1, 0), rib)
            self.gifts.append(pts)

    def _build_star(self):
        R = self.star_r
        verts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = R if i % 2 == 0 else R * 0.45
            verts.append((2 * rr * math.cos(a), rr * math.sin(a)))      # (칸, 줄)  y는 아래쪽이 +
        self.star = []
        step = 0.5
        py = -R - 1.0
        while py <= R + 1.0:
            px = -2 * R - 2
            while px <= 2 * R + 2:
                if self._in(px, py, verts):
                    for zs in (0.012, -0.012):
                        nx, ny, nz = norm(1.1 * px / (2 * R), -1.0 * py / R, zs * 60)
                        self.star.append((px, py, zs, nx, ny, nz))
                px += step * 1.0
            py += step * 0.55

    @staticmethod
    def _in(px, py, poly):
        ins, j = False, len(poly) - 1
        for i in range(len(poly)):
            xi, yi = poly[i]
            xj, yj = poly[j]
            if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi:
                ins = not ins
            j = i
        return ins

    # ---- 렌더링 ----------------------------------------------------
    def _plot(self, pts, cr, sr, Lo, zb, res, dy=0.0, zbias=0.0, n=None):
        w, h, cx, base, Rw, Ht, kz = self.w, self.h, self.cx, self.base, self.Rw, self.Ht, self.kz
        Lx, Ly, Lz = Lo
        for p in (pts if n is None else pts[:n]):
            x, y, z, nx, ny, nz, col, kind, rr = p
            zr = z * cr - x * sr
            sx = cx + int((x * cr + z * sr) * Rw + 0.5 + 100) - 100
            sy = base - int((y + dy) * Ht * CP - zr * kz + 0.5 + 100) + 100
            if 0 <= sx < w and 0 <= sy < h:
                i = sy * w + sx
                zz = zr + zbias
                if zz > zb[i]:
                    zb[i] = zz
                    lam = nx * Lx + ny * Ly + nz * Lz
                    res[i] = (lam, col, kind, rr, y)

    def frame(self, t, dt=1 / FPS, fps=FPS):
        s = Screen(self.w, self.h)
        w, h, cx = self.w, self.h, self.cx
        rot = t * 0.7
        cr, sr = math.cos(rot), math.sin(rot)
        # 조명을 물체 좌표계로 (물체가 돌아도 빛은 고정)
        Lo = (cr * LIGHT[0] - sr * LIGHT[2], LIGHT[1], sr * LIGHT[0] + cr * LIGHT[2])
        self.sky(s, t, dt)
        if t > 6.5:
            self.fireworks(s, t, dt)

        zb = [-99.0] * (w * h)
        res = [None] * (w * h)
        g = ease(t / 3.6)
        s.glow(cx, self.base + 0.5, (190, 205, 235), self.Rw * 1.7, self.kz * 1.9, 0.30)   # 눈 쌓인 바닥
        self._plot(self.trunk, cr, sr, Lo, zb, res)
        # 트리 본체: 미리 계산한 칸 + 회전하는 가지 결 음영
        for (zx, sx, sy, y, lam0, phi_v, k, sf, nz_) in self.cells:
            if y > g:
                continue
            zb[sy * w + sx] = zx
            res[sy * w + sx] = None
            if g < 1 and g - y < 0.025:
                s.put(sx, sy, "#", (235, 248, 238))
                continue
            ridge = math.cos(7 * (phi_v + rot) + 1.9 * k) * 0.16 + math.cos(17 * (phi_v + rot)) * 0.05
            lam = lam0 + ridge
            ao = 0.32 + 0.68 * clamp(sf / 0.62)                # 윗단 아래는 그늘
            sh = clamp((0.20 + 0.85 * max(0.0, lam)) * ao + (nz_ - 0.5) * 0.08)
            if sf > 0.90:                                     # 가지 끝 눈
                s.put(sx, sy, "*" if sh > 0.45 else "+", mul((232, 244, 255), 0.5 + 0.5 * sh))
            else:
                s.put(sx, sy, RAMP[int(sh * 8.99)], (int(16 + 70 * sh), int(58 + 170 * sh), int(38 + 88 * sh)))
        # 선물 (위에서 떨어짐)
        if t > 5.0:
            k = ease((t - 5.0) / 1.0)
            for gp in self.gifts:
                self._plot(gp, cr, sr, Lo, zb, res, dy=(1 - k) * 0.7)
        # 장식
        rv = clamp((t - 2.8) / 3.2)
        gar = [(x, y, z, 0, 1, 0, (255, 205, 90), 5, 0.5) for (tau, x, y, z) in self.garland if tau <= rv and y <= g]
        self._plot(gar, cr, sr, Lo, zb, res, zbias=0.04)
        bulbs = [(x, y, z, 0, 1, 0, col, 7, i * 0.37) for (tau, x, y, z, col, i) in self.bulbs if tau <= rv and y <= g]
        self._plot(bulbs, cr, sr, Lo, zb, res, zbias=0.06)
        baub = [(x, y, z, 0.3, 0.8, 0.5, col, 8, 0.5) for (tau, x, y, z, col) in self.baubles if tau <= rv and y <= g]
        self._plot(baub, cr, sr, Lo, zb, res, zbias=0.06)
        # 별
        star_cells = []
        if t > 3.4:
            ks = ease((t - 3.4) / 0.7)
            yc = 1.0 + 0.40 * self.star_r / self.Ht
            sp = []
            for (px, py, zs, nx, ny, nz) in self.star:
                sp.append((px * ks / self.Rw, yc - py * ks / self.Ht, zs, nx, ny, nz, None, 6, 0.5))
            wob = 0.55 * math.sin(t * 0.8)                      # 정면 유지 + 살짝 흔들림
            Lw = (math.cos(wob) * LIGHT[0] - math.sin(wob) * LIGHT[2], LIGHT[1],
                  math.sin(wob) * LIGHT[0] + math.cos(wob) * LIGHT[2])
            sres = [None] * (w * h)
            szb = [-99.0] * (w * h)
            self._plot(sp, math.cos(wob), math.sin(wob), Lw, szb, sres, zbias=0.05)
            for i, c in enumerate(sres):
                if c is not None:
                    zb[i], res[i] = 50.0, c
            sxc = cx
            syc = self.base - int(yc * self.Ht * CP)
            s.glow(sxc, syc, (255, 190, 60), self.star_r * 3.4, self.star_r * 1.8,
                   0.22 * ks * (0.85 + 0.15 * math.sin(t * 4)))

        # --- 셀 해석 -> 문자/색
        shimmer = int(t * 4)
        for sy in range(h):
            for sx in range(w):
                c = res[sy * w + sx]
                if c is None:
                    continue
                lam, col, kind, rr, y = c
                if kind == 0:                                           # 솔잎
                    if g < 1 and g - y < 0.025:
                        s.put(sx, sy, "#", (235, 248, 238))
                        continue
                    sh = clamp(0.07 + 0.95 * max(0.0, lam) + (rr - 0.5) * 0.08)
                    s.put(sx, sy, RAMP[int(sh * 8.99)],
                          (int(16 + 70 * sh), int(58 + 170 * sh), int(38 + 88 * sh)))
                elif kind == 1:                                         # 가지 끝 눈
                    sh = clamp(0.35 + 0.65 * max(0.0, lam))
                    s.put(sx, sy, "*" if sh > 0.5 else "+", mul((232, 244, 255), 0.55 + 0.45 * sh))
                elif kind == 2:                                         # 선물 몸통/줄기: 텍스트 음영
                    sh = clamp(0.25 + 0.80 * max(0.0, lam))
                    s.put(sx, sy, "=+%#@"[min(4, int(sh * 4.99))], mul(col, 0.45 + 0.75 * sh))
                elif kind == 9:                                         # 리본
                    sh = clamp(0.35 + 0.75 * max(0.0, lam))
                    s.put(sx, sy, "@" if sh > 0.6 else "#", mul(col, 0.6 + 0.55 * sh))
                elif kind == 3:                                         # 바닥 눈
                    s.put(sx, sy, ".:,"[int(rr * 2.99)], col)
                elif kind == 5:                                         # 금빛 띠
                    sh = 0.55 + 0.45 * max(0.0, lam)
                    s.put(sx, sy, "*", mul((255, 205, 90), sh + 0.1))
                elif kind == 7:                                         # 깜빡이는 전구
                    v = 0.5 + 0.5 * math.sin(t * 3.0 + rr * 5)
                    s.put(sx, sy, "@" if v > 0.7 else "O" if v > 0.35 else "o", mul(col, 0.55 + 0.45 * v))
                    s.glow(sx, sy, col, 3.2, 1.6, 0.30 * v)
                elif kind == 8:                                         # 큰 장식구
                    sh = clamp(0.45 + 0.7 * max(0.0, lam))
                    s.put(sx, sy, "@", mul(col, sh))
                    s.glow(sx, sy, col, 3.5, 1.8, 0.16)
                elif kind == 6:                                         # 별: 금빛 문자 음영
                    sh = clamp(0.50 + 0.60 * lam)
                    s.put(sx, sy, "+*#@"[min(3, int(sh * 3.99))], mul((255, 218, 100), 0.65 + 0.5 * sh))

        self.message(s, t)
        return s

    # ---- 배경/연출 --------------------------------------------------
    def sky(self, s, t, dt):
        for x, y, ph in self.stars:
            v = 0.5 + 0.5 * math.sin(t * 1.5 + ph)
            s.put(x, y, "." if v < 0.7 else "+", mul((200, 212, 255), 0.25 + 0.6 * v))
        for f in self.snow:
            f[1] += f[2] * dt
            f[0] += math.sin(t * 0.7 + f[3]) * 1.5 * dt
            if f[1] >= self.h - 2:
                f[0], f[1] = self.rnd.random() * self.w, -1
            s.put(int(f[0]) % self.w, int(f[1]), "*" if f[2] > 4.5 else ".", (230, 236, 252))

    def fireworks(self, s, t, dt):
        if t > self.next_burst:
            self.next_burst = t + 1.0 + self.rnd.random() * 1.2
            bx = self.rnd.randrange(4, self.w - 4)
            by = self.rnd.randrange(4, max(5, int(self.h * 0.42)))
            col = hsv(self.rnd.random(), 0.7, 1.0)
            ps = []
            for i in range(56):
                a = self.rnd.random() * 6.283
                sp = 1.5 + 10 * math.sqrt(self.rnd.random())
                ps.append([bx, by, math.cos(a) * sp * 2, math.sin(a) * sp])
            self.bursts.append([t, col, ps])
        keep = []
        for b in self.bursts:
            age = t - b[0]
            if age > 1.6:
                continue
            keep.append(b)
            k = 1 - age / 1.6
            for p in b[2]:
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                p[3] += 6 * dt
                p[2] *= 0.985
                s.put(int(p[0]), int(p[1]), "*" if k > 0.55 else "+" if k > 0.3 else ".", mul(b[1], 0.3 + k))
                s.glow(int(p[0]), int(p[1]), b[1], 1.8, 1.0, 0.14 * k)
        self.bursts = keep

    def message(self, s, t):
        if t < 9:
            return 0
        spaced = "   ".join(" ".join(wd) for wd in MESSAGE.split())
        if len(spaced) > self.w:
            spaced = MESSAGE
        total = len(MESSAGE.replace(" ", ""))
        n_show = min(total, int((t - 9) / 0.12) + 1)
        x0, y, c = self.cx - len(spaced) // 2, self.h - 3, 0
        for i, ch in enumerate(spaced):
            if ch == " ":
                s.put(x0 + i, y, " ", (0, 0, 0))
                continue
            if c >= n_show:
                break
            col = hsv(c / total + t * 0.1, 0.6, 1.0)
            s.put(x0 + i, y, ch, col)
            s.glow(x0 + i, y, col, 3, 1.4, 0.12)
            c += 1
        return c



# ----------------------------------------------------------------- 입출력
def enable_vt():
    if os.name == "nt":
        os.system("")


class Keyboard:
    def __init__(self):
        self.win = os.name == "nt"
        if not self.win:
            import termios
            import tty
            self.termios, self.fd = termios, sys.stdin.fileno()
            self.old = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)

    def quit_pressed(self):
        if self.win:
            import msvcrt
            while msvcrt.kbhit():
                if msvcrt.getwch().lower() == "q":
                    return True
            return False
        import select
        while select.select([sys.stdin], [], [], 0)[0]:
            if sys.stdin.read(1).lower() == "q":
                return True
        return False

    def close(self):
        if not self.win:
            self.termios.tcsetattr(self.fd, self.termios.TCSADRAIN, self.old)


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("터미널에서 직접 실행해 주세요.")
        return
    enable_vt()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    out, kb = sys.stdout, Keyboard()
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        scene, t0 = None, time.perf_counter()
        last, fps = t0, float(FPS)
        while True:
            now = time.perf_counter()
            dt = max(now - last, 1e-3)
            last = now
            fps = fps * 0.9 + 0.1 / dt
            cols, lines = shutil.get_terminal_size((100, 40))
            w, h = cols - 1, lines
            if w < 40 or h < 24:
                scene = None
                out.write("\x1b[0m\x1b[2J\x1b[H" + "Resize terminal (41x24 minimum)"[:max(0, w)])
                out.flush()
                if kb.quit_pressed():
                    break
                time.sleep(0.1)
                continue
            if scene is None or (scene.w, scene.h) != (w, h):
                scene = Scene(w, h)
                out.write("\x1b[2J")
            out.write(scene.frame(now - t0, dt, fps).render())
            out.flush()
            if kb.quit_pressed():
                break
            spare = 1 / FPS - (time.perf_counter() - now)
            if spare > 0:
                time.sleep(spare)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            kb.close()
        finally:
            out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
            out.flush()


if __name__ == "__main__":
    main()