from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

WaveMode = Literal["SWEEP", "SCROLL"]


@dataclass
class WaveChannelOptions:
    """单通道配置（对齐 uni-plugins WaveChannelOptions）。"""

    id: str
    label: str | None = None
    sample_rate: float = 25.0
    draw_sample_rate: float | None = None
    mode: WaveMode = "SWEEP"
    color: str = "#2DBBFD"
    stroke_width: float = 1.0
    auto_scale: bool = True
    min_value: float = 0.0
    max_value: float = 1024.0
    baseline: float | None = None
    # 像素/ADC（对齐 Android yScaleRatio）；设 adc_per_mv 后改用走纸增益
    y_scale_ratio: float = 0.8
    adc_per_mv: float = 0.0
    clamp_to_range: bool = True
    ecg_paper: bool = False
    paper_speed_cm_per_sec: float = 2.5
    show_mv_caliper: bool = True
    # True：按行高比例映射（非 Android 默认；默认用 y_scale_ratio 像素/ADC）
    fit_to_height: bool = False
    # True：EMA 跟踪直流作参考（Android 无此逻辑；QRS 会拉偏基线，心电建议 False）
    follow_dc: bool = False


@dataclass
class MultiWaveOptions:
    """多通道视图配置。"""

    px_per_second: float = 200.0
    bg_color: str = "#1a1a1a"
    wipe_width: float = 28.0
    draw_interval_ms: int = 40
    clear_overtime_ms: int = 8000
    grid_rows: int = 1
    grid_cols: int = 1
    cell_gap: float = 6.0
    label_height: float = 22.0
    zoom: float = 0.5


@dataclass(frozen=True)
class CellRect:
    x: float
    y: float
    w: float
    h: float
