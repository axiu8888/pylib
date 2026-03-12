from src.pylib import IO, dateutils, JsonEncoder, logger

from matplotlib import pyplot as plt

log = logger.get_logger()


def test_data_duration():

    # file = "./tmp/mattress.txt"
    file = "./tmp/wave__662540000019.txt"
    lines = IO.read_lines(file)

    prevAt = None
    for line in lines:
        if len(line) <= 0: continue
        rcv_time = dateutils.parse(line[:line.index(', ')], dateutils.YmdHMSF)
        msg = JsonEncoder.loads(line.split(" ====>: ")[1])
        try:
            if 'msgType' not in msg: continue
            if prevAt is None:
                prevAt = rcv_time
            if msg['msgType'] == 3:
                log.info(f"间隔: {rcv_time.timestamp() - prevAt.timestamp()}")
                prevAt = rcv_time
        except Exception as e:
            log.exception(e)
        ...

    pass

def test_txt():

    txtFile = "E:/.tmp/cache/mattress/662450000075.txt"
    lines = IO.read_lines(txtFile)

    points = [[], []]
    for line in lines:
        if len(line.strip()) <= 0: continue
        data = JsonEncoder.loads(line)
        if data['cmdType'] == 'bcg_data':
            points[0].extend(data['msg'][0])
            points[1].extend(data['msg'][1])

    plt.plot(points[0])
    plt.plot(points[1])
    # plt.plot(x, y, 'o--')
    plt.show()

    pass



if __name__ == '__main__':

    # test_data_duration()
    test_txt()

    pass
