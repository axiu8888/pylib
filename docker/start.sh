#!/bin/bash
#chkconfig:2345 10 90 
#description

# 依赖包的位置
#/usr/local/lib/python3.12/site-packages

dir=/opt/app/
cd $dir

# 更新环境
apt-get update -y
apt-get install -y \
  vim \
  curl \
  ffmpeg libsm6 libxext6

pip install --upgrade pip

# 安装pylib依赖
#pip install pylib --index-url=http://admin:admin123@192.168.1.200:9001/repository/pypi-group/simple --trusted-host=192.168.1.200

# 安装依赖
#pip install camelot-py[cv]
pip3 install -r requirements.txt


# 关闭 Flask Debug 模式
export FLASK_ENV=production
export FLASK_DEBUG=0
# 关闭 Django Debug 模式
export DJANGO_DEBUG=False

# 公共库
export PYTHONPATH=$PYTHONPATH:'/opt/app/lib'
#export PYTHONPATH=$PYTHONPATH:'/opt/app/clib'

mkdir -p ./logs
python -O server.py --debug=False >> ./logs/trace.log 2>&1


# python -0 xxx.py 中的 -0 表示是非debug模式启动