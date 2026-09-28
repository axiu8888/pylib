"""pylib.pyqt — PySide6 multi-channel waveform widgets (aligned with uni-plugins MultiChannelWave)."""

from pylib.pyqt.multi_wave import (
    MultiChannelWaveWidget,
    MultiWaveEngine,
    MultiWaveOptions,
    WaveChannel,
    WaveChannelOptions,
    WaveMode,
)
from pylib.pyqt.zcenter_feed import (
    default_monitor_channels,
    feed_wave_from_packet,
    to_resp,
    to_spo2_wave,
)

__all__ = [
    "MultiChannelWaveWidget",
    "MultiWaveEngine",
    "MultiWaveOptions",
    "WaveChannel",
    "WaveChannelOptions",
    "WaveMode",
    "default_monitor_channels",
    "feed_wave_from_packet",
    "to_resp",
    "to_spo2_wave",
]

__version__ = "0.1.0"
