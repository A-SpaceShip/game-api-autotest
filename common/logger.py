"""统一日志：控制台 + 按天滚动文件。

框架里所有模块都用 `from common.logger import logger`，避免各处 print。
"""
import sys
from pathlib import Path

from loguru import logger

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

# 先移除 loguru 默认输出，再按项目需要重新配置
logger.remove()
logger.add(
    sys.stderr,
    level="INFO",
    format="<green>{time:HH:mm:ss}</green> | <level>{level:<7}</level> | {message}",
)
logger.add(
    LOG_DIR / "run_{time:YYYYMMDD}.log",
    level="DEBUG",
    rotation="10 MB",
    retention="7 days",
    encoding="utf-8",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level:<7} | {name}:{line} | {message}",
)

__all__ = ["logger"]
