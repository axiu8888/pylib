import json
import os

from matplotlib import pyplot as plt

from src.pylib import get_logger, utils, JsonEncoder
from src.pylib.hsrg import parser


log = get_logger()


def show_xiaofei_che():
    che = 'E:/.tmp/cache/优呼吸/小肺/0417/2.CHE'
    with open(che, 'rb+') as f:
        file_head = parser.parse_header(f.read(576))
        log.info(f"{che},  {json.dumps(file_head)}")
        device_id = file_head['deviceId'] if 'deviceId' in file_head else '11001234'
        points = [[]]
        while f.readable():
            data = f.read(576)
            if len(data) < 576 or not data:
                break
            hp = parser.parse_packet(data=data, device_id=device_id)
            points[0].extend(hp.rawRespList)

        plt.plot(points[0])
        # plt.plot(x, y, 'o--')
        plt.show()
    ...



def show_naodian():
    dta_file = 'E:/.tmp/cache/znsx/umind-sleep__0cf3ee4a9fc1.txt'
    lines = utils.read_lines(dta_file)

    points = []
    for line in lines:
        line_json = json.loads(line.split("  ==>: ")[1])
        if line_json['type'] == 'UP_EEG_DATA':
            points.extend(line_json['data'])
            ...
        ...

    plt.plot(points)
    # plt.plot(x, y, 'o--')
    plt.show()
    ...



def show_echPatch_cache():
    # data_file = f'E:/.tmp/开发中/采集箱-心电贴/心电贴/10/YM1ECG4D__ecg.txt'
    data_file = f'D:/code/company/backend/znsx-v6/support/algorithm/build/resources/test/心研电极贴_20250924/YM1ECG4D__ecg.txt'
    with open(data_file, 'r+') as f:
        points = [[], []]
        while f.readable():
            line = f.readline()
            if line and len(line.strip()) > 0:
                p = JsonEncoder.loads(line)
                points[0].extend(p['ecg'])
                points[1].extend(p['rawEcg'])
            else:
                break

        plt.plot(points[0])
        plt.plot(points[1])
        # plt.plot(x, y, 'o--')
        plt.show()
    ...




if __name__ == '__main__':
    print("\n")

    # show_naodian()
    show_echPatch_cache()

    ...
