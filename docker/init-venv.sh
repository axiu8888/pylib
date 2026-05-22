#!/bin/bash

#cd /opt/app/
dir=$PWD

echo "初始化 $dir/.venv ..."

# 安装 venv 支持（如果还没有）
apt update -y
apt install -y python3-venv python3-full

# 创建虚
python3 -m venv $dir/.venv

# 激活
source $dir/.venv/bin/activate

# 检查
echo "------------------------------------------------------------"
echo "which python: $(which python)"
echo "which pip: $(which pip)"
echo "------------------------------------------------------------"

# 安装依赖
pip3 install -r requirements.txt

