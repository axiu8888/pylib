import time

from src.pylib import get_logger, dateutils, Mqtt, binary
from src.pylib.hsrg import ZCenterPacket, parser

log = get_logger()

# host = '192.168.1.198'
host = '192.168.1.204'
port = 1883
# topic = "hardware/#"



if __name__ == '__main__':
    print("\n")


    prev_sn = [-1]
    prev_time = [dateutils.now()]

    def print_msg(zp: ZCenterPacket, payload: bytes):
        lost = ""
        if prev_sn[0] > 0 and (zp.packageSn - prev_sn[0]) != 1:
            lost = f"检测到丢包: {(zp.packageSn - prev_sn[0]) - 1}, "
            # log.info(f"{lost}{zp.deviceId}, {zp.packageSn}, {dateutils.fmt(zp.time)}, {json.dumps(vars(zp))}")
            # log.info(f"{lost}{zp.deviceId}, {zp.packageSn}, {dateutils.fmt(zp.time)}")
        log.info(f"{lost}{zp.deviceId}, {zp.packageSn}, {dateutils.fmt(zp.time)}, spo2: {zp.spo2}, 间隔: {int(dateutils.diff(prev_time[0]) * 1000)}, hex: {binary.bytes_to_hex(payload)}")
        prev_sn[0] = zp.packageSn
        prev_time[0] = dateutils.now()

    m = Mqtt(host=host, port=port, forever=True, reconnect_on_failure=True)

    topic = "hardware/+"
    m.on_message = lambda c, userdata, msg: print_msg(parser.parse_zcenter(msg.payload), msg.payload)  # 解析数据，打印

    m.on_connect = lambda c, userdata, flags, code: m.subscribe(topic)  # 订阅主题
    m.connect_start()


    time.sleep(1024 << 10)#waitFor

    ...
