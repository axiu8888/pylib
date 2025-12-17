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


if __name__ == '__main__':
    print("\n")

    test()

    ...