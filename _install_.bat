
python.exe -m pip install --upgrade pip
@REM pip install pylib --index-url=http://admin:admin123@127.0.0.1:9001/repository/pypi-group/simple --trusted-host=192.168.1.200
@REM pip install pylib --index-url=http://admin:admin123@192.168.1.200:9001/repository/pypi-group/simple --trusted-host=192.168.1.200
@REM pip install pylib --index-url=http://admin:admin123@198.sensecho.com:9001/repository/pypi-group/simple --trusted-host=192.168.1.200
pip install -r requirements.txt
