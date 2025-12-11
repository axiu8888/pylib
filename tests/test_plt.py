import json

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from src.pylib import logger, JsonEncoder, IO
from src.pylib.hsrg import collector

log = logger.get_logger()


def show_xiaofei_che():
    che = 'E:/.tmp/cache/优呼吸/小肺/0417/2.CHE'
    with open(che, 'rb+') as f:
        file_head = collector.parser.parse_header(f.read(576))
        log.info(f"{che},  {json.dumps(file_head)}")
        device_id = file_head['deviceId'] if 'deviceId' in file_head else '11001234'
        points = [[]]
        while f.readable():
            data = f.read(576)
            if len(data) < 576 or not data:
                break
            hp = collector.parser.parse_packet(data=data, device_id=device_id)
            points[0].extend(hp.rawRespList)

        plt.plot(points[0])
        # plt.plot(x, y, 'o--')
        plt.show()
    ...


def show_naodian():
    dta_file = 'E:/.tmp/cache/znsx/umind-sleep__0cf3ee4a9fc1.txt'
    lines = IO.read_lines(dta_file)

    points = []
    for line in lines:
        line_json = json.loads(line.split("  ==>: ")[1])
        if line_json['type'] == 'UP_EEG_DATA':
            points.extend(line_json['data'])
            ...
        ...

    plt.plot(points)
    # plt.plot(x, y, 'o--')
    plt.show()
    ...


def show_echPatch_cache():
    # data_file = f'E:/.tmp/开发中/采集箱-心电贴/心电贴/10/YM1ECG4D__ecg.txt'
    data_file = f'D:/code/company/backend/znsx-v6/support/algorithm/build/resources/test/心研电极贴_20250924/YM1ECG4D__ecg.txt'
    with open(data_file, 'r+') as f:
        points = [[], []]
        while f.readable():
            line = f.readline()
            if line and len(line.strip()) > 0:
                p = JsonEncoder.loads(line)
                points[0].extend(p['ecg'])
                points[1].extend(p['rawEcg'])
            else:
                break

        plt.plot(points[0])
        plt.plot(points[1])
        # plt.plot(x, y, 'o--')
        plt.show()
    ...


def show_xy():
    # 创建示例数据
    x = np.linspace(0, 10, 100)  # 0到10之间的100个点
    y = np.sin(x)

    # 基础线图
    plt.figure(figsize=(10, 6))  # 设置图形大小
    plt.plot(x, y, label='sin(x)')  # 绘制线图

    # 添加标题和标签
    plt.title('正弦函数图像')
    plt.xlabel('X 轴')
    plt.ylabel('Y 轴')

    # 添加图例
    plt.legend()

    # 显示网格
    plt.grid(True, alpha=0.3)

    # 显示图形
    plt.show()
    pass

def show_subPlt():
    # 创建数据
    x = np.linspace(0, 10, 20)
    y1 = np.sin(x)
    y2 = np.cos(x)
    y3 = x ** 2 / 50

    # 创建子图
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))

    # 1. 线图
    axes[0, 0].plot(x, y1, 'b-', linewidth=2, label='sin(x)')
    axes[0, 0].plot(x, y2, 'r--', linewidth=2, label='cos(x)')
    axes[0, 0].set_title('线图')
    axes[0, 0].legend()
    axes[0, 0].grid(True, alpha=0.3)

    # 2. 散点图
    axes[0, 1].scatter(x, y1, c='red', s=50, alpha=0.7, label='sin(x)')
    axes[0, 1].scatter(x, y2, c='blue', s=50, alpha=0.7, label='cos(x)')
    axes[0, 1].set_title('散点图')
    axes[0, 1].legend()

    # 3. 柱状图
    axes[1, 0].bar(x, y3, alpha=0.7, color='green')
    axes[1, 0].set_title('柱状图')

    # 4. 阶梯图
    axes[1, 1].step(x, y1, where='mid', label='sin(x)')
    axes[1, 1].step(x, y2, where='mid', label='cos(x)')
    axes[1, 1].set_title('阶梯图')
    axes[1, 1].legend()

    # 调整子图间距
    plt.tight_layout()
    plt.show()
    pass


def show_multiPlt2():
    # 创建示例数据
    np.random.seed(42)
    dates = pd.date_range('2023-01-01', periods=100, freq='D')
    x = np.arange(100)

    # 创建多个Y列数据
    data = {
        '日期': dates,
        '产品A': 50 + np.cumsum(np.random.randn(100) * 0.5),
        '产品B': 30 + np.cumsum(np.random.randn(100) * 0.3),
        '产品C': 70 + np.cumsum(np.random.randn(100) * 0.7),
        '产品D': 40 + np.cumsum(np.random.randn(100) * 0.4)
    }

    df = pd.DataFrame(data)

    # 绘制多线趋势图
    plt.figure(figsize=(12, 8))

    # 绘制每条线
    plt.plot(df['日期'], df['产品A'], label='产品A', linewidth=2, marker='o', markersize=3)
    plt.plot(df['日期'], df['产品B'], label='产品B', linewidth=2, marker='s', markersize=3)
    plt.plot(df['日期'], df['产品C'], label='产品C', linewidth=2, marker='^', markersize=3)
    plt.plot(df['日期'], df['产品D'], label='产品D', linewidth=2, marker='d', markersize=3)

    # 美化图形
    plt.title('多个产品销量趋势图', fontsize=16, fontweight='bold')
    plt.xlabel('日期', fontsize=12)
    plt.ylabel('销量', fontsize=12)
    plt.legend(loc='best')
    plt.grid(True, alpha=0.3)
    plt.xticks(rotation=45)

    # 自动调整布局
    plt.tight_layout()
    plt.show()


if __name__ == '__main__':
    print("\n")

    show_naodian()
    # show_xy()
    # show_subPlt()
    # show_multiPlt2()

    ...
