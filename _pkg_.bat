rm -r .\dist\ && rm -r .\build\
python setup.py sdist bdist_wheel
twine upload --repository-url http://192.168.1.200:9001/repository/pypi-hosted/ -u admin -p admin123 dist/*