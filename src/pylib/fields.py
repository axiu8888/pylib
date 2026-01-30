from collections.abc import Callable


class FieldExplorer:
    def __init__(self, include_private=False, max_depth=None):
        self.include_private = include_private
        self.max_depth = max_depth

    def explore(self, obj, current_depth=0, value_processor=None):
        """探索对象的所有字段"""
        if self.max_depth and current_depth > self.max_depth:
            return {"<超过最大深度>": "..."}

        results = {}

        if isinstance(obj, dict):
            for key, value in obj.items():
                results[key] = self._process_value(
                    value, current_depth + 1, value_processor=value_processor
                )

        elif hasattr(obj, "__dict__"):
            for attr_name in dir(obj):
                if not self.include_private and attr_name.startswith("_"):
                    continue

                try:
                    attr_value = getattr(obj, attr_name)
                    if not callable(attr_value):  # 过滤方法
                        results[attr_name] = self._process_value(
                            attr_value,
                            current_depth + 1,
                            value_processor=value_processor,
                        )
                except Exception:
                    results[attr_name] = "<无法访问>"

        elif isinstance(obj, (list, tuple)):
            for i, item in enumerate(obj):
                results[str(i)] = self._process_value(
                    item, current_depth + 1, value_processor=value_processor
                )

        return results

    def _process_value(self, value, depth: int, value_processor=None):
        """处理值的递归调用"""
        if isinstance(value, (dict, list, tuple)) or (
            hasattr(value, "__dict__") and not isinstance(value, type)
        ):
            return self.explore(value, depth, value_processor)
        else:
            return value if value_processor is None else value_processor(value)


def map_field_values(obj, path="", separator=":", visited=None):
    """
    映射字段和值
    安全版本的递归函数，处理循环引用
    """
    if visited is None:
        visited = set()

    # 避免循环引用
    obj_id = id(obj)
    if obj_id in visited:
        return {f"{path}{separator}<循环引用>": "..."}
    visited.add(obj_id)

    fields = {}

    try:
        if isinstance(obj, dict):
            for key, value in obj.items():
                current_path = f"{path}{separator}{key}" if path else key
                if isinstance(value, (dict, list, tuple)) or (
                    hasattr(value, "__dict__") and not isinstance(value, type)
                ):
                    fields.update(
                        map_field_values(value, current_path, separator, visited)
                    )
                else:
                    fields[current_path] = value

        elif isinstance(obj, (list, tuple)):
            for i, item in enumerate(obj):
                current_path = f"{path}{separator}{i}" if path else str(i)
                if isinstance(item, (dict, list, tuple)) or (
                    hasattr(item, "__dict__") and not isinstance(item, type)
                ):
                    fields.update(
                        map_field_values(item, current_path, separator, visited)
                    )
                else:
                    fields[current_path] = item

        elif hasattr(obj, "__dict__") and not isinstance(obj, type):
            for key, value in obj.__dict__.items():
                if not key.startswith("_"):  # 过滤私有属性
                    current_path = f"{path}{separator}{key}" if path else key
                    if isinstance(value, (dict, list, tuple)) or (
                        hasattr(value, "__dict__") and not isinstance(value, type)
                    ):
                        fields.update(
                            map_field_values(value, current_path, separator, visited)
                        )
                    else:
                        fields[current_path] = value
        else:
            if path:
                fields[path] = obj

    finally:
        visited.remove(obj_id)

    return fields


def itr_fields(target, callback: Callable[[list, object, str], None]):
    """
    迭代字段
    :param target: 目标对象
    :param callback: 回调，callback(keys: list, value: object, key_path: str)
    """
    fields = map_field_values(target, separator=":")
    for key, value in fields.items():
        callback(key.split(":"), value, key)
    pass


def seek_value(keys: list, target):
    obj = target
    for k in keys:
        obj = obj[int(k) if isinstance(k, int) or k.isdigit() else k]
    return obj
