"""YAML 数据加载：数据驱动用例和 Schema 都在 data/ 目录下维护。"""
from pathlib import Path

import yaml


def load_yaml(path: str | Path):
    with open(Path(path), "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_test_cases(path: str | Path) -> list[dict]:
    data = load_yaml(path) or []
    assert isinstance(data, list), f"{path} 应该是用例列表，实际是 {type(data)}"
    return data
