from __future__ import annotations

import math

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QPen

from pylib.pyqt.multi_wave.types import CellRect


def parse_color(c: str, alpha: int | None = None) -> QColor:
    """Parse #RRGGBB / #AARRGGBB / rgba(...) / named color."""
    s = (c or "").strip()
    if s.startswith("rgba(") and s.endswith(")"):
        parts = s[5:-1].split(",")
        if len(parts) == 4:
            r, g, b = (int(float(parts[i].strip())) for i in range(3))
            a = float(parts[3].strip())
            color = QColor(r, g, b, int(max(0, min(255, round(a * 255)))))
            if alpha is not None:
                color.setAlpha(alpha)
            return color
    color = QColor(s)
    if not color.isValid():
        color = QColor("#ffffff")
    if alpha is not None:
        color.setAlpha(alpha)
    return color


def draw_ecg_paper(
    painter: QPainter,
    rect: CellRect,
    px_per_second: float,
    *,
    paper_speed_cm_per_sec: float = 2.5,
    show_mv_caliper: bool = True,
    thin_color: str = "rgba(192,112,112,0.35)",
    thick_color: str = "rgba(192,112,112,0.55)",
    caliper_color: str = "#eeeeee",
) -> None:
    """心电走纸逻辑网格：1 秒宽度 = px_per_second = paper_speed_cm 厘米。"""
    paper_speed = max(0.1, paper_speed_cm_per_sec)
    thin = parse_color(thin_color)
    thick = parse_color(thick_color)
    caliper = parse_color(caliper_color)
    px_per_cm = px_per_second / paper_speed
    mm = max(0.5, px_per_cm / 10.0)
    # 低 zoom 时格子会挤成一片：1mm 太密则只画 5mm/1cm
    min_line_px = 10.0
    if mm >= 3.5:
        line_stride, thick_every = 1, 5
    elif 5 * mm >= min_line_px:
        line_stride, thick_every = 5, 5
    else:
        line_stride = int(math.ceil(min_line_px / mm))
        line_stride = int(math.ceil(line_stride / 5.0) * 5)
        thick_every = line_stride

    left, top, w, h = rect.x, rect.y, rect.w, rect.h
    right = left + w
    bottom = top + h
    v_count = int(math.ceil(w / mm))
    h_count = int(math.ceil(h / mm))

    painter.save()
    for i in range(0, v_count + 1, line_stride):
        x = left + i * mm
        if x > right + 0.5:
            break
        is_thick = i % thick_every == 0
        pen = QPen(thick if is_thick else thin)
        pen.setWidthF(1.0 if is_thick else 0.5)
        pen.setCosmetic(True)
        painter.setPen(pen)
        xx = round(x) + 0.5
        painter.drawLine(QPointF(xx, top), QPointF(xx, bottom))

    for i in range(0, h_count + 1, line_stride):
        y = top + i * mm
        if y > bottom + 0.5:
            break
        is_thick = i % thick_every == 0
        pen = QPen(thick if is_thick else thin)
        pen.setWidthF(1.0 if is_thick else 0.5)
        pen.setCosmetic(True)
        painter.setPen(pen)
        yy = round(y) + 0.5
        painter.drawLine(QPointF(left, yy), QPointF(right, yy))

    if show_mv_caliper and px_per_cm >= 4:
        cm = px_per_cm
        # 对齐 Android EcgPaperGrid：1mV 标尺竖直居中（ straddling mid ）
        mid = top + h / 2.0
        y_top = mid - cm * 0.5
        y_base = y_top + cm
        if y_top < top + 2.0:
            y_top = top + 2.0
            y_base = y_top + cm
        if y_base > bottom - 2.0:
            y_base = bottom - 2.0
            y_top = y_base - cm
        pulse_w = max(cm * 0.4, px_per_second * 0.1)
        x0 = left + min(12.0, w * 0.02)
        pen = QPen(caliper)
        pen.setWidthF(1.0)
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.drawLine(QPointF(x0, y_base), QPointF(x0, y_top))
        painter.drawLine(QPointF(x0, y_top), QPointF(x0 + pulse_w, y_top))
        painter.drawLine(QPointF(x0 + pulse_w, y_top), QPointF(x0 + pulse_w, y_base))
        font = QFont()
        font.setFamilies(["Microsoft YaHei", "Segoe UI", "Sans Serif"])
        font.setPixelSize(max(10, int(round(cm * 0.14))))
        painter.setFont(font)
        # 与 Android 一致：文字基线略低于行中线
        painter.drawText(QPointF(x0 + pulse_w + 6, mid + 4), "1mV")
    painter.restore()
