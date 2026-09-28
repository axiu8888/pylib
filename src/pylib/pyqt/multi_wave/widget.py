from __future__ import annotations

import time
from typing import Iterable, Sequence

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QPainter, QPaintEvent, QResizeEvent, QShowEvent
from PySide6.QtWidgets import QSizePolicy, QWidget

from pylib.pyqt.multi_wave.channel import WaveChannel
from pylib.pyqt.multi_wave.engine import MultiWaveEngine
from pylib.pyqt.multi_wave.types import MultiWaveOptions, WaveChannelOptions


class MultiChannelWaveWidget(QWidget):
    """
    可发布的多通道波形组件（对齐 Vue MultiChannelWave）。

    用法::

        from pylib.pyqt import MultiChannelWaveWidget, WaveChannelOptions

        w = MultiChannelWaveWidget(
            channels=[
                WaveChannelOptions(id="ecg", sample_rate=200, draw_sample_rate=200,
                                   auto_scale=False, baseline=512, y_scale_ratio=0.8,
                                   ecg_paper=True, color="#25E42B"),
            ],
            grid_rows=1,
            px_per_second=200,
        )
        w.add_samples("ecg", [512, 520, 600])
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        channels: Sequence[WaveChannelOptions] | None = None,
        px_per_second: float = 200.0,
        bg_color: str = "#1a1a1a",
        grid_rows: int = 3,
        grid_cols: int = 1,
        draw_interval_ms: int = 40,
        zoom: float = 0.5,
        auto_start: bool = True,
        wipe_width: float = 28.0,
        clear_overtime_ms: int = 8000,
        minimum_height: int = 200,
    ) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        # 默认 min 要小：过大时会被父布局裁切，最下面通道（如 SpO2）直接看不见
        self.setMinimumHeight(max(60, int(minimum_height)))

        self._engine = MultiWaveEngine(
            MultiWaveOptions(
                px_per_second=px_per_second,
                bg_color=bg_color,
                wipe_width=wipe_width,
                draw_interval_ms=draw_interval_ms,
                clear_overtime_ms=clear_overtime_ms,
                grid_rows=grid_rows,
                grid_cols=grid_cols,
                zoom=zoom,
            )
        )
        if channels:
            for c in channels:
                self._engine.add_channel(c)

        self._draw_interval_ms = max(1, int(draw_interval_ms))
        self._last_tick_ms = 0.0

        self._timer = QTimer(self)
        self._timer.setInterval(self._draw_interval_ms)
        # 后台时 CoarseTimer 会被系统合并拉长；PreciseTimer 更稳
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._on_tick)

        if auto_start:
            # 延迟到 show 后再 start，确保有尺寸
            QTimer.singleShot(0, self.start)

    # ---------- public API（对齐 Vue expose） ----------

    def engine(self) -> MultiWaveEngine:
        return self._engine

    def add_channel(self, opt: WaveChannelOptions | WaveChannel) -> None:
        self._engine.add_channel(opt)

    def clear_channels(self) -> None:
        self._engine.clear_channels()

    def set_channels(self, channels: Iterable[WaveChannelOptions]) -> None:
        self._engine.clear_channels()
        for c in channels:
            self._engine.add_channel(c)

    def add_samples(self, channel_id: str, samples: Sequence[float]) -> None:
        self._engine.add_samples(channel_id, list(samples))

    def clear_all(self) -> None:
        self._engine.clear_all()
        self.update()

    def set_paused(self, paused: bool) -> None:
        self._engine.set_paused(paused)

    def is_paused(self) -> bool:
        return self._engine.is_paused()

    def start(self) -> None:
        self._sync_size()
        self._last_tick_ms = time.time() * 1000.0
        if not self._timer.isActive():
            self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def set_zoom(self, z: float) -> float:
        v = self._engine.set_zoom(z)
        self.update()
        return v

    def zoom_by(self, factor: float) -> float:
        v = self._engine.zoom_by(factor)
        self.update()
        return v

    def get_zoom(self) -> float:
        return self._engine.get_zoom()

    def set_px_per_second(self, px: float) -> None:
        self._engine.set_px_per_second(px)
        self.update()

    def set_grid(self, rows: int, cols: int = 1) -> None:
        self._engine.set_grid(rows, cols)
        self.update()

    # ---------- Qt events ----------

    def sizeHint(self) -> QSize:  # noqa: N802
        rows = max(1, len(self._engine._channels) or self._engine.grid_rows)
        return QSize(800, max(120, 100 * rows))

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(100, self.minimumHeight())

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        super().showEvent(event)
        self._sync_size()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._sync_size()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        # 尺寸漂移时先同步，避免 frame 比控件高、底行被裁掉
        cw, ch = self._engine.css_size()
        if cw != self.width() or ch != self.height():
            self._sync_size()
        frame = self._engine.frame_image()
        painter = QPainter(self)
        if frame.isNull():
            painter.fillRect(self.rect(), Qt.GlobalColor.black)
            painter.end()
            return
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        # frame 按物理像素绘制；贴到控件时临时设 DPR，画完必须改回 1.0，
        # 否则下一帧 tick 里 QPainter 会按逻辑坐标解释，1mV/网格整体偏下（×dpr）。
        dpr = self._engine.dpr()
        frame.setDevicePixelRatio(dpr)
        painter.drawImage(0, 0, frame)
        frame.setDevicePixelRatio(1.0)
        painter.end()

    def _sync_size(self) -> None:
        w = max(1, self.width())
        h = max(1, self.height())
        dpr = float(self.devicePixelRatioF())
        self._engine.resize(w, h, dpr)

    def _on_tick(self) -> None:
        cw, ch = self._engine.css_size()
        if cw != self.width() or ch != self.height():
            self._sync_size()
        now = time.time() * 1000.0
        # 迟到帧按实耗补画，但单帧最多按 2 个名义间隔，避免一把画出锯齿
        nominal = float(self._draw_interval_ms)
        if self._last_tick_ms <= 0:
            elapsed = nominal
        else:
            elapsed = now - self._last_tick_ms
        self._last_tick_ms = now
        frame_ms = min(max(elapsed, nominal), nominal * 2.0)
        if self._engine.tick(frame_interval_ms=frame_ms):
            self.update()
