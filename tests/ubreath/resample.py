

from math import gcd

import numpy as np


def resample(arr, target_len):
    """
    把一维数组线性插值重采样到 target_len 个点。

    参数:
        arr:        原始数组（list / tuple / np.ndarray）
        target_len: 目标长度（正整数）

    返回:
        np.ndarray，长度为 target_len
    """
    arr = np.asarray(arr, dtype=float)
    m = len(arr)

    if target_len <= 0:
        raise ValueError("target_len 必须为正整数")
    if m == 0:
        raise ValueError("输入数组不能为空")
    if m == target_len:
        return arr.copy()
    if m == 1:
        return np.full(target_len, arr[0], dtype=float)

    x_old = np.linspace(0, 1, m)            # 原数组的相对位置
    x_new = np.linspace(0, 1, target_len)   # 目标相对位置
    return np.interp(x_new, x_old, arr)


def lcm(a, b):
    return a * b // gcd(a, b)
