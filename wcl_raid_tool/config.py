from pathlib import Path

WCL_TOKEN_URL = "https://www.warcraftlogs.com/oauth/token"
WCL_API_URL = "https://www.warcraftlogs.com/api/v2/client"

CONFIG_DIR = Path.home() / ".wcl_raid_tool"
CACHE_DIR = CONFIG_DIR / "cache"
CREDENTIALS_FILE = CONFIG_DIR / "credentials.json"

CACHE_TTL_METADATA = 3600       # 战报元数据缓存 1 小时
CACHE_TTL_EVENTS = 86400        # 事件数据缓存 24 小时

EVENTS_PAGE_SIZE = 5000         # 每次分页获取的事件数
MAX_FIGHTS_PER_REQUEST = 20     # 单次请求最大战斗数
