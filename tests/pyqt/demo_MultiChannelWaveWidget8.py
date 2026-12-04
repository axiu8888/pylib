"""
MQTT → 同时绘制 8 台设备（左 4 / 右 4）

    pip install -e ".[pyqt]"
    python tests/pyqt/demo_MultiChannelWaveWidget8.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_SRC = _ROOT / "src"
sys.path.insert(0, str(_SRC))

from PySide6.QtCore import QObject, Signal, Slot
from PySide6.QtWidgets import QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from pylib import mqtt
from pylib.core import utils
from pylib.hsrg import collector
from pylib.pyqt import MultiChannelWaveWidget, default_monitor_channels, feed_wave_from_packet, qtlib

# 默认 8 台；可在工具栏改成逗号分隔的 deviceId
DEFAULT_DEVICES = ["01001375", "01001550", "01001088", "01001642", "01001804", "01000498", "01001100", "01001200"]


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
    """单设备三通道波形。"""

    def __init__(self, channel_opts, parent=None, zoom: float = 0.5):
        super().__init__(parent)
        self._waves: dict[str, MultiChannelWaveWidget] = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(1)
        stretch = {"ecg": 2, "chest": 1, "spo2": 1}
        for opt in channel_opts:
            w = MultiChannelWaveWidget(channels=[opt], grid_rows=1, grid_cols=1, px_per_second=200, zoom=zoom, bg_color="#1a1a1a", minimum_height=28)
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


class DevicePanel(QFrame):
    """一台设备：标题 + 生命体征 + 波形。"""

    def __init__(self, device_id: str, parent=None, zoom: float = 0.5):
        super().__init__(parent)
        self.device_id = device_id.strip().lower()
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet("DevicePanel { background: #121212; border: 1px solid #333; border-radius: 2px; }")

        self.title = QLabel(device_id or "—")
        self.title.setStyleSheet("color: #e0e0e0; font-weight: 600; font-size: 12px;")
        self.vitals = QLabel("HR —  RR —  SpO2 —")
        self.vitals.setStyleSheet("color: #9e9e9e; font-size: 11px;")

        head = QHBoxLayout()
        head.setContentsMargins(6, 4, 6, 2)
        head.setSpacing(8)
        head.addWidget(self.title)
        head.addStretch(1)
        head.addWidget(self.vitals)

        self.wave = ChannelStack(default_monitor_channels(), zoom=zoom)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(0)
        lay.addLayout(head)
        lay.addWidget(self.wave, 1)

    def set_device_id(self, device_id: str) -> None:
        self.device_id = device_id.strip().lower()
        self.title.setText(device_id or "—")

    def feed(self, pkg) -> None:
        feed_wave_from_packet(self.wave, pkg)
        self.vitals.setText(f"HR {getattr(pkg, 'hr', '—')}  " f"RR {getattr(pkg, 'rr', '—')}  " f"SpO2 {getattr(pkg, 'spo2', '—')}")

    def clear_all(self) -> None:
        self.wave.clear_all()
        self.vitals.setText("HR —  RR —  SpO2 —")

    def set_paused(self, paused: bool) -> None:
        self.wave.set_paused(paused)

    def zoom_by(self, factor: float) -> float:
        return self.wave.zoom_by(factor)

    def set_zoom(self, z: float) -> float:
        return self.wave.set_zoom(z)


class DemoWindow8(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("pylib · MQTT zCenter · 8 设备")
        self.resize(1600, 900)

        self.host_edit = QLineEdit("pr.sensecho.com")
        self.host_edit.setMaximumWidth(160)
        self.port_edit = QLineEdit("2883")
        self.port_edit.setFixedWidth(56)
        self.topic_edit = QLineEdit("hardware/+")
        self.topic_edit.setMaximumWidth(140)
        self.devices_edit = QLineEdit(",".join(DEFAULT_DEVICES))
        self.devices_edit.setPlaceholderText("8 个 deviceId，逗号分隔")
        self.zoom_label = QLabel("50%")

        self._panels: list[DevicePanel] = []
        self._panel_by_id: dict[str, DevicePanel] = {}
        self._zoom = 0.5

        grid = QGridLayout()
        grid.setContentsMargins(4, 4, 4, 4)
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(6)
        # 左列 row0..3，右列 row0..3
        for i in range(8):
            panel = DevicePanel(DEFAULT_DEVICES[i], zoom=self._zoom)
            self._panels.append(panel)
            row, col = i % 4, i // 4
            grid.addWidget(panel, row, col)
        for r in range(4):
            grid.setRowStretch(r, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        self._rebuild_index()

        self._client: mqtt.MQTTClient | None = None
        self._listener: _ZCenterListener | None = None
        self._bus = _PacketBus()
        self._bus.packet.connect(self._on_packet)
        self._bus.status.connect(lambda t: self.statusBar().showMessage(t))
        self._paused = False
        self._pkt_count = 0

        bar = QHBoxLayout()
        bar.setContentsMargins(6, 4, 6, 4)
        bar.setSpacing(4)
        for w in (QLabel("Host"), self.host_edit, QLabel("Port"), self.port_edit, QLabel("Topic"), self.topic_edit, QLabel("Devices"), self.devices_edit):
            bar.addWidget(w)
        for text, slot in [("应用设备", self.apply_devices), ("连接", self.connect_mqtt), ("断开", self.disconnect_mqtt), ("暂停", self.toggle_pause), ("清屏", self.clear_all), ("−", self.zoom_out), ("+", self.zoom_in), ("复位", self.zoom_reset)]:
            b = QPushButton(text)
            b.setFixedHeight(28)
            b.clicked.connect(slot)
            bar.addWidget(b)
        bar.addWidget(self.zoom_label)

        toolbar = QWidget()
        toolbar.setFixedHeight(36)
        toolbar.setLayout(bar)

        board = QWidget()
        board.setLayout(grid)

        root = QWidget()
        lay = QVBoxLayout(root)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(toolbar)
        lay.addWidget(board, 1)
        self.setCentralWidget(root)
        self.statusBar().showMessage("未连接 · 左右各 4 台")

    def _parse_devices(self) -> list[str]:
        parts = [p.strip() for p in self.devices_edit.text().split(",")]
        ids = [p for p in parts if p]
        while len(ids) < 8:
            ids.append("")
        return ids[:8]

    def _rebuild_index(self) -> None:
        self._panel_by_id.clear()
        for panel in self._panels:
            if panel.device_id:
                self._panel_by_id[panel.device_id] = panel

    def apply_devices(self) -> None:
        ids = self._parse_devices()
        for panel, did in zip(self._panels, ids):
            panel.set_device_id(did)
            panel.clear_all()
        self._rebuild_index()
        self.statusBar().showMessage("设备: " + ", ".join(d or "—" for d in ids))

    @Slot(object)
    def _on_packet(self, pkg) -> None:
        did = str(getattr(pkg, "deviceId", "") or "").strip().lower()
        panel = self._panel_by_id.get(did)
        if panel is None:
            return
        panel.feed(pkg)
        self._pkt_count += 1
        if self._pkt_count % 20 == 0:
            self.statusBar().showMessage(f"{did}  sn={getattr(pkg, 'packageSn', '-')}  " f"HR={getattr(pkg, 'hr', '-')}  pkts={self._pkt_count}")

    def connect_mqtt(self) -> None:
        self.apply_devices()
        self.disconnect_mqtt()
        host = self.host_edit.text().strip()
        try:
            port = int(self.port_edit.text().strip() or "1883")
        except ValueError:
            QMessageBox.warning(self, "参数错误", "端口必须是数字")
            return
        topic = self.topic_edit.text().strip() or "hardware/+"
        try:
            self._client = mqtt.MQTTClient(host=host, port=port, client_id=f"pywave8_{utils.uuid()[0:8]}", auto_connect=True, reconnect_interval=5)
            self._listener = _ZCenterListener(self._bus, topic)
            self._client.add_listener(self._listener)
            self._client.connect()
            self._pkt_count = 0
            self.statusBar().showMessage(f"连接中 {host}:{port}  topic={topic}")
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

    def clear_all(self) -> None:
        for p in self._panels:
            p.clear_all()

    def toggle_pause(self) -> None:
        self._paused = not self._paused
        for p in self._panels:
            p.set_paused(self._paused)

    def zoom_in(self) -> None:
        z = 1.0
        for p in self._panels:
            z = p.zoom_by(1.25)
        self._zoom = z
        self.zoom_label.setText(f"{round(z * 100)}%")

    def zoom_out(self) -> None:
        z = 1.0
        for p in self._panels:
            z = p.zoom_by(0.8)
        self._zoom = z
        self.zoom_label.setText(f"{round(z * 100)}%")

    def zoom_reset(self) -> None:
        z = 0.5
        for p in self._panels:
            z = p.set_zoom(0.5)
        self._zoom = z
        self.zoom_label.setText(f"{round(z * 100)}%")

    def closeEvent(self, event) -> None:  # noqa: N802
        self.disconnect_mqtt()
        super().closeEvent(event)


def main() -> int:
    app = QApplication(sys.argv)
    win = DemoWindow8()
    qtlib.move_center2(win)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
