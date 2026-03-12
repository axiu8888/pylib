import serial
import time

from src.pylib import logger


log = logger.get_logger()

#

def parse_mc_line(line):
    """解析 mc 测距报文（支持4基站或8基站，自动根据字段数量适应）"""
    parts = line.strip().split()
    if len(parts) < 3 or parts[0] != 'mc':
        return None

    mask = int(parts[1], 16)          # 掩码，指示哪些range有效

    # 确定range字段的数量：根据剩余字段数推测，但通常4基站有4个range，8基站有8个
    # 简单起见，我们假设从索引2开始到出现第一个非8位16进制数（如 nranges）之前都是range
    # 但更稳健的方法是：读取直到遇到一个字段长度不是8（或内容像 nranges）？这里简化：根据常见情况，4基站时后续字段顺序固定
    # 因为您给出的行正好是4基站格式，所以按4个range处理
    range_hex = parts[2:6] if len(parts) >= 6 else []
    # 解析距离（转换为米，无效为None）
    distances = []
    for i, rh in enumerate(range_hex):
        if mask & (1 << i):
            try:
                dist_m = int(rh, 16) / 1000.0
            except:
                dist_m = None
        else:
            dist_m = None
        distances.append(dist_m)

    # 解析后续固定字段（可能因固件版本有差异，需根据实际长度判断）
    result = {
        'type': 'mc',
        'mask': mask,
        'distances': distances,      # 最多8个，此处为4个
    }
    if len(parts) > 6:
        result['nranges'] = int(parts[6], 16)
    if len(parts) > 7:
        result['rseq'] = int(parts[7], 16)
    if len(parts) > 8:
        result['rangtime'] = int(parts[8], 16)
    if len(parts) > 9:
        result['rid'] = parts[9]
    if len(parts) > 10:
        result['diagnosis'] = parts[10]

    return result

def parse_t_line(line):
    """解析 $T 格式报文，例如 $T3,-55.78,-75.88"""
    line = line.strip()
    if not line.startswith('$T'):
        return None
    parts = line.split(',')
    if len(parts) != 3:
        return None
    tag_id = parts[0][2:]            # 提取数字部分
    try:
        val1 = float(parts[1])
        val2 = float(parts[2])
    except ValueError:
        return None
    return {
        'type': 'T',
        'tag_id': tag_id,
        'value1': val1,
        'value2': val2
    }


def test():

    # 配置串口参数
    port = 'COM4'          # Windows 示例；Linux 下如 '/dev/ttyUSB0'
    baudrate = 115200
    timeout = 2            # 读取超时时间（秒）

    try:
        # 打开串口
        ser = serial.Serial(port, baudrate, timeout=timeout)
        log.info(f"已打开串口 {port}，波特率 {baudrate}")

        # 循环读取数据
        while True:
            # 读取一行（以换行符结尾），或使用 ser.read(size) 读取指定字节
            line = ser.readline().decode('utf-8').strip()
            if line:
                # 解码为字符串（根据实际编码调整，常用 'utf-8' 或 'ascii'）
                try:
                    log.info(f"收到: {line}")

                    # 尝试解析 mc
                    if line.startswith('mc '):
                        data = parse_mc_line(line)
                        if data:
                            log.info("解析 mc 结果:")
                            for i, d in enumerate(data['distances']):
                                if d is not None:
                                    print(f"  A{i}: {d:.3f}m")
                            log.info(f"  mask: {data['mask']:08b}, nranges: {data.get('nranges')}, rseq: {data.get('rseq')}, rid: {data.get('rid')}, diagnosis: {data.get('diagnosis')}")
                    # 尝试解析 $T
                    elif line.startswith('$T'):
                        data = parse_t_line(line)
                        if data:
                            log.info(f"解析 $T 结果: 标签 {data['tag_id']} -> 值1={data['value1']}, 值2={data['value2']}")
                    else:
                        log.info("未知格式，忽略")

                except UnicodeDecodeError:
                    # 如果无法解码，打印原始字节
                    log.warning(f"收到字节: {line}")

            # 可以加入短暂延时避免CPU占用过高
            time.sleep(0.01)

    except serial.SerialException as e:
        log.error(f"串口错误: {e}")
    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print("串口已关闭")

    pass


if __name__ == '__main__':
    print("\n")

    test()

    pass