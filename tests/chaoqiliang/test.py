from pylib import IO, logger

from matplotlib import pyplot as plt

log = logger.get_logger()


def show():
    data = IO.read_as_json("data/20260928-1143.json")
    points = [[], [], []]
    points[0].extend(data['abList'])
    points[1].extend(data['chList'])
    points[2].extend([v + 30000 for v in data['tidList']])
    plt.plot(points[0])
    plt.plot(points[1])
    plt.plot(points[2])
    # plt.plot(x, y, 'o--')
    plt.show()
    pass


if __name__ == '__main__':
    print("\n")

    show()

    pass
