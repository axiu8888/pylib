from matplotlib import pyplot as plt

from src.pylib import IO, dateutils, JsonEncoder, logger

log = logger.get_logger()


def test_data_duration():

    # file = "./tmp/mattress.txt"
    file = "./tmp/wave__662540000019.txt"
    lines = IO.read_lines(file)

    prevAt = None
    for line in lines:
        if len(line) <= 0:
            continue
        rcv_time = dateutils.parse(line[: line.index(", ")], dateutils.YmdHMSF)
        msg = JsonEncoder.loads(line.split(" ====>: ")[1])
        try:
            if "msgType" not in msg:
                continue
            if prevAt is None:
                prevAt = rcv_time
            if msg["msgType"] == 3:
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
        if len(line.strip()) <= 0:
            continue
        data = JsonEncoder.loads(line)
        if data["cmdType"] == "bcg_data":
            points[0].extend(data["msg"][0])
            points[1].extend(data["msg"][1])

    plt.plot(points[0])
    plt.plot(points[1])
    # plt.plot(x, y, 'o--')
    plt.show()

    pass


def test_rawData():
    txtFile = "tmp/2026-06-10.log"
    fw = IO.open_utf8(IO.newfile(txtFile.replace(".log", "rawData.txt")))

    def handle(line, lineNumber):
        if len(line.strip()) <= 0 or ", rawData ==>: " not in line:
            return
        data = JsonEncoder.loads(line.split(", rawData ==>: ")[1].strip())
        fw.write(JsonEncoder.dumps2(data))
        fw.write("\n")
        pass

    IO.read_lines_handle(txtFile, handle=handle)
    fw.flush()
    fw.close()
    pass


def test_rawData2():
    # txtFile = "tmp/mattress__20260610174557.txt"
    txtFile = "E:/.tmp/__Download/睡眠床垫/data__20260616/mattress__20220328100117.txt"
    fwRaw = open(IO.newfile(txtFile.replace(".txt", "__raw.txt")), mode="w+", encoding="utf-8", newline="\n")
    fwWave = open(IO.newfile(txtFile.replace(".txt", "__wave.txt")), mode="w+", encoding="utf-8", newline="\n")
    fwRates = open(IO.newfile(txtFile.replace(".txt", "__rates.txt")), mode="w+", encoding="utf-8", newline="\n")

    def handle(line, lineNumber):
        if len(line.strip()) >= 0:
            if "[raw_data, 原始数据] -->: " in line:
                data = JsonEncoder.loads(line.split("[raw_data, 原始数据] -->: ")[1].strip())
                data["rawData"] = None
                data["message"]["data"] = None
                data["message"]["extData"] = None
                data["message"]["motionData"] = None
                fwRaw.write(JsonEncoder.dumps2(data))
                fwRaw.write("\n")
            elif "[per_second_rates, 每秒钟心率呼吸包] -->: " in line:
                fwWave.write(line.split("[per_second_rates, 每秒钟心率呼吸包] -->: ")[1].strip())
                fwWave.write("\n")
            elif "[per_second_rates, 每秒钟心率呼吸包] -->: " in line:
                fwRates.write(line.split("[per_second_rates, 每秒钟心率呼吸包] -->: ")[1].strip())
                fwRates.write("\n")
        pass

    IO.read_lines_handle(txtFile, handle=handle)
    fwRaw.flush()
    fwRaw.close()
    fwWave.flush()
    fwWave.close()
    fwRates.flush()
    fwRates.close()
    pass


if __name__ == "__main__":

    # test_data_duration()
    # test_txt()
    # test_rawData()
    test_rawData2()

    pass
