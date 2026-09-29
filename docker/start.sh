#!/bin/bash

#sleep 99999

dir=/opt/app/
cd $dir

# 更新环境
#apt-get update -y
#apt-get install vim ffmpeg libsm6 libxext6  -y

#pip install --upgrade pip
## 安装pylib依赖
#pip uninstall pylib -y
#pip install pylib --index-url=http://198.sensecho.com:9001/repository/pypi-group/simple --trusted-host=198.sensecho.com
#pip install pylib --index-url=http://192.168.1.200:9001/repository/pypi-group/simple --trusted-host=198.sensecho.com
pip3 install -r requirements.txt
bash /opt/app/docker/_pylib_.sh


# 关闭 Flask Debug 模式
export FLASK_ENV=production
export FLASK_DEBUG=0
# 关闭 Django Debug 模式
export DJANGO_DEBUG=False

# 公共库
#export PYTHONPATH=$PYTHONPATH:'/opt/app/lib'

#name=app
#sitePackagesDir=$(python -c "import site; print('\n'.join(site.getsitepackages()))")
#rm -r $sitePackagesDir/$name
#ln -s /opt/app/  $sitePackagesDir/$name
#cd $sitePackagesDir/$name

mkdir -p ./logs
logName=./logs/trace.log
python -O server.py --debug=False > >(tee -a $logName) 2> >(tee -a $logName >&2)
# python -0 xxx.py 中的 -0 表示是非debug模式启动

