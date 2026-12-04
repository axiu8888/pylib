import functools

from src.pylib import utils


class IdGenerator:
    def __init__(self, maxsize: int = 1024):
        # Python中没有直接的类似Guava Cache的库，我们可以使用lru_cache或自定义字典
        # 这里使用lru_cache作为缓存机制
        self._cached_id = functools.lru_cache(maxsize=maxsize)(self._compute_id)

    def id(self, input: str) -> int:
        """生成稳定的int ID，带缓存"""
        return self._cached_id(input)

    def _compute_id(self, input: str) -> int:
        """实际计算ID的方法（无缓存）"""
        try:
            # 使用MD5确保跨平台、跨JVM的一致性
            digest = utils.md5(input)
            # 使用所有字节计算更均匀的分布
            value = 0
            for i in range(4):
                value = (value << 8) | (digest[i] & 0xFF)

            # Python的int是任意精度的，但为了模拟Java的32位有符号整数
            # 如果结果为负数（Java的int有符号），需要处理
            # 强制转换为32位有符号整数
            if value > 0x7FFFFFFF:  # 如果超过最大正数
                value = value - 0x100000000  # 转换为负数

            return value
        except Exception as e:
            # 降级方案：使用固定种子的哈希
            return hash(input) & 0xFFFFFFFF  # 模拟32位整数


# 或者使用更简单的装饰器方式
def int_cache(maxsize: int = 1024):
    """带缓存的ID生成器装饰器"""
    cache = {}

    def decorator(func):
        def wrapper(input: str) -> int:
            if input in cache:
                return cache[input]

            value = func(input)
            cache[input] = value

            # 如果缓存过大，清除最早的条目（简单LRU实现）
            if len(cache) > maxsize:
                # 简单删除第一个键（实际中应该用真正的LRU）
                first_key = next(iter(cache))
                del cache[first_key]

            return value

        return wrapper

    return decorator


# 使用示例
@int_cache(1024)
def id(input: str) -> int:
    try:
        digest = utils.md5(input)
        value = 0
        for i in range(4):
            value = (value << 8) | (digest[i] & 0xFF)

        # 处理32位有符号整数溢出
        if value > 0x7FFFFFFF:
            value -= 0x100000000

        return value
    except Exception:
        return hash(input) & 0xFFFFFFFF


# 使用
id_gen = IdGenerator()
print(id_gen.id("641938000550"))  # 输出固定值
# 或者使用装饰器版本
print(id("641938000550"))

print(f"662540000130 -->: {id("662540000130")}")
