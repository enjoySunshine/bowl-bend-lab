#!/usr/bin/env python3
"""纯 Python 直接光栅化舞台示意图 -> PNG（FreeType 文字，数值四位小数）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify import P, bez, dbez, osculating, golden, curvature, bisect  # noqa: E402
from raster import Canvas, FTFont as Font, write_png  # noqa: E402

# ---- 曲线数据 ----
t_k = golden(curvature, 0.20, 0.30)
K = bez(t_k)
C, r = osculating(t_k)
t_h = bisect(lambda t: dbez(t)[1], 0.30, 0.36)
t_v = bisect(lambda t: dbez(t)[1], 0.52, 0.60)
H, V = bez(t_h), bez(t_v)

# ---- 配色 ----
INK = (31, 41, 51, 255)
ROPE = (11, 110, 153, 255)
BOWL = (192, 57, 43, 255)
CTRL = (123, 135, 148, 255)
HILLC = (142, 68, 173, 255)
VALC = (63, 125, 63, 255)
BG = (251, 250, 246, 255)
LIGHT = (251, 250, 246, 255)

# ---- 坐标映射 ----
X0, X1 = -0.5, 8.8
Y0, Y1 = -2.8, 6.6
W, HGT = 1480, 900
ML, MR, MT, MB = 360, 40, 170, 60
pw, ph = W - ML - MR, HGT - MT - MB
sx = pw / (X1 - X0)
sy = ph / (Y1 - Y0)


def X(x):
    return ML + (x - X0) * sx


def Y(y):
    return MT + (Y1 - y) * sy


cvs = Canvas(W, HGT, BG)
fb = Font("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
fm = Font("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
fs = Font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)

# ---- 左侧信息面板：四行单子 ----
fb.draw(cvs, 28, 46, "Bowl on the sharpest bend", INK)
fs.draw(cvs, 28, 72, "(osculating circle of the cable)", CTRL)
panel = [
    ("KISS  K", f"({K[0]:.4f}, {K[1]:.4f})", INK),
    ("CENTRE C", f"({C[0]:.4f}, {C[1]:.4f})", BOWL),
    ("RADIUS r", f"{r:.4f}", BOWL),
    ("HILLTOP H", f"({H[0]:.4f}, {H[1]:.4f})", HILLC),
]
py0 = 116
for i, (name, val, col) in enumerate(panel):
    yy = py0 + i * 34
    fm.draw(cvs, 28, yy, name, col)
    fm.draw(cvs, 140, yy, val, INK)
fs.draw(cvs, 28, py0 + 4 * 34 + 6,
        f"VALLEY V ({V[0]:.4f}, {V[1]:.4f})", VALC)
notes = [
    "Open circles = pull points",
    "P1(1,5), P2(2,-2); not on cable.",
    "End (8,6) is the global highest.",
    "Bowl touches cable only at KISS.",
    "Centre cross sits below the cable.",
    "Hilltop & end are outside the bowl.",
]
for i, t in enumerate(notes):
    fs.draw(cvs, 28, py0 + 4 * 34 + 40 + i * 24, t, CTRL)

# ---- 控制多边形（虚线）----
cvs.polyline([(X(p[0]), Y(p[1])) for p in P], CTRL, 1.4, dash=(7, 6))

# ---- 灯碗 ----
ccx, ccy = X(C[0]), Y(C[1])
cvs.circle(ccx, ccy, r * sx, BOWL, 2.6)
cvs.line(ccx, ccy, X(K[0]), Y(K[1]), BOWL, 1.6, dash=(4, 4))  # 短棍
cvs.cross(ccx, ccy, 11, BOWL, 2.4)  # 圆心十字

# ---- 吊索 ----
rope = [bez(i / 120.0) for i in range(121)]
cvs.polyline([(X(p[0]), Y(p[1])) for p in rope], ROPE, 3.4)

# ---- 四个拉点：空心圈 ----
labels = ["P0 start (0,0)", "P1 pull (1,5)", "P2 pull (2,-2)", "P3 end (8,6)"]
offs = [(-10, 30), (-14, -16), (-14, 32), (16, -12)]
for p, lb, (ox, oy) in zip(P, labels, offs):
    px, py = X(p[0]), Y(p[1])
    cvs.circle(px, py, 7, CTRL, 2.2, fill=LIGHT)
    fs.draw(cvs, px + ox, py + oy, lb, CTRL)

# ---- 吻点：实心 ----
kx, ky = X(K[0]), Y(K[1])
cvs.disc(kx, ky, 8, INK)
fm.draw(cvs, kx - 172, ky - 16, f"kiss ({K[0]:.4f}, {K[1]:.4f})", INK)

# ---- 圆心 / 半径 ----
fs.draw(cvs, ccx - 30, ccy + 58, f"centre ({C[0]:.4f}, {C[1]:.4f}) below cable", BOWL)
fs.draw(cvs, ccx - 86, ccy - 20, f"r = {r:.4f}", BOWL)

# ---- 包顶：小圆（碗外、吻点右上方）----
hpx, hpy = X(H[0]), Y(H[1])
cvs.circle(hpx, hpy, 7, HILLC, 2.4, fill=LIGHT)
# 引线：从包顶小圆向右上
cvs.line(hpx + 6, hpy - 6, hpx + 26, hpy - 40, HILLC, 1.2)
fs.draw(cvs, hpx + 30, hpy - 44, f"hilltop ({H[0]:.4f}, {H[1]:.4f})", HILLC)
fs.draw(cvs, hpx + 30, hpy - 24, "outside bowl", HILLC)

# ---- 低谷 ----
vpx, vpy = X(V[0]), Y(V[1])
cvs.circle(vpx, vpy, 6, VALC, 2.0, fill=LIGHT)
fs.draw(cvs, vpx + 14, vpy + 28, f"valley ({V[0]:.4f}, {V[1]:.4f})", VALC)

# ---- 底部视线说明 ----
fs.draw(
    cvs, ML, HGT - 22,
    "Stage-left to stage-right: rise -> sharpest bend (kiss) -> hilltop -> "
    "down through valley -> climb to end (8,6). No second bowl on the right.",
    CTRL,
)

out = "/workspace/.local/bowl-bend/out/bowl-bend.png"
write_png(out, cvs.buf, W, HGT)
print("wrote", out, W, "x", HGT)
