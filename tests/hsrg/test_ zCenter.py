"""
模拟程序
"""
import json

from src.pylib import get_logger, dateutils, binary
from src.pylib.hsrg import ZCenterClient, types, AlarmStatus

log = get_logger()

if __name__ == '__main__':
    print("\n")


    prev_sn = [-1]

    def on_message(zp, address, data):
        if zp:
            lost = ""
            if prev_sn[0] > 0 and (zp.packageSn - prev_sn[0]) != 1:
                lost = f"检测到丢包: {(zp.packageSn - prev_sn[0]) - 1}, "
            # log.info(f"{lost}{zp.deviceId}, {zp.packageSn}, {dateutils.fmt(zp.time)}, {json.dumps(vars(zp))}")
            log.info(f"{zp.deviceId}, {zp.packageSn}"
                     f", 体温报警: {AlarmStatus.getTemperatureAlarm(zp)}"
                     f", 血压报警: {binary.bytes_to_binary(data=[data[658]])}"
                     f", 收缩压报警: {data[658] & 0b00000011}"
                     f", 舒张压报警: {(data[658] & 0b00001100) >> 2}"
                     f", data[{len(data)}]: {binary.bytes_to_hex(data=data)}"
                     f"")
            # log.info(f"{address}, hr: {zp.hr}, rr: {zp.rr}, spo2: {zp.spo2} {json.dumps(zp.__dict__)}")
            prev_sn[0] = zp.packageSn
        else:
            log.debug(f"心跳: {address}")
            # pass


    zcenter = ZCenterClient(port=2899, on_message=on_message, allowNone=True)
    # zcenter.remote = ("192.168.110.157", 52014)
    zcenter.remote = ("192.168.1.204", 52014)

    log.info(f"启动 zCenter : {zcenter.port()}")

    # zcenter.device_patients["20071204"] = "6511f3b2bcbe47aa8d181e514b4dcaee"
    zcenter.ward_code = 'HGO9GOASNA'
    zcenter.type = types[0] if not zcenter.ward_code else types[1]

    log.info("start...")
    # threading.Thread(target=zcenter.send_at_time, name='simulator').start() # 异步发送
    zcenter.send_at_time() # 同步发送

    pass