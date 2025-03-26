#!/bin/bash

# 升级pip
python.exe -m pip install --upgrade pip

# 安装打包工具
pip install setuptools wheel
# 安装上传工具
pip install twine

# 打包
python setup.py sdist bdist_wheel

# 上传包
twine upload --repository-url http://192.168.1.200:9001/repository/pypi-hosted/ -u admin -p admin123 dist/*
#twine upload --repository-url http://127.0.0.1:9001/repository/pypi-hosted/ -u admin -p admin123 dist/*
