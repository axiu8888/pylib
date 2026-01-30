import base64
import json


def get_payload(b64_str: str):
    token = None
    if b64_str.count(".") == 3:
        token = b64_str
        b64_str = token.split(".")[1]

    # 补全 padding（Base64 字符串长度必须是 4 的倍数）
    missing_padding = len(b64_str) % 4
    if missing_padding:
        b64_str += "=" * (4 - missing_padding)
    # 使用 urlsafe_b64decode 解码（兼容 - 和 _）
    decoded_bytes = base64.urlsafe_b64decode(b64_str)
    # 转为字符串并解析 JSON
    return json.loads(decoded_bytes.decode("utf-8"))
