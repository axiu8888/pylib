
from src.pylib import get_logger, excel_utils, JsonEncoder, utils

log = get_logger()

patient_info_keys = [
    ("fullName", 'fullName'),
    ("姓氏", 'firstName'),
    ("名字", 'lastName'),
    ("性别", 'gender'),
    ("年龄", 'age'),
    ("身高 (cm)", 'height'),
    ("体重 (kg)", 'weight'),
    ("出生日期", 'birthday'),
    ("测试日期", 'testDate'),
    ("测试时间", 'testTime'),
    ("测试者类型", 'testerType'),
    ("ECG反应", 'ecgReaction'),
    ("测试的原因", 'testReason'),
    ("停止测试的原因", 'stopReason'),
    ("测试目的", 'testDest'),
    ("测试类型", 'testType'),
    ("最大努力", 'maxTry'),
    ("测试总时长", 'totalDuration'),
    ("运动持续时间", 'exerciseDuration'),
    ("HR来源", 'hrSource'),
    ("方案", 'scheme'),
    ("功率计", 'power'),
    ("大气压 (mmHg)", 'atmosphericPressure'),
    ("环境温度 (°C)", 'envTemperature'),
    ("环境相对湿度 (%)", 'envRelativeHumidity'),
    ("流量传感器温度 (°C)", 'flowSensorTemperature'),
    ("流量传感器的相对湿度 (%)", 'flowSensorRelativeHumidity'),
    ("STPD (---)", 'STPD'),
    ("BTPS Ins (---)", 'BTPS_Ins'),
    ("BTPS Exp (---)", 'BTPS_Exp'),
    ("#步骤", 'step'),
    ("BSA (m2)", 'BSA'),
    ("BMI (kg/m2)", 'BMI'),
    ("HR Max", 'hrMax'),
    ("用户1 (---)", 'user1'),
    ("用户2 (---)", 'user2'),
    ("用户3 (---)", 'user3'),
]

details_keys = [
    "t",
    "Rf",
    "VT",
    "VE",
    "IV",
    "VO2",
    "VCO2",
    "RQ",
    "O2exp",
    "CO2exp",
    "VE/VO2",
    "VE/VCO2",
    "VO2/Kg",
    "METS",
    "HR",
    "VO2/HR",
    "FeO2",
    "FeCO2",
    "FetO2",
    "FetCO2",
    "FiO2",
    "FiCO2",
    "PeO2",
    "PeCO2",
    "PetO2",
    "PetCO2",
    "SpO2",
    "功率",
    "RPM",
    "P Syst",
    "P Diast",
    "阶段",
    "标记",
    "环境温度",
    "RH Amb",
    "分析器压力",
    "PB",
    "EEkc",
    "EEh",
    "EEm",
    "EEtot",
    "EEkg",
    "PRO",
    "Fat",
    "CHO",
    "PRO%",
    "FAT%",
    "CHO%",
    "npRQ",
    "GPS距离",
    "ST I",
    "ST II",
    "ST III",
    "ST aVR",
    "ST aVL",
    "ST aVF",
    "ST V1",
    "ST V2",
    "ST V3",
    "ST V4",
    "ST V5",
    "ST V6",
    "S I",
    "S II",
    "S III",
    "S aVR",
    "S aVL",
    "S aVF",
    "S V1",
    "S V2",
    "S V3",
    "S V4",
    "S V5",
    "S V6",
    "Ti",
    "Te",
    "Ttot",
    "Ti/Ttot",
    "VD/VT e",
    "LogVE",
    "t Rel",
    "标记速度",
    "标记距离",
    "DP",
    "阶段时间",
    "VO2%Pred",
    "VO2/Kg%Pred",
    "BR",
    "RealPower",
    "VT/Ti",
    "PaCO2_e",
    "HRR",
    "SV e",
    "CO e",
]


def find_data(items: list, key: str, next_column=1):
    """
    查找名称对应的值
    :param items: 所有的数据
    :param key: 键
    :param next_column: 查找位置的下一列
    :return: 返回查找到的值 ['[1,2]', value, item, row, column+next_column]
    """
    for item in items:
        for k, v in item.items():
            if key in v:
                new_key = f"[{v[2]},{v[3] + next_column}]"
                new_value = item[new_key] if new_key in item else None
                return [new_key, new_value, item, v[2], v[3] + next_column]
    return None


def remove_trailing_none(arr, min_len=None, copy_new:bool = True):
    """移除数组末尾的None值"""
    # 创建一个副本，避免修改原数组
    result = arr.copy() if copy_new else arr
    # 从后往前遍历，移除末尾的None
    while result and result[-1] is None:
        if min_len is not None and len(result) <= min_len:
            break
        result.pop()
    return result


def find_result(items: list, key: str, have_unit=True):
    """
    查找名称对应的数组
    :param items: items
    :param key: 键
    :param have_unit: 是否有参数单位
    :return:
    """
    find = None
    units = [] if have_unit else None
    values = []
    for item in items:
        if find is None:
            for k, v in item.items():
                if key in v:
                    find = item
                    break
        elif have_unit and len(units) == 0:
            units = remove_trailing_none([v[1] for k, v in item.items()], copy_new=False)
        else:
            value = remove_trailing_none([v[1] for k, v in item.items()], min_len=len(units), copy_new=False)
            if len(value) > 0:
                values.append(value)
            else:
                break
    return [key, units, values]


def parse(filepath: str, cacheDir: str = None):
    # 读取整个 Excel 文件
    # print(f'{filepath}, {utils.itr_symbol('-', 150)}')
    patient_info = {}
    data_items1 = excel_utils.read(path=filepath, sheetName='数据', useName=False, useHead=False)
    for key in patient_info_keys:
        value = find_data(data_items1, key[0])
        patient_info[key[1]] = value[1][1] if value is not None else None
    if 'lastName' in patient_info or 'firstName' in patient_info:
        firstName = patient_info['firstName'] if 'firstName' in patient_info else ''
        lastName = patient_info['lastName'] if 'lastName' in patient_info else ''
        patient_info['fullName'] = f'{'' if lastName.startswith(firstName) else firstName}{lastName}'
    # log.info(f"患者信息 --->>: \n{JsonEncoder.dumps2(patient_info)}\n")
    if cacheDir is not None:
        utils.writefile(f'{cacheDir}/patient_info_keys.json', JsonEncoder.dumps(patient_info_keys))
        utils.writefile(f'{cacheDir}/patient_info.json', JsonEncoder.dumps(patient_info))

    # print(f'{filepath}, {utils.itr_symbol('-', 150)}')
    data_items2 = excel_utils.read(path=filepath, sheetName="数据")
    units = None
    test_details = []
    for i in range(len(data_items2)):
        if i == 0:
            units = data_items2[i]
        elif i == 1:
            continue #空行，忽略
        else:
            item = data_items2[i]
            new_item = {}
            for k in details_keys:
                new_item[k] = item[k]
            test_details.append(new_item)
    units = [v for k, v in units.items() if k in details_keys]
    # log.info(f"units --->>: \n{JsonEncoder.dumps2(units)}\n")
    # log.info(f"details --->>: \n{JsonEncoder.dumps2(test_details)}\n")
    if cacheDir is not None:
        utils.writefile(f'{cacheDir}/details_keys.json', JsonEncoder.dumps({ 'keys': details_keys, 'units': units }))
        utils.writefile(f'{cacheDir}/details.json', JsonEncoder.dumps(test_details))

    # print(f'{filepath}, {utils.itr_symbol('-', 150)}')
    result_items = excel_utils.read(path=filepath, sheetName='结果', useName=False, useHead=False)
    result = {
        'pfTest': find_result(result_items, '肺功能测试'),
        'scheme': find_result(result_items, '方案'),
        'metabolism': find_result(result_items, '代谢'),
        'ventilate': find_result(result_items, '通气'),
        'angiocarpy': find_result(result_items, '心血管'),
        'gasExchange': find_result(result_items, '气体交换'),
        'nutrientConsumption': find_result(result_items, '营养物质消耗'),
    }
    if cacheDir is not None:
        utils.writefile(f'{cacheDir}/result.json', JsonEncoder.dumps(result))
    # log.info(f"result --> {result}")

    # print(f'{filepath}, {utils.itr_symbol('-', 150)}')

    return {
        'patientInfo': patient_info,
        'testDetails': test_details,
        'result': result,
    }


if __name__ == '__main__':
    print("\n")

    file = "E:/.tmp/对接/cept对接/科时迈/导出数据/任经理 任 20251015 CPET BxB_20251204101854.xlsx"
    cacheDir = 'E:/.tmp/对接/cept对接/data'
    data = parse(file, cacheDir=None)
    utils.writefile(f'{cacheDir}/data_{utils.get_filename(file, True)}.json', JsonEncoder.dumps(data))

    pass
