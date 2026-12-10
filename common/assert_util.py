"""断言工具：HTTP 状态码、业务码、JSON Schema、字段相等。

断言失败信息统一带上响应内容，出了问题不用再翻日志找现场。
"""
import json
from pathlib import Path

from jsonschema import validate

from common.request_util import ApiResult


class Assertions:
    @staticmethod
    def status_code(result: ApiResult, expected: int = 200) -> None:
        assert result.status_code == expected, (
            f"期望 HTTP 状态码 {expected}，实际 {result.status_code}\n响应: {result.text[:500]}"
        )

    @staticmethod
    def business_code(result: ApiResult, expected: int = 0, msg: str | None = None) -> None:
        assert isinstance(result.body, dict), f"响应不是 JSON 对象: {result.text[:500]}"
        actual = result.body.get("code")
        assert actual == expected, (
            f"期望业务码 {expected}，实际 {actual}\n响应: {result.text[:500]}"
        )
        if msg is not None:
            actual_msg = str(result.body.get("msg", ""))
            assert msg in actual_msg, f"期望提示包含「{msg}」，实际「{actual_msg}」"

    @staticmethod
    def schema(instance, schema_path: str | Path) -> None:
        schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
        validate(instance=instance, schema=schema)

    @staticmethod
    def equal(actual, expected, message: str = "") -> None:
        assert actual == expected, f"{message} 期望 {expected}，实际 {actual}"
