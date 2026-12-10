"""全局配置读取。

所有环境相关的参数（服务地址、超时、数据库路径）都集中在 conf/config.yaml，
切换测试环境时只需要改配置文件，不用改代码。
"""
from pathlib import Path

import yaml

# 项目根目录：conf/settings.py 的上两级
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = BASE_DIR / "conf" / "config.yaml"


class Config:
    def __init__(self, config_file: Path = CONFIG_FILE):
        with open(config_file, "r", encoding="utf-8") as f:
            self._data = yaml.safe_load(f) or {}

    @property
    def base_url(self) -> str:
        return str(self._data.get("base_url", "http://127.0.0.1:8787")).rstrip("/")

    @property
    def timeout(self) -> float:
        return float(self._data.get("timeout", 10))

    @property
    def auto_start_mock(self) -> bool:
        return bool(self._data.get("auto_start_mock", True))

    @property
    def mock_port(self) -> int:
        return int(self._data.get("mock_port", 8787))

    @property
    def db_path(self) -> Path:
        return BASE_DIR / str(self._data.get("db_path", "mock_server/data/game.db"))


config = Config()
