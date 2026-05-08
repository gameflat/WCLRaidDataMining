def format_duration_ms(ms: int) -> str:
    """将毫秒格式化为 m:ss 或 h:mm:ss"""
    total_seconds = ms // 1000
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def format_number(n: int | float) -> str:
    """将数字格式化为易读的带单位形式"""
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return f"{n:.1f}"


def format_percent(value: float, decimals: int = 1) -> str:
    """将小数格式化为百分比字符串"""
    return f"{value * 100:.{decimals}f}%"


def safe_get(obj: dict, *keys, default=None):
    """安全地从嵌套字典中取值"""
    for key in keys:
        if not isinstance(obj, dict):
            return default
        obj = obj.get(key, default)
    return obj
