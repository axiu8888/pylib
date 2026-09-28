from __future__ import annotations

import math
import time
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen

from pylib.pyqt.multi_wave.channel import WaveChannel
from pylib.pyqt.multi_wave.ecg_paper import draw_ecg_paper, parse_color
from pylib.pyqt.multi_wave.types import CellRect, MultiWaveOptions, WaveChannelOptions


@dataclass
class _OffscreenBuf:
    image: QImage
    css_w: int
    css_h: int


class MultiWaveEngine:
    """
    多通道波形引擎（对齐 TS MultiWaveView）：
    墙钟匀速吐点、SWEEP/SCROLL、心电走纸、HiDPI、等比例 zoom（X/Y 同步）。

    内部一律按「逻辑坐标 × dpr」画到物理像素缓冲，避免 QTransform + Clear 花屏。
    """

    ZOOM_MIN = 0.25
    ZOOM_MAX = 4.0

    def __init__(self, options: MultiWaveOptions | None = None) -> None:
        opt = options or MultiWaveOptions()
        self.px_per_second = float(opt.px_per_second)
        self.zoom = self.clamp_zoom(opt.zoom)
        self.bg_color = opt.bg_color
        self.wipe_width = float(opt.wipe_width)
        self.draw_interval_ms = int(opt.draw_interval_ms)
        self.clear_overtime_ms = int(opt.clear_overtime_ms)
        self.grid_rows = max(1, int(opt.grid_rows))
        self.grid_cols = max(1, int(opt.grid_cols))
        self.cell_gap = float(opt.cell_gap)
        self.label_height = float(opt.label_height)

        self._channels: list[WaveChannel] = []
        self._offscreens: dict[str, _OffscreenBuf] = {}
        self._paused = False
        self._css_w = 0
        self._css_h = 0
        self._dpr = 1.0
        self._frame = QImage()

    @staticmethod
    def clamp_zoom(z: float) -> float:
        if not math.isfinite(z) or z <= 0:
            return 1.0
        return min(MultiWaveEngine.ZOOM_MAX, max(MultiWaveEngine.ZOOM_MIN, z))

    def effective_px_per_second(self) -> float:
        return self.px_per_second * self.zoom

    def set_zoom(self, z: float) -> float:
        nxt = self.clamp_zoom(z)
        if nxt == self.zoom:
            return self.zoom
        self.zoom = nxt
        self._invalidate_wave_buffers()
        return self.zoom

    def zoom_by(self, factor: float) -> float:
        f = factor if math.isfinite(factor) and factor > 0 else 1.0
        return self.set_zoom(self.zoom * f)

    def get_zoom(self) -> float:
        return self.zoom

    def set_px_per_second(self, px: float) -> None:
        nxt = max(1.0, float(px))
        if nxt == self.px_per_second:
            return
        self.px_per_second = nxt
        self._invalidate_wave_buffers()

    def set_grid(self, rows: int, cols: int) -> None:
        self.grid_rows = max(1, int(rows))
        self.grid_cols = max(1, int(cols))

    def dpr(self) -> float:
        return self._dpr

    def css_size(self) -> tuple[int, int]:
        return self._css_w, self._css_h

    def resize(self, css_width: float, css_height: float, pixel_ratio: float = 1.0) -> None:
        dpr = max(1.0, float(pixel_ratio or 1.0))
        w = max(1, int(round(css_width)))
        h = max(1, int(round(css_height)))
        if w == self._css_w and h == self._css_h and abs(dpr - self._dpr) < 1e-6:
            return
        self._css_w = w
        self._css_h = h
        self._dpr = dpr
        pw = max(1, int(round(w * dpr)))
        ph = max(1, int(round(h * dpr)))
        self._frame = QImage(pw, ph, QImage.Format.Format_ARGB32)
        self._frame.fill(parse_color(self.bg_color))
        # 不要在绘制阶段 setDevicePixelRatio：QPainter 会按逻辑坐标解释，
        # 再乘 dpr 会把 1mV 标尺/网格画到偏下。贴到控件时再设 DPR。
        self._frame.setDevicePixelRatio(1.0)
        self._offscreens.clear()
        for c in self._channels:
            # 窗口缩放时只重置画笔，保留未绘制采样（否则拖拽窗口会丢点）
            c.clear_last_draw_point()
            c.sweep_cursor_x = 0.0

    def add_channel(self, opt: WaveChannelOptions | WaveChannel) -> None:
        ch = opt if isinstance(opt, WaveChannel) else WaveChannel(opt)
        self.remove_channel(ch.id)
        self._channels.append(ch)
        self._ensure_grid_fits_channels()

    def remove_channel(self, channel_id: str) -> None:
        self._channels = [c for c in self._channels if c.id != channel_id]
        self._offscreens.pop(channel_id, None)

    def _ensure_grid_fits_channels(self) -> None:
        """单列时行数至少等于通道数，高度由窗口均分。"""
        n = len(self._channels)
        if n <= 0:
            return
        if self.grid_cols <= 1 and self.grid_rows < n:
            self.grid_rows = n
        elif self.grid_rows * self.grid_cols < n:
            # 多列：补足行数以容纳全部通道
            self.grid_rows = max(self.grid_rows, math.ceil(n / max(1, self.grid_cols)))

    def clear_channels(self) -> None:
        self._channels.clear()
        self._offscreens.clear()

    def find_channel(self, channel_id: str) -> WaveChannel | None:
        for c in self._channels:
            if c.id == channel_id:
                return c
        return None

    def add_samples(self, channel_id: str, samples: list[float] | tuple[float, ...]) -> None:
        ch = self.find_channel(channel_id)
        if ch is not None:
            ch.add_samples(samples)

    def clear_all(self) -> None:
        for c in self._channels:
            c.clear()
        for buf in self._offscreens.values():
            buf.image.fill(Qt.GlobalColor.transparent)

    def set_paused(self, paused: bool) -> None:
        if self._paused != paused:
            self._paused = paused
            for c in self._channels:
                c.restart_pace_clock()

    def is_paused(self) -> bool:
        return self._paused

    def frame_image(self) -> QImage:
        return self._frame

    def tick(self, frame_interval_ms: float | None = None) -> bool:
        if self._paused or self._css_w < 2 or self._css_h < 2 or self._frame.isNull():
            return False

        now = time.time() * 1000.0
        interval = (
            float(frame_interval_ms)
            if frame_interval_ms is not None and frame_interval_ms > 0
            else float(self.draw_interval_ms)
        )
        # 单列时行数始终等于通道数，避免 grid_rows 过小把后面的通道裁掉
        if self.grid_cols <= 1:
            self.grid_rows = max(1, len(self._channels))
        n = len(self._channels)
        pps = self.effective_px_per_second()
        dpr = self._dpr

        for i in range(n):
            ch = self._channels[i]
            cell = self._layout_cell(i)
            wr = self._wave_rect(cell)
            if wr.w < 2 or wr.h < 2:
                continue
            dx = pps / ch.draw_sample_rate
            need = math.ceil(wr.w / max(dx, 0.01)) + 16
            pace_need = math.ceil(ch.draw_sample_rate * 3) + 16
            ch.ensure_capacity(max(need, pace_need))

            if (
                self.clear_overtime_ms > 0
                and ch.last_sample_at_ms > 0
                and now - ch.last_sample_at_ms > self.clear_overtime_ms
            ):
                ch.clear()
                buf = self._obtain_offscreen(ch, wr.w, wr.h)
                buf.image.fill(Qt.GlobalColor.transparent)
                continue

            due = ch.points_due_now(now, interval)
            buf = self._obtain_offscreen(ch, wr.w, wr.h)
            if ch.mode == "SWEEP":
                if due > 0:
                    self._draw_sweep(buf, ch, dx, due, pps)
            else:
                if due > 0:
                    ch.advance_drawn(due)
                self._draw_scroll(buf, ch, dx, pps)

        # compose in physical pixels（绘制前强制 DPR=1，避免被 paintEvent 临时改过）
        self._frame.setDevicePixelRatio(1.0)
        painter = QPainter(self._frame)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        painter.fillRect(self._frame.rect(), parse_color(self.bg_color))

        for i in range(n):
            ch = self._channels[i]
            cell = self._layout_cell(i)
            wr = self._wave_rect(cell)

            # borders / labels / paper in physical px
            sx, sy = cell.x * dpr, cell.y * dpr
            sw, sh = cell.w * dpr, cell.h * dpr

            border = QPen(QColor(255, 255, 255, 64))
            border.setWidthF(max(1.0, dpr))
            painter.setPen(border)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(QRectF(sx + 0.5, sy + 0.5, sw - 1, sh - 1))

            painter.setPen(parse_color(ch.color))
            font = QFont()
            # Windows 下 Sans Serif 常无法显示中文（变成方块），优先雅黑
            font.setFamilies(["Microsoft YaHei", "SimHei", "Segoe UI", "Arial", "Sans Serif"])
            font.setPixelSize(max(11, int(round(13 * dpr))))
            painter.setFont(font)
            label = ch.label if ch.total_written > 0 else f"{ch.label}  (no data)"
            painter.drawText(
                QPointF(sx + 6 * dpr, sy + self.label_height * 0.72 * dpr),
                label,
            )

            if ch.ecg_paper:
                phys_wr = CellRect(wr.x * dpr, wr.y * dpr, wr.w * dpr, wr.h * dpr)
                draw_ecg_paper(
                    painter,
                    phys_wr,
                    pps * dpr,
                    paper_speed_cm_per_sec=ch.paper_speed_cm_per_sec,
                    show_mv_caliper=ch.show_mv_caliper,
                )
                # 透明擦除：中线在纸上、波形下，与 1mV 底边同高
                if wr.h > 2:
                    pen = QPen(QColor(255, 255, 255, 32))
                    pen.setWidthF(max(1.0, dpr))
                    painter.setPen(pen)
                    cy = (wr.y + wr.h / 2.0) * dpr + 0.5
                    painter.drawLine(
                        QPointF(wr.x * dpr, cy),
                        QPointF((wr.x + wr.w) * dpr, cy),
                    )

            buf = self._offscreens.get(ch.id)
            if buf is not None:
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
                painter.drawImage(int(round(wr.x * dpr)), int(round(wr.y * dpr)), buf.image)

            # 无数据时画中线，避免空通道误以为没有
            if ch.total_written <= 0 and not ch.ecg_paper and wr.h > 2:
                pen = QPen(QColor(255, 255, 255, 48))
                pen.setWidthF(max(1.0, dpr))
                painter.setPen(pen)
                cy = (wr.y + wr.h / 2.0) * dpr + 0.5
                painter.drawLine(
                    QPointF(wr.x * dpr, cy),
                    QPointF((wr.x + wr.w) * dpr, cy),
                )

        painter.end()
        return True

    def _invalidate_wave_buffers(self) -> None:
        self._offscreens.clear()
        for c in self._channels:
            c.clear_last_draw_point()
            c.sweep_cursor_x = 0.0
            c.restart_pace_clock()

    def _layout_cell(self, index: int) -> CellRect:
        w = self._css_w or 1
        h = self._css_h or 1
        pad = 4.0
        gap = self.cell_gap
        rows = self.grid_rows
        cols = self.grid_cols
        usable_w = w - pad * 2 - gap * (cols - 1)
        usable_h = h - pad * 2 - gap * (rows - 1)
        cell_w = usable_w / cols
        cell_h = usable_h / rows
        row = index // cols
        col = index % cols
        return CellRect(
            x=pad + col * (cell_w + gap),
            y=pad + row * (cell_h + gap),
            w=cell_w,
            h=cell_h,
        )

    def _wave_rect(self, cell: CellRect) -> CellRect:
        return CellRect(
            x=cell.x,
            y=cell.y + self.label_height,
            w=cell.w,
            h=max(1.0, cell.h - self.label_height),
        )

    def _obtain_offscreen(self, ch: WaveChannel, w: float, h: float) -> _OffscreenBuf:
        css_w = max(1, int(round(w)))
        css_h = max(1, int(round(h)))
        iw = max(1, int(round(css_w * self._dpr)))
        ih = max(1, int(round(css_h * self._dpr)))
        buf = self._offscreens.get(ch.id)
        if (
            buf is None
            or buf.image.width() != iw
            or buf.image.height() != ih
            or buf.css_w != css_w
            or buf.css_h != css_h
        ):
            img = QImage(iw, ih, QImage.Format.Format_ARGB32)
            img.fill(Qt.GlobalColor.transparent)
            buf = _OffscreenBuf(image=img, css_w=css_w, css_h=css_h)
            self._offscreens[ch.id] = buf
            # 只重置画笔位置，不要 reset_draw_progress（会丢掉未绘制采样）
            ch.clear_last_draw_point()
            ch.sweep_cursor_x = 0.0
        return buf

    def _clear_rect(self, p: QPainter, rect: QRectF) -> None:
        """真正擦成透明（避免 CompositionMode_Clear + 变换花屏）。"""
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(rect, QColor(0, 0, 0, 0))
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

    @staticmethod
    def _stroke_wave_points(p: QPainter, pen: QPen, pts: list[QPointF]) -> None:
        """
        绘制折线。点距 < 1 物理像素时按列抽稀：
        - 用列内「偏离列中点最远」的样本作代表点（尽量保留 QRS 峰）
        - 大幅值列再补一根 min/max 竖线
        避免低 zoom 下逐点描线发糊，也避免噪声被画成毛刺厚带。
        pts 为物理像素坐标。
        """
        if len(pts) < 2:
            return
        p.setPen(pen)

        span_x = abs(pts[-1].x() - pts[0].x())
        avg_dx = span_x / (len(pts) - 1) if len(pts) > 1 else 1.0
        if avg_dx >= 0.85:
            for i in range(1, len(pts)):
                p.drawLine(pts[i - 1], pts[i])
            return

        # 每列: (x, ymin, ymax, rep_y)  rep = 偏离列中值最远的样本
        cols: list[tuple[float, float, float, float]] = []
        cur_ix: int | None = None
        ymin = ymax = 0.0
        ys: list[float] = []

        def flush(ix: int, lo: float, hi: float, values: list[float]) -> None:
            mid = (lo + hi) * 0.5
            rep = values[-1]
            best = -1.0
            for v in values:
                d = abs(v - mid)
                if d >= best:
                    best = d
                    rep = v
            cols.append((ix + 0.5, lo, hi, rep))

        for pt in pts:
            ix = int(math.floor(pt.x() + 1e-6))
            y = pt.y()
            if cur_ix is None:
                cur_ix = ix
                ymin = ymax = y
                ys = [y]
            elif ix == cur_ix:
                if y < ymin:
                    ymin = y
                if y > ymax:
                    ymax = y
                ys.append(y)
            else:
                flush(cur_ix, ymin, ymax, ys)
                cur_ix = ix
                ymin = ymax = y
                ys = [y]
        if cur_ix is not None:
            flush(cur_ix, ymin, ymax, ys)

        if len(cols) < 2:
            if cols:
                x, lo, hi, rep = cols[0]
                if abs(hi - lo) >= 2.0:
                    p.drawLine(QPointF(x, lo), QPointF(x, hi))
                else:
                    p.drawPoint(QPointF(x, rep))
            return

        for i in range(1, len(cols)):
            x0, lo0, hi0, rep0 = cols[i - 1]
            x1, lo1, hi1, rep1 = cols[i]
            p.drawLine(QPointF(x0, rep0), QPointF(x1, rep1))
            # 仅对「尖峰列」画竖线，普通噪声列不画，避免毛刺带
            if abs(hi1 - lo1) >= 3.0:
                p.drawLine(QPointF(x1, lo1), QPointF(x1, hi1))
        x0, lo0, hi0, _rep0 = cols[0]
        if abs(hi0 - lo0) >= 3.0:
            p.drawLine(QPointF(x0, lo0), QPointF(x0, hi0))

    def _draw_scroll(self, buf: _OffscreenBuf, ch: WaveChannel, dx: float, pps: float) -> None:
        dpr = self._dpr
        width, height = buf.css_w, buf.css_h
        count = math.ceil(width / max(dx, 0.01)) + 1
        samples = ch.copy_latest_drawn(count)
        buf.image.fill(Qt.GlobalColor.transparent)
        if len(samples) < 2:
            return

        p = QPainter(buf.image)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        center_y = height / 2.0

        if not ch.ecg_paper:
            pen = QPen(QColor(255, 255, 255, 38))
            pen.setWidthF(max(1.0, dpr))
            p.setPen(pen)
            cy = center_y * dpr + 0.5
            p.drawLine(QPointF(0, cy), QPointF(width * dpr, cy))

        fixed = ch.use_fixed_y_gain()
        y_min = 0.0
        y_range = 1.0
        if not fixed:
            mn = min(samples)
            mx = max(samples)
            mid = (mn + mx) / 2.0
            half = max((mx - mn) / 2.0, 10.0) / self.zoom
            y_min = mid - half
            y_range = half * 2.0

        pen = QPen(parse_color(ch.color))
        pen.setWidthF(max(1.0, ch.stroke_width * dpr))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)

        def map_y(sample: float) -> float:
            if fixed:
                return ch.map_y_fixed_clamped(sample, center_y, pps, self.zoom, height)
            return max(0.0, min(height, height - ((sample - y_min) / y_range) * height))

        pts = [
            QPointF(
                (width - (len(samples) - 1 - i) * dx) * dpr,
                map_y(sample) * dpr,
            )
            for i, sample in enumerate(samples)
        ]
        self._stroke_wave_points(p, pen, pts)
        p.end()

    def _draw_sweep(
        self,
        buf: _OffscreenBuf,
        ch: WaveChannel,
        dx: float,
        max_points: int,
        pps: float,
    ) -> None:
        dpr = self._dpr
        width, height = float(buf.css_w), float(buf.css_h)
        samples = ch.drain_undrawn(max_points)
        if not samples:
            return

        p = QPainter(buf.image)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        center_y = height / 2.0
        fixed = ch.use_fixed_y_gain()
        y_min = 0.0
        y_range = 1.0

        if not fixed:
            batch_min = min(samples)
            batch_max = max(samples)
            if math.isnan(ch.scale_min):
                mid = (batch_min + batch_max) / 2.0
                half = max((batch_max - batch_min) / 2.0, 10.0)
                ch.scale_min = mid - half
                ch.scale_max = mid + half
            else:
                old_span = max(ch.scale_max - ch.scale_min, 1.0)
                ch.scale_min = min(ch.scale_min, batch_min)
                ch.scale_max = max(ch.scale_max, batch_max)
                new_span = max(ch.scale_max - ch.scale_min, 1.0)
                if new_span > old_span * 2.5:
                    p.end()
                    buf.image.fill(Qt.GlobalColor.transparent)
                    ch.clear_last_draw_point()
                    p = QPainter(buf.image)
                    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                mid = (ch.scale_min + ch.scale_max) / 2.0
                half = max((ch.scale_max - ch.scale_min) / 2.0, 10.0)
                ch.scale_min = mid - half
                ch.scale_max = mid + half
            mid = (ch.scale_min + ch.scale_max) / 2.0
            half = max(ch.scale_max - ch.scale_min, 1.0) / 2.0 / self.zoom
            y_min = mid - half
            y_range = max(half * 2.0, 1.0)

        def map_y(sample: float) -> float:
            if fixed:
                return ch.map_y_fixed_clamped(sample, center_y, pps, self.zoom, height)
            return max(0.0, min(height, height - ((sample - y_min) / y_range) * height))

        pen_w = max(1.0, ch.stroke_width * dpr)
        # 擦除从「当前点前方」开始，避开笔宽，防止把上一段线头清掉造成断线
        wipe_pad = (pen_w * 0.5 + 1.0) / dpr

        wave_pen = QPen(parse_color(ch.color))
        wave_pen.setWidthF(pen_w)
        wave_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        wave_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

        bg = parse_color(self.bg_color)
        phys_h = int(round(height * dpr))

        def wipe_ahead(from_x: float, to_x: float) -> None:
            left = max(0.0, from_x)
            right = min(width, to_x)
            if right <= left:
                return
            ix = int(math.floor(left * dpr))
            iw = max(1, int(math.ceil(right * dpr)) - ix)
            rect = QRectF(ix, 0, iw, phys_h)
            if ch.ecg_paper:
                self._clear_rect(p, rect)
            else:
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
                p.fillRect(rect, bg)
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
                # 擦除后重画行中线，基线始终居中且在波形之下
                pen = QPen(QColor(255, 255, 255, 38))
                pen.setWidthF(max(1.0, dpr))
                p.setPen(pen)
                cy = center_y * dpr + 0.5
                p.drawLine(QPointF(ix, cy), QPointF(ix + iw, cy))

        # 低 zoom 时固定 28px 擦除带会显得过宽，随 zoom 略收
        wipe_w = max(8.0, self.wipe_width * max(0.35, self.zoom))

        # 本批折线（逻辑坐标），整段擦除后再一次画出，接头不断
        x = max(0.0, ch.sweep_cursor_x) if math.isnan(ch.last_draw_x) else ch.last_draw_x
        poly: list[QPointF] = []
        if not math.isnan(ch.last_draw_x) and not math.isnan(ch.last_draw_y):
            poly.append(QPointF(ch.last_draw_x * dpr, ch.last_draw_y * dpr))

        batch_left = float("inf")
        batch_right = -float("inf")

        for sample in samples:
            prev_x = x
            x = prev_x + dx
            if x > width:
                # 先画完当前段，再换行
                if batch_right >= batch_left:
                    wipe_ahead(batch_left + wipe_pad, min(width, batch_right + wipe_w))
                self._stroke_wave_points(p, wave_pen, poly)
                poly = []
                batch_left = float("inf")
                batch_right = -float("inf")
                x = dx
                ch.clear_last_draw_point()

            ny = map_y(sample)
            batch_left = min(batch_left, x)
            batch_right = max(batch_right, x)
            poly.append(QPointF(x * dpr, ny * dpr))
            ch.last_draw_x = x
            ch.last_draw_y = ny

        if batch_right >= batch_left:
            wipe_ahead(batch_left + wipe_pad, min(width, batch_right + wipe_w))
        self._stroke_wave_points(p, wave_pen, poly)

        ch.sweep_cursor_x = x
        p.end()
