from __future__ import annotations

import math
import threading
import time
from typing import Iterable, Sequence

from pylib.pyqt.multi_wave.types import WaveChannelOptions, WaveMode


class WaveChannel:
    """单通道环形缓冲 + 墙钟匀速吐点。"""

    def __init__(self, opt: WaveChannelOptions) -> None:
        self.id = opt.id
        self.label = opt.label or opt.id
        self.sample_rate = max(1.0, float(opt.sample_rate))
        self.draw_sample_rate = max(
            1.0,
            float(opt.draw_sample_rate if opt.draw_sample_rate is not None else self.sample_rate),
        )
        self.mode: WaveMode = opt.mode
        self.color = opt.color
        self.stroke_width = float(opt.stroke_width)
        self.auto_scale = bool(opt.auto_scale)
        self.min_value = float(opt.min_value)
        self.max_value = float(opt.max_value)
        self.baseline = (
            float(opt.baseline)
            if opt.baseline is not None
            else (self.min_value + self.max_value) / 2.0
        )
        self.y_scale_ratio = float(opt.y_scale_ratio)
        self.adc_per_mv = float(opt.adc_per_mv)
        self.clamp_to_range = bool(opt.clamp_to_range)
        self.ecg_paper = bool(opt.ecg_paper)
        self.paper_speed_cm_per_sec = float(opt.paper_speed_cm_per_sec)
        self.show_mv_caliper = bool(opt.show_mv_caliper)
        self.fit_to_height = bool(getattr(opt, "fit_to_height", False))
        self.follow_dc = bool(getattr(opt, "follow_dc", False))
        self._dc_ema = float("nan")

        self._lock = threading.Lock()
        self._ring: list[float] = [0.0] * 256
        self._capacity = 256
        self._write_index = 0
        self._size = 0
        self.total_written = 0
        self.drawn_written = 0
        self.last_sample_at_ms = 0.0
        self._pace_start_ms = 0.0
        self._pace_start_drawn = 0
        self.sweep_cursor_x = 0.0
        self.last_draw_x = float("nan")
        self.last_draw_y = 0.0
        self.scale_min = float("nan")
        self.scale_max = float("nan")

    def use_fixed_y_gain(self) -> bool:
        return self.adc_per_mv > 0 or not self.auto_scale

    def ensure_capacity(self, need: int) -> None:
        want = max(64, int(need))
        with self._lock:
            if want <= self._capacity:
                return
            latest = self._copy_latest_unlocked(min(self._size, want))
            self._ring = latest + [0.0] * (want - len(latest))
            self._capacity = want
            self._size = len(latest)
            self._write_index = self._size % self._capacity

    def add_samples(self, values: Sequence[float] | Iterable[float]) -> None:
        seq = list(values)
        if not seq:
            return
        with self._lock:
            for v in seq:
                fv = float(v)
                self._ring[self._write_index] = fv
                self._write_index = (self._write_index + 1) % self._capacity
                if self._size < self._capacity:
                    self._size += 1
                self.total_written += 1
                if self.follow_dc:
                    if math.isnan(self._dc_ema):
                        self._dc_ema = fv
                    else:
                        # 近基线快跟、尖峰几乎不拉，保证等电位落在行中线
                        span = max(abs(self.max_value - self.min_value), 1.0)
                        if abs(fv - self._dc_ema) < span * 0.08:
                            self._dc_ema = self._dc_ema * 0.99 + fv * 0.01
                        else:
                            self._dc_ema = self._dc_ema * 0.9995 + fv * 0.0005
            self.last_sample_at_ms = time.time() * 1000.0

    def get_pending_count(self) -> int:
        with self._lock:
            return max(0, self.total_written - self.drawn_written)

    def points_due_now(self, now_ms: float, interval_ms: float) -> int:
        with self._lock:
            pending = max(0, self.total_written - self.drawn_written)
            if pending <= 0:
                self._pace_start_ms = 0.0
                return 0
            rate = self.draw_sample_rate
            if self._pace_start_ms <= 0:
                self._pace_start_ms = now_ms
                self._pace_start_drawn = self.drawn_written
            elapsed = max(0.0, now_ms - self._pace_start_ms) / 1000.0
            target = self._pace_start_drawn + math.floor(elapsed * rate)
            due = target - self.drawn_written
            if due <= 0:
                return 0
            tick_quota = max(1, round((rate * max(interval_ms, 1)) / 1000.0))
            # 单帧最多约 1.25 拍，保证匀速，不因积压加速成锯齿
            cap = max(tick_quota, math.ceil(tick_quota * 1.25))
            return min(pending, due, cap)

    def drain_undrawn(self, max_n: int) -> list[float]:
        with self._lock:
            pending = max(0, self.total_written - self.drawn_written)
            if pending <= 0 or self._size <= 0 or max_n <= 0:
                return []
            n = min(pending, max_n, self._size)
            first_kept = self.total_written - self._size
            if self.drawn_written < first_kept:
                self.drawn_written = first_kept
                n = min(self.total_written - self.drawn_written, max_n, self._size)
            lag = self.drawn_written - first_kept
            start = (self._write_index - self._size + lag + self._capacity * 8) % self._capacity
            out = [self._ring[(start + i) % self._capacity] for i in range(n)]
            self.drawn_written += n
            return out

    def advance_drawn(self, max_n: int) -> int:
        with self._lock:
            pending = max(0, self.total_written - self.drawn_written)
            if pending <= 0 or max_n <= 0:
                return 0
            first_kept = self.total_written - self._size
            if self.drawn_written < first_kept:
                self.drawn_written = first_kept
            n = min(pending, max_n)
            self.drawn_written += n
            return n

    def copy_latest(self, count: int) -> list[float]:
        with self._lock:
            return self._copy_latest_unlocked(count)

    def _copy_latest_unlocked(self, count: int) -> list[float]:
        if count <= 0 or self._size <= 0:
            return []
        n = min(count, self._size)
        start = (self._write_index - n + self._capacity * 8) % self._capacity
        return [self._ring[(start + i) % self._capacity] for i in range(n)]

    def copy_latest_drawn(self, count: int) -> list[float]:
        with self._lock:
            if count <= 0 or self._size <= 0 or self.drawn_written <= 0:
                return []
            first_kept = self.total_written - self._size
            available = self.drawn_written - first_kept
            if available <= 0:
                return []
            n = min(count, available)
            lag_from_write = self.total_written - self.drawn_written
            end_offset = (self._write_index - lag_from_write + self._capacity * 8) % self._capacity
            start = (end_offset - n + self._capacity * 8) % self._capacity
            return [self._ring[(start + i) % self._capacity] for i in range(n)]

    def sanitize(self, v: float) -> float:
        if not self.clamp_to_range or self.auto_scale:
            return v
        return max(self.min_value, min(self.max_value, v))

    def display_baseline(self) -> float:
        """映射参考电平：follow_dc 时用 EMA，否则用配置 baseline（对齐 Android resolveBaseline）。"""
        if self.follow_dc and not math.isnan(self._dc_ema):
            return self._dc_ema
        return self.baseline

    def map_y_fixed(self, value: float, center_y: float, px_per_second: float, zoom: float = 1.0) -> float:
        """
        对齐 Android WaveChannel.mapYFixed：
          y = centerY - (v - baseline) * ppu
        未设 adc_per_mv 时 ppu = y_scale_ratio * zoom（像素/ADC，与横向等比例）。
        adc_per_mv 模式按走纸 mm 换算；pps 已含 zoom，勿再乘 zoom。
        不把 Y 钳到屏幕边，大值可画出可视区。
        """
        v = self.sanitize(value)
        ref = self.display_baseline()
        if self.adc_per_mv > 0:
            px_per_cm = px_per_second / max(0.1, self.paper_speed_cm_per_sec)
            # pps 已含 zoom，勿再乘 zoom（否则变成 zoom²）
            ppu = px_per_cm / self.adc_per_mv
        else:
            ppu = self.y_scale_ratio * max(0.01, zoom)
        return center_y - (v - ref) * ppu

    def map_y_fixed_clamped(
        self,
        value: float,
        center_y: float,
        px_per_second: float,
        zoom: float,
        height: float,
    ) -> float:
        """默认等同 map_y_fixed；仅 fit_to_height=True 时按行高比例映射并钳位。"""
        if self.fit_to_height and height > 1 and self.adc_per_mv <= 0:
            v = self.sanitize(value)
            ref = self.display_baseline()
            half_span = max(
                abs(self.max_value - self.baseline),
                abs(self.min_value - self.baseline),
                1.0,
            )
            amp = (height * 0.5) * max(0.05, self.y_scale_ratio) * max(0.01, zoom)
            y = center_y - (v - ref) / half_span * amp
            return max(0.0, min(height, y))
        return self.map_y_fixed(value, center_y, px_per_second, zoom)

    def clear_last_draw_point(self) -> None:
        self.last_draw_x = float("nan")
        self.last_draw_y = float("nan")

    def restart_pace_clock(self) -> None:
        with self._lock:
            self._pace_start_ms = 0.0
            self._pace_start_drawn = self.drawn_written

    def reset_draw_progress(self) -> None:
        with self._lock:
            self.drawn_written = self.total_written
            self._pace_start_ms = 0.0
            self._pace_start_drawn = self.drawn_written
            self.clear_last_draw_point()
            self.sweep_cursor_x = 0.0
            self.scale_min = float("nan")
            self.scale_max = float("nan")
            self._dc_ema = float("nan")

    def clear(self) -> None:
        with self._lock:
            self._size = 0
            self._write_index = 0
            self.total_written = 0
            self.drawn_written = 0
            self._pace_start_ms = 0.0
            self._pace_start_drawn = 0
            self.sweep_cursor_x = 0.0
            self.clear_last_draw_point()
            self.scale_min = float("nan")
            self.scale_max = float("nan")
            self.last_sample_at_ms = 0.0
            self._dc_ema = float("nan")
            self._ring = [0.0] * self._capacity
