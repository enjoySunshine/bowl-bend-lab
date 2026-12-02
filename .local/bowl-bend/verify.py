#!/usr/bin/env python3
"""
灯碗 / 吊索核验脚本（纯标准库）。

吊索：以四个拉点 P0..P3 为控制点的三次贝塞尔曲线。
  P0=(0,0)  P1=(1,5)  P2=(2,-2)  P3=(8,6)
注意 P1、P2 只是拉点，不落在索上。

核验项：
  1) 曲率最大点（最急的一弯）= 吻点 K
  2) K 处密切圆：圆心 C、半径 r = 1/曲率
  3) 小山包包顶 H：x 局部极大（y'(t)=0 的第一个解）
  4) 低谷 V：x 局部极小（y'(t)=0 的第二个解）
  5) 圆只在 K 处贴索（全索到 C 的最小距离唯一且 = r）
  6) 包顶、起点、终点、低谷都在碗外；圆心在索下方
所有输出保留四位小数。
"""
import math

P = [(0.0, 0.0), (1.0, 5.0), (2.0, -2.0), (8.0, 6.0)]


def bez(t):
    """位置"""
    u = 1.0 - t
    b0, b1, b2, b3 = u**3, 3 * u * u * t, 3 * u * t * t, t**3
    x = b0 * P[0][0] + b1 * P[1][0] + b2 * P[2][0] + b3 * P[3][0]
    y = b0 * P[0][1] + b1 * P[1][1] + b2 * P[2][1] + b3 * P[3][1]
    return x, y


def dbez(t):
    """一阶导"""
    u = 1.0 - t
    x = 3 * u * u * (P[1][0] - P[0][0]) + 6 * u * t * (P[2][0] - P[1][0]) + 3 * t * t * (P[3][0] - P[2][0])
    y = 3 * u * u * (P[1][1] - P[0][1]) + 6 * u * t * (P[2][1] - P[1][1]) + 3 * t * t * (P[3][1] - P[2][1])
    return x, y


def ddbez(t):
    """二阶导"""
    u = 1.0 - t
    x = 6 * u * (P[2][0] - 2 * P[1][0] + P[0][0]) + 6 * t * (P[3][0] - 2 * P[2][0] + P[1][0])
    y = 6 * u * (P[2][1] - 2 * P[1][1] + P[0][1]) + 6 * t * (P[3][1] - 2 * P[2][1] + P[1][1])
    return x, y


def curvature(t):
    vx, vy = dbez(t)
    ax, ay = ddbez(t)
    sp2 = vx * vx + vy * vy
    return abs(vx * ay - vy * ax) / (sp2 ** 1.5)


def golden(f, a, b, tol=1e-12):
    """在 [a,b] 上求 f 的极大点（黄金分割）"""
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    c = b - gr * (b - a)
    d = a + gr * (b - a)
    while abs(b - a) > tol:
        if f(c) > f(d):
            b = d
        else:
            a = c
        c = b - gr * (b - a)
        d = a + gr * (b - a)
    return (a + b) / 2.0


def bisect(f, a, b, tol=1e-13):
    fa, fb = f(a), f(b)
    assert fa * fb < 0, f"无根: f({a})={fa}, f({b})={fb}"
    while b - a > tol:
        m = (a + b) / 2.0
        fm = f(m)
        if fa * fm <= 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
    return (a + b) / 2.0


def osculating(t):
    """密切圆圆心与半径"""
    x, y = bez(t)
    vx, vy = dbez(t)
    ax, ay = ddbez(t)
    sp2 = vx * vx + vy * vy
    cross = vx * ay - vy * ax
    # 单位法向（指向曲率中心）: n = (-vy, vx)/|v|，曲率中心在 cross 的符号一侧
    nx, ny = -vy, vx
    if cross < 0:
        nx, ny = -nx, -ny
    rho = sp2 ** 1.5 / abs(cross)
    speed = math.sqrt(sp2)
    cx = x + nx * rho / speed
    cy = y + ny * rho / speed
    return (cx, cy), rho


def dist2_to_curve(cx, cy, n=200001):
    """密集采样求点到索的最小距离，返回 (最小距离, 对应 t)"""
    best = (float("inf"), None)
    for i in range(n):
        t = i / (n - 1)
        x, y = bez(t)
        d2 = (x - cx) ** 2 + (y - cy) ** 2
        if d2 < best[0]:
            best = (d2, t)
    return math.sqrt(best[0]), best[1]


def main():
    # ---- 1. 最急弯：曲率 k(t) 的极大点 ----
    # 先粗扫定位，再黄金分割精修
    grid = [i / 4000 for i in range(4001)]
    kvals = [curvature(t) for t in grid]
    i_max = max(range(len(kvals)), key=lambda i: kvals[i])
    lo = grid[max(0, i_max - 1)]
    hi = grid[min(len(grid) - 1, i_max + 1)]
    t_k = golden(curvature, lo, hi)
    K = bez(t_k)

    # ---- 2. 吻点处密切圆 ----
    C, r = osculating(t_k)
    r_check = math.hypot(K[0] - C[0], K[1] - C[1])

    # ---- 3/4. 包顶与低谷：y'(t)=0 的根 ----
    roots = []
    for i in range(len(grid) - 1):
        a, b = grid[i], grid[i + 1]
        fa = dbez(a)[1]
        fb = dbez(b)[1]
        if fa == 0:
            roots.append(a)
        elif fa * fb < 0:
            roots.append(bisect(lambda t: dbez(t)[1], a, b))
    # 去重
    uniq = []
    for rt in roots:
        if not uniq or abs(rt - uniq[-1]) > 1e-9:
            uniq.append(rt)
    stationary = [(t, bez(t)) for t in uniq]
    # 第一个为包顶（局部高），第二个为低谷（局部低）
    H = stationary[0][1]
    V = stationary[1][1]
    t_h, t_v = stationary[0][0], stationary[1][0]

    # ---- 5. 全索到圆心的最小距离 ----
    dmin, t_dmin = dist2_to_curve(C[0], C[1])

    # ---- 6. 各关键点到圆心距离（与半径比较）----
    pts = {
        "起点 P0": (bez(0.0),),
        "终点 P3": (bez(1.0),),
        "包顶 H": (H,),
        "低谷 V": (V,),
        "拉点 P1(不在索上)": (P[1],),
        "拉点 P2(不在索上)": (P[2],),
    }

    print("=" * 64)
    print("单子（四位小数，误差 < 0.001）")
    print("-" * 64)
    print(f"吻点 K : ({K[0]:.4f}, {K[1]:.4f})   t*={t_k:.6f}")
    print(f"圆心 C : ({C[0]:.4f}, {C[1]:.4f})")
    print(f"半径 r : {r:.4f}   (|C-K| 复核 = {r_check:.6f})")
    print(f"包顶 H : ({H[0]:.4f}, {H[1]:.4f})   t={t_h:.6f}")
    print("=" * 64)
    print(f"低谷 V : ({V[0]:.4f}, {V[1]:.4f})   t={t_v:.6f}")
    print(f"最高点: 终点 P3 = {bez(1.0)}，y={bez(1.0)[1]:.4f} > 包顶 y={H[1]:.4f}")
    print(f"全索到圆心最小距离 = {dmin:.6f}，出现于 t={t_dmin:.6f}（吻点 t*={t_k:.6f}）")
    print(f"圆心在吻点下方？ {C[1] < K[1]}  (Cy={C[1]:.4f} < Ky={K[1]:.4f})")
    print("-" * 64)
    for name, (q,) in pts.items():
        d = math.hypot(q[0] - C[0], q[1] - C[1])
        tag = "碗外" if d > r + 1e-9 else ("碗边" if abs(d - r) <= 1e-9 else "碗内!")
        print(f"{name:14s} ({q[0]:7.4f},{q[1]:7.4f})  距圆心={d:8.4f}  {tag}")
    print("-" * 64)
    # 短棍扫一圈够不到包顶/终点
    for name, q in (("包顶", H), ("终点", P[3]), ("起点", P[0]), ("低谷", V)):
        d = math.hypot(q[0] - C[0], q[1] - C[1])
        print(f"短棍(长{r:.4f})到{name}距离 {d:.4f} -> {'够不到' if d > r else '够得到!'}")

    # ---- 与题目给定值的误差核对 ----
    print("-" * 64)
    given = {
        "吻点": (K, (0.8486, 1.9321)),
        "圆心": (C, (1.1193, 1.3660)),
        "包顶": (H, (1.1852, 2.0000)),
    }
    for name, (got, exp) in given.items():
        ex = abs(got[0] - exp[0])
        ey = abs(got[1] - exp[1])
        ok = ex < 0.001 and ey < 0.001
        print(f"{name} 误差 dx={ex:.6f} dy={ey:.6f}  -> {'OK' if ok else 'FAIL'}")
    er = abs(r - 0.6275)
    print(f"半径 误差 dr={er:.6f} -> {'OK' if er < 0.001 else 'FAIL'}")

    # 输出机读结果供画图脚本使用
    with open("/workspace/.local/bowl-bend/out/values.txt", "w") as f:
        f.write(f"{t_k!r}\n{K!r}\n{C!r}\n{r!r}\n{H!r}\n{V!r}\n{(t_h, t_v)!r}\n")


if __name__ == "__main__":
    main()
