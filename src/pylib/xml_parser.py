import xml.etree.ElementTree as ET


def parse(xml_content: str, attr_split=False, attr_flag=False) -> dict | None:
    """
    通用XML解析方法，递归遍历所有元素
    :param xml_content: XML内容
    :param attr_split: 是否属性分离，如果属性分离，则属性值单独一个字段存储所有值，否则在 @text 值为空时将属性值会合并到外部的dict中
    :param attr_flag: 是否添加属性
    :return:
    """
    if xml_content is None:
        return None

    def parse_element(element: ET.Element) -> dict | str:
        """递归解析XML元素"""
        result = {}

        # 处理属性
        if element.attrib:
            result['@attributes'] = element.attrib
            if attr_flag:
                result['@attributes']['@attr_flag'] = True

        # 处理子元素
        children = {}
        for child in element:
            child_data = parse_element(child)

            # 如果子元素名称已存在，转换为列表
            if child.tag in children:
                if not isinstance(children[child.tag], list):
                    children[child.tag] = [children[child.tag]]
                children[child.tag].append(child_data)
            else:
                children[child.tag] = child_data

        if children:
            result.update(children)

        # 处理文本内容
        if element.text and element.text.strip():
            text = element.text.strip()
            if len(result) == 0:
                return text
            result['@text'] = text

        if not attr_split and len(result) == 1 and '@attributes' in result:
            return result['@attributes']

        if len(result) == 0:
            return None
        return result

    try:
        root = ET.fromstring(xml_content)
        return {root.tag: parse_element(root)}
    except Exception as e:
        print(f"解析XML时出错: {e}")
        return None


def explore_xml_structure(xml_content, max_depth=3):
    """
    探索XML结构，显示所有标签和属性
    """

    def explore_element(element, depth=0, path=""):
        if depth > max_depth:
            return

        current_path = f"{path}/{element.tag}" if path else element.tag

        # 打印当前元素信息
        indent = "  " * depth
        print(f"{indent}{current_path}")

        if element.attrib:
            for attr, value in element.attrib.items():
                print(f"{indent}  @{attr}: {value}")

        if element.text and element.text.strip():
            print(f"{indent}  #text: {element.text.strip()[:50]}...")

        # 递归探索子元素
        for child in element:
            explore_element(child, depth + 1, current_path)

    try:
        root = ET.fromstring(xml_content)
        print("XML结构探索:")
        explore_element(root)
    except Exception as e:
        print(f"探索XML结构时出错: {e}")


