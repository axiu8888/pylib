"""

excel 工具

"""

from copy import copy
from openpyxl import load_workbook, Workbook


def read(
    path: str, sheetName: str = None, useName: bool = True, useHead: bool = True
) -> list:
    """
    读取excel
    :param path: xlsx 文件地址
    :param sheetName:  读取的sheet名称
    :param useName: 是否使用 key:value 的方式
    :return: 返回
    """
    # 加载工作簿
    wb = load_workbook(path)
    sheet = (
        wb.active if sheetName is None else wb[sheetName]
    )  # 或 wb.active 获取活动工作表

    heads = []
    items = []
    i = 0
    for row in sheet.iter_rows():
        if useHead and i == 0:
            for cell in row:
                while len(heads) < cell.column:
                    heads.append(None)
                heads[cell.column - 1] = cell
        else:
            item = dict({})
            for cell in row:
                head = heads[cell.column - 1] if useHead else cell
                if useName:
                    name = (
                        head.value
                        if head.value is not None
                        else f"[{head.row},{head.column}]"
                    )
                    item[name] = cell.value
                else:
                    name = f"[{head.row},{head.column}]"
                    item[name] = [None, cell.value, head.row, head.column]
            items.append(item)
            ...
        i = i + 1

    if not useName:
        new_items = items[:]
        new_items.reverse()
        ignore = 0
        stop = False
        for ni in new_items:
            if stop: break
            for col in ni.values():
                if col[1] is not None:
                    stop = True
                    break
            ignore = ignore + 1
        count = len(items) - ignore
        items = items[0:count + 1]

    return items


def process_placeholder(ws, data: list):
    """
    处理占位符
    wb = load_workbook(xlsx_path)
    process_placeholder(wb['Sheet1'], data)
    :param ws: workbook对象
    :param data: 数据
    :return:
    """
    # 遍历所有行和列（按行读取）
    placeholders = []
    for row in ws.iter_rows():
        for cell in row:
            if cell.value is None:
                continue
            v = cell.value
            # -------------------------------------------------------
            v = f"{v}"
            startAt = v.find("${")
            endAt = v.find("}", startAt + 2)
            if startAt >= 0 and endAt > 2:
                field = v[startAt + 2 : endAt].strip()
                placeholder = "${" + field + "}"
                if len(field) > 0:
                    try:
                        if field.endswith("]") and field.rindex("[", 1, None) > 0:
                            lindex = field.index("[", 2, None)
                            rindex = field.rindex("]", 0, None)
                            arr_field = field[:lindex]
                            arr_pos = int(field[lindex + 1 : rindex])
                            v2 = data[arr_field][arr_pos] if arr_field in data else ""
                        else:
                            v2 = data[field] if field in data else ""
                    except Exception as e:
                        v2 = None
                    result = v.replace(placeholder, f"{v2 if v2 is not None else ''}")
                    placeholders.append(
                        [cell.row, cell.column, result, placeholder, v2, field, v]
                    )
                    ...
                ...
            # -------------------------------------------------------
        ...

    print_txt = []
    for rv in placeholders:
        print_txt.append(f"{rv}")
        # -------------------------------------------------------
        # 获取第10行第10列的单元格
        cell = ws.cell(row=rv[0], column=rv[1])
        new_cell = ws.cell(row=rv[0], column=rv[1])
        # 读取原有样式
        font = copy(cell.font)
        fill = copy(cell.fill)
        border = copy(cell.border)
        alignment = copy(cell.alignment)
        number_format = copy(cell.number_format)
        protection = copy(cell.protection)

        # 修改单元格的值
        new_cell.value = rv[2]  # 修改内容，样式不变

        # 恢复原有样式
        new_cell.font = font
        new_cell.fill = fill
        new_cell.border = border
        new_cell.alignment = alignment
        new_cell.number_format = number_format
        new_cell.protection = protection
        # -------------------------------------------------------
        ...

    return [placeholders, print_txt]


def write_file(
    path: str, data: list, wb: Workbook = None, sheet: tuple[str, int] = None
):
    """
    写入到文件中
    :param path: 写入的excel路径
    :param data: 数据
    :param wb: Workbook 对象
    :param sheet: sheet名和索引
    :return: 返回 None
    """
    # 创建一个工作簿
    if wb is None:
        wb = Workbook()
    # 获取活动的工作表
    ws = wb.active if sheet is None else wb.create_sheet(sheet[0], sheet[1])
    # 将数据写入工作表
    for line in data:
        ws.append(line)
    # 保存工作簿
    wb.save(path)
    return path
