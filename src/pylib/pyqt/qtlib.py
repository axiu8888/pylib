from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QWidget


def screen():
    """
    主屏幕宽高
    """
    return QGuiApplication.primaryScreen().geometry()


def screen_width(scale: float = 1.0):
    """
    获取屏幕宽度的百分比
    :param scale: 缩放比
    :return: 返回计算的宽度
    """
    return int(screen().width() * scale)


def screen_height(scale: float = 1.0):
    """
    获取屏幕高度的百分比
    :param scale: 缩放比
    :return: 返回计算的高度
    """
    return int(screen().height() * scale)


def move_center(window: QWidget, container: QWidget = None):
    """
    移动到屏幕中间
    :param window: 组件
    :param container: 相对于的父容器
    """
    container = screen() if container is None else container
    window.move(int(container.width() / 2 - window.width() / 2), int(container.height() / 2 - window.height() / 2))


def move_center2(window: QWidget):
    """
    窗口居中
    :param window: 窗口界面
    """
    qr = window.frameGeometry()
    cp = window.screen().availableGeometry().center()
    qr.moveCenter(cp)
    window.move(qr.topLeft())

