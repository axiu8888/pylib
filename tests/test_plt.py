import json

from matplotlib import pyplot as plt

from src.pylib import get_logger, utils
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


if __name__ == '__main__':
    print("\n")

    show_naodian()

    ...
