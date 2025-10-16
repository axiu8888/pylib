import math
import os

from matplotlib import pyplot as plt

from src.pylib import xml_parser, utils, JsonEncoder, fields


def parse():

    src_file = f'{os.getcwd()}/data/陈经理3 .  _20251014101845.xml'
    # 使用示例
    xml_content = utils.read_as_utf8(src_file)
    # 探索XML结构
    xml_parser.explore_xml_structure(xml_content)
    # 通用解析
    data = xml_parser.parse(xml_content, attr_flag=False)
    # 保存为JSON
    utils.writefile(src_file.replace(".xml", ".json"), JsonEncoder.dumps(data))

    COSMED_OMNIA_EXPORT = data['COSMED_OMNIA_EXPORT']
    result = {}
    visited = set()
    def callback(keys: list, value: object, path: str):
        if 'Point' in keys:
            new_keys = keys[:keys.index('Point') + 1]
            new_key = ':'.join(new_keys)
            if new_key not in visited:
                visited.add(new_key)
                value = fields.seek_value(new_keys, COSMED_OMNIA_EXPORT)
                xy_array = [[float(p['X']), float(p['Y'])] for p in value]
                result[new_key] = JsonEncoder.dumps2([[xy[0] for xy in xy_array], [xy[1] for xy in xy_array]])
            pass
        pass
    fields.itr_fields(COSMED_OMNIA_EXPORT, callback)
    utils.writefile(src_file.replace(".xml", "__fields.json"), JsonEncoder.dumps(result))

    print("通用解析完成！")
    pass


def show():

    data = utils.read_as_json(f'{os.getcwd()}/data/陈经理3 .  _20251014101845__fields.json')
    points = [JsonEncoder.loads(p) for p in data.values()]

    only = 17
    for i, point in enumerate(points):
        if i is not None and only != i:
            continue
        plt.plot(point[0], point[1])
    plt.show()

    # # 创建子图，xxx行1列
    # fig, axes = plt.subplots(nrows=len(points), ncols=1, figsize=(10, 12))
    # for i, (ax, arr) in enumerate(zip(axes, points), 1):
    #     ax.plot(arr[0], arr[1])  # 不使用x值，默认使用索引
    #     ax.set_title(f'{i}')
    #     ax.grid(True, linestyle='--', alpha=0.6)
    # plt.tight_layout()  # 自动调整子图间距
    # plt.show()
    pass



if __name__ == "__main__":


    # parse()
    show()

    pass