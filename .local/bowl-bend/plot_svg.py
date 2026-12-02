#!/usr/bin/env python3
"""按舞台描述生成示意图 SVG（纯标准库）。"""
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify import P, bez, dbez, ddbez, osculating, golden, curvature, bisect  # noqa: E402

# ---- 复用 verify 的结果 ----
t_k = golden(curvature, 0.20, 0.30)
K = bez(t_k)
C, r = osculating(t_k)
t_h = bisect(lambda t: dbez(t)[1], 0.30, 0.36)
t_v = bisect(lambda t: dbez(t)[1], 0.52, 0.60)
H, V = bez(t_h), bez(t_v)

# ---- 世界坐标 -> 画布坐标 ----
X0, X1 = -0.5, 8.8
Y0, Y1 = -2.8, 6.6
W, HGT = 1240, 760
ML, MR, MT, MB = 30, 30, 150, 40
pw, ph = W - ML - MR, HGT - MT - MB
sx = pw / (X1 - X0)
sy = ph / (Y1 - Y0)


def X(x):
    return ML + (x - X0) * sx


def Y(y):
    return MT + (Y1 - y) * sy


def pt(p):
    return f"{X(p[0]):.2f},{Y(p[1]):.2f}"


# ---- 索路径（100 段折线，视觉上即弯线）----
rope_pts = [bez(i / 100.0) for i in range(101)]
rope_d = "M " + " L ".join(pt(p) for p in rope_pts)

# 控制点多边形
poly = "M " + " L ".join(pt(p) for p in P)

# 圆心十字
cc = 11  # 十字半长（像素）
cx, cy = X(C[0]), Y(C[1])
cross = f"M {cx-cc},{cy} L {cx+cc},{cy} M {cx},{cy-cc} L {cx},{cy+cc}"

# ---- 组装 SVG ----
INK = "#1f2933"
ROPE = "#0b6e99"
BOWL = "#c0392b"
CTRL = "#7b8794"
HILL = "#8e44ad"
VAL = "#3f7d3f"

parts = []
parts.append(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{HGT}" '
    f'viewBox="0 0 {W} {HGT}" font-family="\'Noto Sans CJK SC\',\'PingFang SC\',\'Microsoft YaHei\',sans-serif">'
)
parts.append('<rect width="100%" height="100%" fill="#fbfaf6"/>')

# 标题与单子
parts.append(f'<text x="{ML}" y="44" font-size="26" font-weight="700" fill="{INK}">灯碗托在最急的一弯（密切圆）</text>')
lines = [
    f"吻点 K ({K[0]:.4f}, {K[1]:.4f})",
    f"圆心 C ({C[0]:.4f}, {C[1]:.4f})",
    f"半径 r {r:.4f}",
    f"包顶 H ({H[0]:.4f}, {H[1]:.4f})",
]
for i, ln in enumerate(lines):
    parts.append(f'<text x="{ML + i*255}" y="92" font-size="19" fill="{INK}">{ln}</text>')
parts.append(
    f'<text x="{ML}" y="122" font-size="15" fill="{CTRL}">'
    f"拉点（空心圈，不在索上）：P1(1,5) P2(2,-2)；低谷 V ({V[0]:.4f},{V[1]:.4f})；终点即最高点 (8,6)</text>"
)

# 控制点多边形（虚线）
parts.append(f'<path d="{poly}" fill="none" stroke="{CTRL}" stroke-width="1.4" stroke-dasharray="7 6"/>')

# 灯碗（先画，索压在上面表示仅一点相吻）
parts.append(
    f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r*sx:.2f}" fill="none" '
    f'stroke="{BOWL}" stroke-width="2.6"/>'
)
# 短棍：圆心 -> 吻点
parts.append(
    f'<line x1="{cx:.2f}" y1="{cy:.2f}" x2="{X(K[0]):.2f}" y2="{Y(K[1]):.2f}" '
    f'stroke="{BOWL}" stroke-width="1.6" stroke-dasharray="4 4"/>'
)
# 圆心十字
parts.append(f'<path d="{cross}" stroke="{BOWL}" stroke-width="2.4"/>')

# 吊索
parts.append(f'<path d="{rope_d}" fill="none" stroke="{ROPE}" stroke-width="3.4" stroke-linecap="round"/>')

# 四个拉点：空心圈
labels = ["P0 起点 (0,0)", "P1 拉点 (1,5)", "P2 拉点 (2,-2)", "P3 终点 (8,6)"]
offs = [(-8, 26), (-10, -14), (-10, 26), (14, -10)]
for p, lb, (ox, oy) in zip(P, labels, offs):
    parts.append(
        f'<circle cx="{X(p[0]):.2f}" cy="{Y(p[1]):.2f}" r="7" fill="#fbfaf6" '
        f'stroke="{CTRL}" stroke-width="2.2"/>'
    )
    parts.append(
        f'<text x="{X(p[0])+ox:.2f}" y="{Y(p[1])+oy:.2f}" font-size="15" fill="{CTRL}">{lb}</text>'
    )

# 吻点：实心
parts.append(f'<circle cx="{X(K[0]):.2f}" cy="{Y(K[1]):.2f}" r="7.5" fill="{INK}"/>')
parts.append(
    f'<text x="{X(K[0])-150:.2f}" y="{Y(K[1])-16:.2f}" font-size="17" font-weight="700" fill="{INK}">'
    f"吻点 ({K[0]:.4f}, {K[1]:.4f}) 实心</text>"
)

# 圆心标注
parts.append(
    f'<text x="{cx+16:.2f}" y="{cy+30:.2f}" font-size="16" fill="{BOWL}">'
    f"圆心 ({C[0]:.4f},{C[1]:.4f}) 十字在弯线下方</text>"
)
parts.append(
    f'<text x="{cx-70:.2f}" y="{cy-14:.2f}" font-size="15" fill="{BOWL}">r = {r:.4f}</text>'
)

# 包顶：小圆（碗外，吻点右上方）
parts.append(
    f'<circle cx="{X(H[0]):.2f}" cy="{Y(H[1]):.2f}" r="7" fill="#fbfaf6" '
    f'stroke="{HILL}" stroke-width="2.4"/>'
)
parts.append(
    f'<text x="{X(H[0])+14:.2f}" y="{Y(H[1])-10:.2f}" font-size="16" fill="{HILL}">'
    f"包顶 ({H[0]:.4f}, {H[1]:.4f}) 小圆在碗外</text>"
)

# 低谷
parts.append(
    f'<circle cx="{X(V[0]):.2f}" cy="{Y(V[1]):.2f}" r="6" fill="#fbfaf6" '
    f'stroke="{VAL}" stroke-width="2"/>'
)
parts.append(
    f'<text x="{X(V[0])+12:.2f}" y="{Y(V[1])+24:.2f}" font-size="15" fill="{VAL}">'
    f"低谷 ({V[0]:.4f}, {V[1]:.4f})</text>"
)

# 视线方向注记：台左 -> 台右
parts.append(
    f'<text x="{ML}" y="{HGT-12:.2f}" font-size="15" fill="{CTRL}">'
    "夜场视线（台左 → 台右）：索离地后很快到最急弯（吻点），再右到包顶，被 P2 拉低过低谷，一路抬到终点 (8,6)；右边高处无第二只碗。</text>"
)

parts.append("</svg>")
out = "/workspace/.local/bowl-bend/out/bowl-bend.svg"
with open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(parts))
print("wrote", out)
