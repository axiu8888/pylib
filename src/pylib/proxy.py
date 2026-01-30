

class Proxy:
    def __init__(self, target):
        self._target = target

    def __setattr__(self, key, value):
        ...

    def __getattr__(self, item):
        ...

    # def __getattr__(self, name):
    #     """动态获取属性/方法"""
    #     attr = getattr(self._target, name)
    #
    #     # 如果是方法，则包装它
    #     if callable(attr):
    #         def wrapper(*args, **kwargs):
    #             print(f"[日志] 调用方法: {name}, args={args}, kwargs={kwargs}")
    #             try:
    #                 result = attr(*args, **kwargs)
    #                 print(f"[日志] 返回值: {result}")
    #                 return result
    #             except Exception as e:
    #                 print(f"[日志] 方法: {name}, 异常: {e}")
    #                 raise
    #         return wrapper
    #     return attr
