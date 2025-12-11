import os

from src.pylib import utils, JsonEncoder, IO, xml_parser


def test_parse():
    # file = f"{os.getcwd()}/data/MES0011.xml"
    # file = f"{os.getcwd()}/data/MES003.xml"
    # file = f"{os.getcwd()}/data/RESPONSE_2.xml"
    # file = f"{os.getcwd()}/data/22_MES0011.xml"
    file = f"{os.getcwd()}/data/MES0023.xml"
    # file = f"{os.getcwd()}/data/new/1.xml"
    # file = f"{os.getcwd()}/data/new/2.xml"
    # file = f"{os.getcwd()}/data/new/3.xml"
    xml_str = IO.read_as_utf8(file)
    xml_json = xml_parser.parse(xml_str)
    IO.write_file(file.replace("xml", "json"), JsonEncoder.dumps(xml_json))
    pass


if __name__ == "__main__":

    test_parse()

    pass
