"""
MQTT → zcenter → 心电 / 胸呼吸 / SpO2

    pip install -e ".[pyqt]"
    python tests/pyqt/demo_MultiChannelWaveWidget.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_SRC = _ROOT / "src"
sys.path.insert(0, str(_SRC))

from PySide6.QtCore import QObject, QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from pylib import mqtt
from pylib.core import utils
from pylib.hsrg import collector
from pylib.pyqt import MultiChannelWaveWidget, default_monitor_channels, feed_wave_from_packet, qtlib


class _PacketBus(QObject):
    packet = Signal(object)
    status = Signal(str)


class _ZCenterListener(mqtt.MQTTListener):
    def __init__(self, bus: _PacketBus, topic: str):
        super().__init__()
        self._bus = bus
        self._topic = topic

    def on_connect(self, client, userdata, flags, reason_code, properties, *args, **kwargs):
        ok = client.subscribe(self._topic, qos=0)
        self._bus.status.emit(f"已连接 {self._topic}" if ok else f"订阅失败 {self._topic}")

    def on_disconnect(self, client, userdata, flags, reason_code, properties, *args, **kwargs):
        self._bus.status.emit(f"断开: {reason_code}")

    def on_message(self, client, userdata, msg, *args, **kwargs):
        try:
            payload = msg.payload
            if isinstance(payload, (bytes, bytearray)):
                data = list(payload)
            elif isinstance(payload, str):
                data = [ord(c) & 0xFF for c in payload]
            else:
                data = list(payload)
            pkg = collector.parser.parse_zcenter(data)
            if pkg is not None:
                self._bus.packet.emit(pkg)
        except Exception as e:
            self._bus.status.emit(f"解析失败: {e}")


class ChannelStack(QWidget):
    """每路一个波形控件；Qt 布局均分高度，避免单画布裁行。"""

    def __init__(self, channel_opts, parent=None):
        super().__init__(parent)
        self._waves: dict[str, MultiChannelWaveWidget] = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        # 心电稍高，其余均分
        stretch = {"ecg": 2, "chest": 1, "spo2": 1}
        for opt in channel_opts:
            w = MultiChannelWaveWidget(
                channels=[opt],
                grid_rows=1,
                grid_cols=1,
                px_per_second=200,
                zoom=0.5,
                bg_color="#1a1a1a",
                minimum_height=40,
            )
            w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            layout.addWidget(w, stretch.get(opt.id, 1))
            self._waves[opt.id] = w

    def add_samples(self, channel_id: str, samples) -> None:
        w = self._waves.get(channel_id)
        if w is not None:
            w.add_samples(channel_id, samples)

    def clear_all(self) -> None:
        for w in self._waves.values():
            w.clear_all()

    def set_paused(self, paused: bool) -> None:
        for w in self._waves.values():
            w.set_paused(paused)

    def zoom_by(self, factor: float) -> float:
        z = 1.0
        for w in self._waves.values():
            z = w.zoom_by(factor)
        return z

    def set_zoom(self, z: float) -> float:
        for w in self._waves.values():
            w.set_zoom(z)
        return z


class DemoWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        channels = default_monitor_channels()
        self.setWindowTitle("pylib · MQTT zCenter")
        self.resize(1200, 800)

        self.host_edit = QLineEdit("pr.sensecho.com")
        self.host_edit.setMaximumWidth(160)
        self.port_edit = QLineEdit("2883")
        self.port_edit.setFixedWidth(56)
        self.topic_edit = QLineEdit("hardware/01001550")
        self.topic_edit.setMaximumWidth(180)
        self.zoom_label = QLabel("50%")

        self.wave = ChannelStack(channels)

        self._client: mqtt.MQTTClient | None = None
        self._listener: _ZCenterListener | None = None
        self._bus = _PacketBus()
        self._bus.packet.connect(self._on_packet)
        self._bus.status.connect(lambda t: self.statusBar().showMessage(t))
        self._paused = False
        self._fake_timer: QTimer | None = None
        self._fake_t = 0

        bar = QHBoxLayout()
        bar.setContentsMargins(6, 4, 6, 4)
        bar.setSpacing(4)
        for w in (QLabel("Host"), self.host_edit, QLabel("Port"), self.port_edit, QLabel("Topic"), self.topic_edit):
            bar.addWidget(w)
        for text, slot in [
            ("连接", self.connect_mqtt),
            ("断开", self.disconnect_mqtt),
            ("暂停", self.toggle_pause),
            ("清屏", self.wave.clear_all),
            ("假数据", self.fill_fake),
            ("−", self.zoom_out),
            ("+", self.zoom_in),
            ("复位", self.zoom_reset),
        ]:
            b = QPushButton(text)
            b.setFixedHeight(28)
            b.clicked.connect(slot)
            bar.addWidget(b)
        bar.addWidget(self.zoom_label)
        bar.addStretch(1)
        toolbar = QWidget()
        toolbar.setFixedHeight(36)
        toolbar.setLayout(bar)

        root = QWidget()
        lay = QVBoxLayout(root)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(toolbar)
        lay.addWidget(self.wave, 1)
        self.setCentralWidget(root)
        self.statusBar().showMessage("未连接")

    @Slot(object)
    def _on_packet(self, pkg) -> None:
        info = feed_wave_from_packet(self.wave, pkg)
        if info:
            self.statusBar().showMessage(info)

    def connect_mqtt(self) -> None:
        self.disconnect_mqtt()
        host = self.host_edit.text().strip()
        try:
            port = int(self.port_edit.text().strip() or "1883")
        except ValueError:
            QMessageBox.warning(self, "参数错误", "端口必须是数字")
            return
        topic = self.topic_edit.text().strip() or "hardware/01001642"
        try:
            self._client = mqtt.MQTTClient(
                host=host,
                port=port,
                client_id=f"pywave_{utils.uuid()[0:8]}",
                auto_connect=True,
                reconnect_interval=5,
            )
            self._listener = _ZCenterListener(self._bus, topic)
            self._client.add_listener(self._listener)
            self._client.connect()
            self.statusBar().showMessage(f"连接中 {host}:{port}")
        except Exception as e:
            self.statusBar().showMessage(f"连接异常: {e}")

    def disconnect_mqtt(self) -> None:
        try:
            if self._client and self._listener:
                self._client.remove_listener(self._listener)
            if self._client:
                self._client.disconnect()
        except Exception:
            pass
        self._client = None
        self._listener = None
        self.statusBar().showMessage("未连接")

    def toggle_pause(self) -> None:
        self._paused = not self._paused
        self.wave.set_paused(self._paused)

    def zoom_in(self) -> None:
        self.zoom_label.setText(f"{round(self.wave.zoom_by(1.25) * 100)}%")

    def zoom_out(self) -> None:
        self.zoom_label.setText(f"{round(self.wave.zoom_by(0.8) * 100)}%")

    def zoom_reset(self) -> None:
        self.zoom_label.setText(f"{round(self.wave.set_zoom(0.5) * 100)}%")

    def fill_fake(self) -> None:
        import math

        if self._fake_timer is not None:
            self._fake_timer.stop()
        self._fake_t = 0
        self._fake_timer = QTimer(self)
        self._fake_timer.setInterval(40)

        def tick() -> None:
            self._fake_t += 1
            t = self._fake_t
            if t > 400:
                self._fake_timer.stop()
                return
            phase = (t * 8) % 160
            ecg = []
            for i in range(8):
                p = (phase + i) % 160
                v = 512 + math.sin((t * 8 + i) / 20) * 20
                if 0 <= p < 2:
                    v += 120
                elif 2 <= p < 4:
                    v -= 40
                ecg.append(v)
            resp = [512 + math.sin(t / 8) * 80]
            spo2 = [
                max(0, min(100, round(50 + math.sin(t / 2.0) * 35))),
                max(0, min(100, round(50 + math.sin((t + 0.5) / 2.0) * 35))),
            ]
            self.wave.add_samples("ecg", ecg)
            self.wave.add_samples("chest", resp)
            self.wave.add_samples("spo2", spo2)

        self._fake_timer.timeout.connect(tick)
        self._fake_timer.start()

    def closeEvent(self, event) -> None:  # noqa: N802
        self.disconnect_mqtt()
        super().closeEvent(event)


def main() -> int:
    app = QApplication(sys.argv)
    win = DemoWindow()
    qtlib.move_center2(win)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
