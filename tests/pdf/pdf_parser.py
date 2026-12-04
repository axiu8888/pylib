import os

from src.pylib import logger, dateutils, utils, JsonEncoder

log = logger.get_logger()


def parse_PyPDF2(pdfpath: str):
    import PyPDF2

    # 打开PDF文件
    with open(pdfpath, "rb") as file:
        # 创建PDF阅读器对象
        pdf_reader = PyPDF2.PdfReader(file)
        # 获取第一页
        first_page = pdf_reader.pages[0]
        # 提取文本
        text = first_page.extract_text()
        # 获取页数信息
        log.info("总页数：{len(pdf_reader.pages)}\n第一页文本内容：\n{text}")

        lines = text.splitlines()
        # log.info(f"lines[{len(lines)}]")

        def find(lines: list[str], key: str):
            positions: list[tuple[str, int, str]] = []
            idx = 0
            for line in lines:
                if key in line:
                    value = None
                    if len(lines) > idx + 1:
                        value = lines[idx + 1]
                    positions.append((line, idx, value))
                idx = idx + 1
            return positions

        def parse_value(search: list[tuple[str, int, str]], pos: int = 0, done=None):
            if done is None:
                raise Exception("缺少处理函数")
            if search is not None and len(search) > 0:
                value = search[pos] if len(search) > pos else search[0]
                try:
                    return done(value[0], value[1], value[2])
                except Exception as e:
                    log.warning(f"{value[0]} @ {utils.itr_symbol('-')} start")
                    log.exception(e)
                    log.warning(f"{value[0]} @ {utils.itr_symbol('-')} end")
            return None

        test_info = {
            "recordId": None,
            "personName": parse_value(find(lines, "名字"), done=lambda v1, v2, v3: v3.split("ID1")[0]),
            "birthday": parse_value(find(lines, "出生日期"), done=lambda v1, v2, v3: dateutils.parse(v3.split("ID2")[0].strip(), "%Y/%m/%d")),
            "gender": parse_value(find(lines, "性别"), done=lambda v1, v2, v3: v3.split("年龄")[0]),
            "height": parse_value(find(lines, "身高(cm)"), done=lambda v1, v2, v3: float(v3.strip())),
            "weight": parse_value(find(lines, "体重(kg)"), done=lambda v1, v2, v3: float(v3.split("身高")[0].strip())),
            "testId": parse_value(find(lines, "ID1"), done=lambda v1, v2, v3: v3.split("性别")[0].replace("--", "").strip()),
            "testDate": parse_value(find(lines, "访问日期"), done=lambda v1, v2, v3: dateutils.parse(v3.strip(), "%Y/%m/%d")),
        }
        log.info(f"test_info -->: {JsonEncoder.dumps(test_info)}")
        return test_info


def parse_pdfplumber(pdfpath: str):
    import pdfplumber

    with pdfplumber.open(pdfpath) as pdf:
        # 获取第一页
        first_page = pdf.pages[0]

        # 提取文本
        text = first_page.extract_text()
        log.info("第一页文本内容：")
        log.info(text)

        # 还可以提取表格
        tables = first_page.extract_tables()
        for table in tables:
            for row in table:
                log.info(row)

        # 获取页面尺寸
        width = first_page.width
        height = first_page.height
        log.info(f"页面尺寸：{width} x {height}")

    pass


def parse_pdfminer_six(pdfpath: str):
    from pdfminer.high_level import extract_pages
    from pdfminer.layout import LTTextContainer

    # 只解析第一页
    for page_layout in extract_pages(pdfpath, page_numbers=[0]):
        for element in page_layout:
            if isinstance(element, LTTextContainer):
                log.info(element.get_text())
    pass


def parse_fitz(pdfpath: str):
    import fitz  # PyMuPDF

    # 打开PDF
    doc = fitz.open(pdfpath)
    # 获取第一页
    first_page = doc[0]
    # 提取文本
    text = first_page.get_text()
    log.info(text)
    # 获取文本块（带位置信息）
    blocks = first_page.get_text("dict")["blocks"]
    for block in blocks:
        if "lines" in block:  # 文本块
            for line in block["lines"]:
                for span in line["spans"]:
                    log.info(f"文本: {span['text']}, 字体: {span['font']}, 大小: {span['size']}")

    # 关闭文档
    doc.close()
    pass


def test():
    pdfpath = f"{os.getcwd()}/data/2__打印.pdf"
    parse_PyPDF2(pdfpath)
    # parse_pdfplumber(pdfpath)
    # parse_pdfminer_six(pdfpath)
    # parse_fitz(pdfpath)
    pass


def extract_text_from_pdf(pdf_path: str):
    """
    从PDF文件中提取文本内容

    Args:
        pdf_path: PDF文件路径

    Returns:
        str: 提取的文本内容
    """
    from PyPDF2 import PdfReader

    try:
        log.info(f"开始提取PDF文本: {pdf_path}")
        reader = PdfReader(pdf_path)
        log.info(f"PDF总页数: {len(reader.pages)}")

        text = ""
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            text += page_text + "\n"
            log.info(f"第 {i+1} 页提取了 {len(page_text)} 个字符")

        log.info(f"PDF文本提取完成，总字符数: {len(text)}")
        return text
    except Exception as e:
        log.error(f"PDF文本提取失败: {e}", exc_info=True)
        return ""


def test2():
    content = extract_text_from_pdf("E:/.tmp/__Download/移远CHE上传/code/Quectel_EC600E-CN&EC800E-CN_HTTP(S)_应用指导_V1.0.0_Preliminary_20220310(1).pdf")
    log.info(f" --> \n\n{content}\n\n")
    pass


if __name__ == "__main__":

    # pip install PyPDF2 pdfplumber pdfminer.six pymupdf

    # test()
    test2()

    pass
