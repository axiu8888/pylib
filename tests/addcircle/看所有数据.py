#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@Time:    2023-11-24 17:40 
@Author:   LAN Ke  
"""
import numpy as np
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False
import plotly.graph_objects as go
import pandas as pd
from plotly.subplots import make_subplots

if __name__ == '__main__':
    filepath = f"C:/Users/Administrator/Downloads/刘先生__20260617141412__90c3ae4dcfa0451bb47151f49846b494/addcircle.txt"

    with open(filepath) as f:
        a = f.readlines()
    all_x, all_y, all_z = [], [], []
    tt = []
    for i in a:
        print(i)
        cur = i
        try:
            if '"isAddCircle":"m"' in cur:
                pass
            else:
                cur_x = cur.split('}')[1].split('x')[1][2:].split(',')[0]
                cur_y = cur.split('}')[1].split('y')[1][2:].split(',')[0]
                cur_z = cur.split('}')[1].split('z')[1][2:].split(',')[0]
                cur_x = float(cur_x)
                cur_y = float(cur_y)
                cur_z = float(cur_z)

                cur_t = int(cur.split('"time":')[1].split(',')[0])
                tt.append(cur_t)

                all_x.append(cur_x)
                all_y.append(cur_y)
                all_z.append(cur_z)
        except BaseException:
            continue

    x_s, y_s, z_s = [], [], []
    tt = []
    for i in a:
        print(i)
        cur = i
        try:
            if '"isAddCircle":"m"' in cur:
                pass
            else:
                cur_x = cur.split('}')[2].split('x')[1][2:].split(',')[0]
                cur_y = cur.split('}')[2].split('y')[2][2:].split(',')[0]
                cur_z = cur.split('}')[2].split('z')[1][2:].split(',')[0]
                cur_x = float(cur_x)
                cur_y = float(cur_y)
                cur_z = float(cur_z)

                cur_t = int(cur.split('"time":')[1].split(',')[0])
                tt.append(cur_t)

                x_s.append(cur_x)
                y_s.append(cur_y)
                z_s.append(cur_z)
        except BaseException:
            continue

    # all_z_abs = np.abs(all_z)

    fig, ax = plt.subplots(nrows=6, ncols=1, sharex=True)
    ax[0].plot(all_x, 'o--', label='angle:X')
    ax[0].legend(loc=1, fontsize=25)
    ax[1].plot(all_y, 'o--', label='angle:Y')
    ax[1].legend(loc=1, fontsize=25)
    ax[2].plot(all_z, 'o--', label='angle:Z')
    # ax[2].plot(abs(all_z_abs), 'o--', label='angle:Zabs')
    ax[2].legend(loc=1, fontsize=25)
    ax[3].plot(x_s, 'o--', label='angularVelocity:X')
    ax[3].legend(loc=1, fontsize=25)
    ax[4].plot(y_s, 'o--', label='angularVelocity:Y')
    ax[4].legend(loc=1, fontsize=25)
    ax[5].plot(z_s, 'o--', label='angularVelocity:Z')
    # ax[2].plot(abs(all_z_abs), 'o--', label='angle:Zabs')
    ax[5].legend(loc=1, fontsize=25)
    fig.subplots_adjust(hspace=0)
    # plt.plot(np.abs(x), 'o--')
    plt.show()

    # cum_z = np.cumsum(z_s)
    # plt.plot(cum_z, 'o--')
    # plt.show()

    # fig, ax = plt.subplots(nrows=3, ncols=1, sharex=True)
    #
    # # plt.plot(np.abs(x), 'o--')
    # plt.show()

    # dates = pd.to_datetime(tt, unit='ms')
    dates = pd.to_datetime(tt, unit='ms').tz_localize('UTC').tz_convert('Asia/Shanghai')

    fig = make_subplots(
        rows=6, cols=1,
        shared_xaxes=True,  # 共享 x 轴（时间）
        vertical_spacing=0.05,
        subplot_titles=('X vs Time', 'Y vs Time', 'Z vs Time')
    )

    # 添加三条曲线
    fig.add_trace(go.Scatter(x=dates, y=all_x, mode='lines+markers', name='X'),
                  row=1, col=1)
    fig.add_trace(go.Scatter(x=dates, y=all_y, mode='lines+markers', name='Y'),
                  row=2, col=1)
    fig.add_trace(go.Scatter(x=dates, y=all_z, mode='lines+markers', name='Z'),
                  row=3, col=1)
    # 添加三条曲线
    fig.add_trace(go.Scatter(x=dates, y=x_s, mode='lines+markers', name='X'),
                  row=4, col=1)
    fig.add_trace(go.Scatter(x=dates, y=y_s, mode='lines+markers', name='Y'),
                  row=5, col=1)
    fig.add_trace(go.Scatter(x=dates, y=z_s, mode='lines+markers', name='Z'),
                  row=6, col=1)
    # 全局设置
    fig.update_layout(
        height=800,
        title_text='Timestamp, X, Y, Z in Beijing Time',
        template='plotly_white'
    )

    # 设置 x 轴格式
    fig.update_xaxes(
        tickformat='%Y-%m-%d %H:%M:%S',
        row=6, col=1)  # 只需对最下方子图设置即可

    # ---------------------------- 保存 ---------------------------- #
    # 1) 交互式网页
    fig.write_html(f'{filepath.replace(".txt", "")}.html', auto_open=True)
