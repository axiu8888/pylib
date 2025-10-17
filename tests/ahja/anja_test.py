import os

from src.pylib import xml_parser, utils, JsonEncoder


def test_parse():
    file = f"{os.getcwd()}/data/MES0011.xml"
    xml_str = utils.read_as_utf8(file)
    xml_json = xml_parser.parse(xml_str)
    utils.writefile(file.replace("xml", "json"), JsonEncoder.dumps(xml_json))
    pass


if __name__ == "__main__":

    test_parse()

    pass
