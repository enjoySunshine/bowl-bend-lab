#!/usr/bin/env python3
"""
零依赖 PNG 绘制工具：
  - RGBA 缓冲、直线（Xiaolin Wu 抗锯齿）、圆、多边形、虚线
  - 极简 TrueType 字形光栅化（quadratic glyf 轮廓 + 扫描线填充）
仅依赖标准库 zlib/struct。
"""
import math
import struct
import zlib


# ----------------------------- PNG 输出 -----------------------------
def write_png(path, buf, w, h):
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter type 0
        raw.extend(buf[y * w * 4:(y + 1) * w * 4])

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ----------------------------- 画布 -----------------------------
class Canvas:
    def __init__(self, w, h, bg=(251, 250, 246, 255)):
        self.w, self.h = w, h
        self.buf = bytearray(bg) * (w * h)

    def _blend(self, x, y, cov, color):
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        a = color[3] * cov
        if a <= 0:
            return
        i = (y * self.w + x) * 4
        sa = a / 255.0
        for k in range(3):
            self.buf[i + k] = round(color[k] * sa + self.buf[i + k] * (1 - sa))
        self.buf[i + 3] = 255

    def line(self, x0, y0, x1, y1, color, width=1.0, dash=None):
        """width 像素宽；dash=(on,off) 像素模式"""
        x0, y0, x1, y1 = float(x0), float(y0), float(x1), float(y1)
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        if length == 0:
            return
        ux, uy = dx / length, dy / length
        nx, ny = -uy, ux
        half = width / 2.0
        # 沿法线扫若干条抗锯齿线，近似粗线
        steps = max(1, int(math.ceil(half * 2)))
        for s in range(steps + 1):
            off = -half + (half * 2 * s / steps) if steps else 0.0
            self._wu_line(x0 + nx * off, y0 + ny * off, x1 + nx * off, y1 + ny * off,
                          color, length, ux, uy, dash)

    def _wu_line(self, x0, y0, x1, y1, color, length, ux, uy, dash):
        """Xiaolin Wu，带虚线（按弧长）"""
        steep = abs(y1 - y0) > abs(x1 - x0)
        if steep:
            x0, y0, x1, y1 = y0, x0, y1, x1
        if x0 > x1:
            x0, x1 = x1, x0
            y0, y1 = y1, y0
        dx = x1 - x0
        dy = y1 - y0
        grad = dy / dx if dx else 0.0

        def plot(ix, iy, c, arclen):
            if dash is not None:
                on, off = dash
                if (arclen % (on + off)) > on:
                    return
            if steep:
                self._blend(iy, ix, c, color)
            else:
                self._blend(ix, iy, c, color)

        # 端点
        xend = math.floor(x0 + 0.5)
        yend = y0 + grad * (xend - x0)
        xgap = 1.0 - (x0 + 0.5) % 1
        ix = xend
        iy = math.floor(yend)
        arc0 = math.hypot((ix - x0), (yend - y0))
        plot(ix, iy, (1 - (yend % 1)) * xgap, arc0)
        plot(ix, iy + 1, (yend % 1) * xgap, arc0)
        intery = yend + grad

        xend1 = math.floor(x1 + 0.5)
        yend1 = y1 + grad * (xend1 - x1)
        xgap1 = (x1 + 0.5) % 1
        arc1base = math.hypot((xend1 - x0), (yend1 - y0))
        plot(xend1, math.floor(yend1), (1 - (yend1 % 1)) * xgap1, arc1base)
        plot(xend1, math.floor(yend1) + 1, (yend1 % 1) * xgap1, arc1base)

        for x in range(ix + 1, xend1):
            fy = math.floor(intery)
            frac = intery - fy
            arc = math.hypot((x - x0), (intery - y0))
            plot(x, fy, 1 - frac, arc)
            plot(x, fy + 1, frac, arc)
            intery += grad

    def polyline(self, pts, color, width=1.0, dash=None, closed=False):
        n = len(pts)
        for i in range(n - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], color, width, dash)
        if closed:
            self.line(pts[-1][0], pts[-1][1], pts[0][0], pts[0][1], color, width, dash)

    def circle(self, cx, cy, r, color, width=2.0, fill=None, dash=None):
        # 轮廓：很多短直线段
        nseg = max(48, int(r * 2))
        pts = [(cx + r * math.cos(2 * math.pi * i / nseg),
                cy + r * math.sin(2 * math.pi * i / nseg)) for i in range(nseg + 1)]
        if fill is not None:
            self._fill_polygon(pts, fill)
        self.polyline(pts, color, width, dash)

    def disc(self, cx, cy, r, color):
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                d = math.hypot(x - cx, y - cy)
                if d <= r:
                    cov = min(1.0, r - d + 0.5)
                    self._blend(x, y, cov, color)

    def cross(self, cx, cy, half, color, width=2.0):
        self.line(cx - half, cy, cx + half, cy, color, width)
        self.line(cx, cy - half, cx, cy + half, color, width)

    def _fill_polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(max(0, int(math.floor(min(ys)))), min(self.h, int(math.ceil(max(ys))) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (y - ay) / (by - ay) * (bx - ax))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(max(0, int(xs[j])), min(self.w - 1, int(xs[j + 1])) + 1):
                    self._blend(x, y, 1.0, color)


# ----------------------------- FreeType 文字渲染 -----------------------------
import ctypes
import ctypes.util


class _FTBitmap(ctypes.Structure):
    _fields_ = [
        ("rows", ctypes.c_int),
        ("width", ctypes.c_int),
        ("pitch", ctypes.c_int),
        ("buffer", ctypes.c_void_p),
        ("num_grays", ctypes.c_short),
        ("pixel_mode", ctypes.c_ubyte),
        ("palette_mode", ctypes.c_ubyte),
    ]


# 结构偏移由 gcc offsetof 实测（64 位）：
#   FT_FaceRec.glyph            = 152
#   FT_GlyphSlotRec.bitmap      = 152
#   FT_GlyphSlotRec.bitmap_left = 192
#   FT_GlyphSlotRec.bitmap_top  = 196
#   FT_GlyphSlotRec.advance     = 128 (FT_Vector, 26.6 固定点)
_FACE_GLYPH_OFF = 152
_SLOT_BITMAP_OFF = 152
_SLOT_LEFT_OFF = 192
_SLOT_TOP_OFF = 196
_SLOT_ADVANCE_OFF = 128
FT_LOAD_RENDER = 4
FT_RENDER_MODE_NORMAL = 0


class FTFont:
    """通过系统 FreeType 渲染文字到 Canvas（灰度位图 alpha 融合）。"""

    _lib = None
    _ft = None

    def __init__(self, path, px):
        if FTFont._ft is None:
            FTFont._ft = ctypes.CDLL(ctypes.util.find_library("freetype"))
            FTFont._lib = ctypes.c_void_p()
            FTFont._ft.FT_Init_FreeType(ctypes.byref(FTFont._lib))
        self.ft = FTFont._ft
        self.px = px
        self.face = ctypes.c_void_p()
        rc = self.ft.FT_New_Face(FTFont._lib, path.encode("utf-8"), 0, ctypes.byref(self.face))
        if rc:
            raise OSError("FT_New_Face failed: %d" % rc)
        # char_size 用 1/64 点；72dpi 下 1 点 = 1 像素
        self.ft.FT_Set_Char_Size(self.face, 0, int(px * 64), 72, 72)
        self._cache = {}

    def _slot(self):
        return ctypes.c_void_p.from_address(self.face.value + _FACE_GLYPH_OFF).value

    def _glyph(self, ch):
        if ch in self._cache:
            return self._cache[ch]
        gid = self.ft.FT_Get_Char_Index(self.face, ord(ch))
        rc = self.ft.FT_Load_Glyph(self.face, gid, FT_LOAD_RENDER)
        if rc:
            self._cache[ch] = None
            return None
        slot = self._slot()
        bm = _FTBitmap.from_address(slot + _SLOT_BITMAP_OFF)
        left = ctypes.c_int.from_address(slot + _SLOT_LEFT_OFF).value
        top = ctypes.c_int.from_address(slot + _SLOT_TOP_OFF).value
        adv = ctypes.c_long.from_address(slot + _SLOT_ADVANCE_OFF).value / 64.0
        buf = ctypes.string_at(bm.buffer, bm.rows * abs(bm.pitch)) if bm.buffer else b""
        rec = (bm.rows, bm.width, bm.pitch, left, top, adv, buf)
        self._cache[ch] = rec
        return rec

    def text_width(self, s):
        return sum((self._glyph(ch) or (0, 0, 0, 0, 0, 0.0, b""))[5] for ch in s)

    def draw(self, cvs, x, y, s, color):
        """x,y 为基线左端点（像素）。"""
        pen = float(x)
        for ch in s:
            rec = self._glyph(ch)
            if rec is not None:
                rows, width, pitch, left, top, adv, buf = rec
                ox = int(round(pen + left))
                oy = int(round(y - top))  # 顶边像素行
                for r in range(rows):
                    row_start = r * pitch
                    for c in range(width):
                        cov = buf[row_start + c] / 255.0
                        if cov > 0:
                            cvs._blend(ox + c, oy + r, cov, color)
            pen += rec[5] if rec else self.px * 0.5
        return pen


# 兼容旧名
TTFont = FTFont
