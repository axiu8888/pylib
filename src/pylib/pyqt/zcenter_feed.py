"""把中央台 Packet 喂给波形组件（对齐 uni-plugins MultiWaveMqttDemo）。"""

from __future__ import annotations

from typing import Sequence

from pylib.hsrg.collector import ZCenterPacket


def to_resp(src: Sequence[int] | None) -> list[int] | None:
    """呼吸/心电：若为 16bit 大值则压到 0~1024。"""
    if not src:
        return None
    mx = max(abs(int(v)) for v in src)
    if mx <= 1024:
        return [int(v) for v in src]
    return [int(min(65535, max(0, int(v))) * 1024 / 65535) for v in src]


def to_spo2_wave(src: Sequence[int] | None) -> list[int] | None:
    """血氧脉搏波：8bit → 低 7bit，显示 0~100。"""
    if not src:
        return None
    return [min(100, max(0, int(v) & 0x7F)) for v in src]


def feed_wave_from_packet(wave, pkg: ZCenterPacket) -> str:
    """写入 ecg / chest / spo2，返回状态摘要。"""
    if pkg is None:
        return ""

    ecg = to_resp(getattr(pkg, "ecgList", None))
    chest = to_resp(getattr(pkg, "respList", None))
    spo2 = to_spo2_wave(getattr(pkg, "spo2List", None))

    if ecg is not None:
        wave.add_samples("ecg", ecg)
    if chest is not None:
        wave.add_samples("chest", chest)
    if spo2 is not None:
        wave.add_samples("spo2", spo2)

    return (
        f"设备 {getattr(pkg, 'deviceId', '-')} "
        f"sn={getattr(pkg, 'packageSn', '-')} "
        f"HR={getattr(pkg, 'hr', '-')} "
        f"RR={getattr(pkg, 'rr', '-')} "
        f"SpO2={getattr(pkg, 'spo2', '-')} "
        f"PR={getattr(pkg, 'pulseRate', '-')} "
        f"spo2Wave={len(spo2) if spo2 is not None else 0}"
    )


def default_monitor_channels():
    """
    三路：心电 / 胸呼吸 / 血氧。

    对齐 Android BleCollectorMcwFragment + WaveChannel.mapYFixed：
    - auto_scale=False，固定 baseline（512 / 50）落在行中线
    - y_scale_ratio = 像素/ADC（不是行高比例）
    - 不做 follow_dc（Android 无此逻辑；EMA 会被 QRS 拉偏导致「不居中」）
    """
    from pylib.pyqt import WaveChannelOptions

    return [
        WaveChannelOptions(
            id="ecg",
            label="心电 ECG 200Hz · 2.5cm/s",
            sample_rate=200,
            draw_sample_rate=200,
            mode="SWEEP",
            auto_scale=False,
            min_value=0,
            max_value=1024,
            baseline=512,
            y_scale_ratio=0.8,
            clamp_to_range=True,
            follow_dc=False,
            ecg_paper=True,
            paper_speed_cm_per_sec=2.5,
            show_mv_caliper=True,
            stroke_width=1,
            color="#25E42B",
        ),
        WaveChannelOptions(
            id="chest",
            label="胸呼吸 25Hz",
            sample_rate=25,
            draw_sample_rate=25,
            mode="SWEEP",
            auto_scale=False,
            min_value=0,
            max_value=1024,
            baseline=512,
            y_scale_ratio=0.3,
            clamp_to_range=True,
            follow_dc=False,
            stroke_width=1,
            color="#1DB984",
        ),
        WaveChannelOptions(
            id="spo2",
            label="血氧 SpO2 50Hz",
            sample_rate=50,
            draw_sample_rate=50,
            mode="SWEEP",
            auto_scale=False,
            min_value=0,
            max_value=100,
            baseline=50,
            y_scale_ratio=0.8,
            clamp_to_range=True,
            follow_dc=False,
            stroke_width=1.5,
            color="#E14D13",
        ),
    ]
