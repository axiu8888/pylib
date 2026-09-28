from setuptools import setup, find_packages

setup(
    name="pylib",  # 包名
    version="0.3.18",  # 版本号
    # dynamic = ["version"]
    author="dingxiuan",
    author_email="dingxiuan@163.com",
    description="python工具",
    # packages=find_packages(),  # 自动查找包
    package_dir={"": "src"},  # 指定包的根目录为 src
    packages=find_packages(where="src"),  # 查找 src 目录下的包
    install_requires=[  # 依赖项
        #"setuptools>=70.0.0",
        "pytz>=2025.1",            # 时区
        "tzlocal>=5.3.1",          # 时区
        "schedule>=1.2.2",         # 调度
        "requests>=2.30.0",        # http请求
        "urllib3<=2.5.0",          # http请求
        "python-dateutil>=2.9.0",  # 日期格式化
        "pytz>=2025.1",
        "PyMySQL>=1.1.1",          # mysql
        "psycopg2>=2.9.10",        # postgresql
        "influxdb>=5.3.2",         # influxdb
        "msgpack>=1.1.0",
        "paho-mqtt>=2.1.0",        # mqtt
        "watchdog>=6.0.0",         # 文件监听
        "bleak>=3.0.0",            # 蓝牙
        "pyserial>=3.5",           # 串口
        "openpyxl>=3.1.5",         # excel
        "pymitter>=1.1.3",         # eventbus
        "snowflake-id>=1.0.2",     # snowflake-id
        "redis>=7.1.0",            # redis
        "pymongo>=4.8.0",          # mongodb
    ],
    extras_require={
        ':sys_platform == "win32"': ["pywin32"],
        "pyqt": [
            "PySide6>=6.5",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",  # Python 版本要求
)
