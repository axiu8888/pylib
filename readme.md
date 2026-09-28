
# 说明


## 配置nexus

```
创建 pypi-hosted
创建 pypi-proxy, 代理地址: http://mirrors.aliyun.com/pypi/
创建 pypi-group
```


## 打包上传

```
python.exe -m pip install --upgrade pip
```

安装打包工具
```
pip install setuptools wheel
```

安装上传工具
```
pip install twine
```

打包
```
python setup.py sdist bdist_wheel
```

上传
```

twine upload --repository-url http://192.168.1.200:9001/repository/pypi-hosted/ -u admin -p admin123 dist/*

twine upload --repository-url http://127.0.0.1:9001/repository/pypi-hosted/ -u admin -p admin123 dist/*

```


测试下载依赖
```

pip3 install pylib --index-url=http://admin:admin123@192.168.1.200:9001/repository/pypi-group/simple --trusted-host=192.168.1.200

pip3 install pylib --index-url=http://admin:admin123@127.0.0.1:9001/repository/pypi-group/simple --trusted-host=127.0.0.1

```

## PySide6 多通道波形（MQTT + zCenter）

对齐前端 `MultiChannelWave` / `MultiWaveMqttDemo`：

```bash
pip install -e ".[pyqt]"
python tests/pyqt/demo_MultiChannelWaveWidget.py
```

默认订阅 `hardware/+`，用 `collector.parser.parse_zcenter` 解析后绘制心电 / 胸腹呼吸 / 血氧。

```python
from pylib.pyqt import MultiChannelWaveWidget, default_monitor_channels, feed_wave_from_packet
from pylib.hsrg import collector
```
