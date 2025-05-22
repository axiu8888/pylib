import platform


def is_bt_enabled():
    sys_name = platform.system().lower()
    if sys_name == 'windows':
        try:
            import subprocess
            result = subprocess.run(args=["powershell", "-Command", "(Get-Service -Name bthserv).Status"],
                                    capture_output=True,
                                    text=True)
            if "Running" in result.stdout:
                return True
            else:
                return False
        except Exception as e:
            return False
    elif sys_name == 'linux':
        import subprocess
        try:
            result = subprocess.run(["hciconfig", "hci0"], capture_output=True, text=True)
            return "UP" in result.stdout
        except Exception as e:
            return False
    elif sys_name == 'darwin':
        import subprocess
        try:
            result = subprocess.run(["blueutil", "--power"], capture_output=True, text=True)
            return "1" in result.stdout
        except Exception as e:
            return False
    else:
        raise Exception("不支持的系统")

