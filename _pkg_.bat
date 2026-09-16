call rm -r .\dist
call rm -r .\build
call pip install twine
call python setup.py sdist bdist_wheel
call twine upload --repository-url http://192.168.1.200:9001/repository/pypi-hosted/ -u admin -p admin123 dist/*
@REM call twine upload --repository-url http://127.0.0.1:9001/repository/pypi-hosted/ -u admin -p admin123 dist/*

@REM
@REM call pip install pylib --index-url=http://admin:admin123@192.168.1.200:9001/repository/pypi-group/simple --trusted-host=192.168.1.200
@REM call pip install pylib --index-url=http://admin:admin123@127.0.0.1:9001/repository/pypi-group/simple --trusted-host=127.0.0.1
@REM