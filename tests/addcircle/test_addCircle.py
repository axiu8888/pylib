import json
import os
import matplotlib.pyplot as plt

from src.pylib import logger, IO

log = logger.get_logger()

def test():

    lines = IO.read_lines(f'{os.getcwd()}/addcircle.txt')
    points = [[], [], [], []]
    for line in lines:
        obj = json.loads(line)
        points[0].append(obj['angle']['x'])
        points[1].append(obj['angle']['y'])
        points[2].append(obj['angle']['z'])
        points[3].append(300 if obj['isAddCircle'] else 0)
        ...

    plt.plot(points[0])
    plt.plot(points[1])
    # plt.plot(points[2])
    # plt.plot(points[3])
    plt.show()
    ...


def test_smwt():
    dir = 'E:/.tmp/__报告导出的程序/报告/data/'
    accsteps_path = f'{dir}张老师__51ad542a8b53419aaf01598dfbd84e56-2025-12-19-smwt/smwt_51ad542a8b53419aaf01598dfbd84e56_accsteps.json'
    lines = IO.read_as_json(accsteps_path)
    for line in lines:
        log.info(line)
    pass


if __name__ == '__main__':
    print("\n")

    # test()
    test_smwt()

    ...