import os
import sys

from PyQt6.QtCore import QUrl, QObject, pyqtSlot, pyqtSignal

SIGNAL = pyqtSignal(str)
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication, QMainWindow

import qtlib

from src.pylib import logger

log = logger.get_logger()


# 定义与 JavaScript 交互的对象
class Bridge(QObject):
    # 定义一个信号，可以在 Python 中触发，在 JavaScript 中接收
    messageReceived = SIGNAL

    @pyqtSlot(str)
    def receiveMessage(self, message):
        log.info(f"Received message from JavaScript: {message}")
        # print(f"Received message from JavaScript: {message}")
        # 在 Python 中处理消息
        self.messageReceived.emit("Hello from Python!")  # 发送消息回 JavaScript


class Browser(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("PyQt6 Web Browser with JS Interaction")
        # self.setGeometry(100, 100, 1200, 800)

        self.browser = QWebEngineView()

        # 加载一个简单的 HTML 页面
        # self.browser.setHtml(IO.read_as_utf8(f"{os.getcwd()}/webview.html"))
        self.browser.load(QUrl(f"file:///{os.getcwd().replace("\\", "/")}/webview.html"))
        # self.browser.load(QUrl("http://baidu.com"))

        # 创建一个桥对象，并将其绑定到 WebChannel
        self.bridge = Bridge()
        self.channel = QWebChannel()
        self.channel.registerObject("qtBridge", self.bridge)
        self.browser.page().setWebChannel(self.channel)

        # 连接 Python 信号到 JavaScript 函数
        self.bridge.messageReceived.connect(self.sendToJavaScript)

        self.setCentralWidget(self.browser)

    def sendToJavaScript(self, message):
        # 通过执行 JavaScript，将消息发送回页面
        self.browser.page().runJavaScript(f"receiveMessageFromPython('{message}');")



if __name__ == "__main__":
    print("\n")

    app = QApplication(sys.argv)
    window = Browser()

    window.setGeometry(0, 0, qtlib.screen_width(scale=5/7), qtlib.screen_height(scale=4/5))
    qtlib.move_center(window)
    window.show()

    sys.exit(app.exec())
    ...