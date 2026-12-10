"""一键执行：跑用例 → 生成 Allure 报告 → 打开浏览器。

用法：
    python run.py                # 跑全部用例
    python run.py -m smoke       # 只跑冒烟用例
    python run.py testcase/test_shop.py   # 只跑某个文件
"""
import os
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
REPORT_DIR = ROOT / "report"
ALLURE_RESULTS = REPORT_DIR / "allure-results"
ALLURE_REPORT_DIR = REPORT_DIR / "allure-report"
ALLURE_INDEX = ALLURE_REPORT_DIR / "index.html"
HTML_REPORT = REPORT_DIR / "report.html"


def find_allure() -> str | None:
    """优先用项目内置的 Allure CLI，其次用 PATH 里的安装。"""
    vendored = sorted((ROOT / ".tools").glob("allure-*/bin/allure.bat"))
    if vendored:
        return str(vendored[-1])
    return shutil.which("allure")


def main() -> int:
    exit_code = pytest.main(sys.argv[1:])

    print(f"\npytest 退出码: {exit_code}")
    print(f"pytest-html 报告: {HTML_REPORT}")

    allure = find_allure()
    if allure and ALLURE_RESULTS.exists():
        print("正在生成 Allure 报告（单文件）...")
        # 部分机器上 Java 往系统 %TEMP% 建临时目录会被拒绝，
        # 这里把 java.io.tmpdir 指到项目内，避免权限问题。
        java_tmp = REPORT_DIR / ".java-tmp"
        java_tmp.mkdir(parents=True, exist_ok=True)
        env = os.environ.copy()
        env["JAVA_OPTS"] = (
            env.get("JAVA_OPTS", "") + f' -Djava.io.tmpdir="{java_tmp}"'
        ).strip()

        cmd = [
            "cmd", "/c", allure, "generate", str(ALLURE_RESULTS),
            "-o", str(ALLURE_REPORT_DIR), "--single-file", "--clean",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
        if proc.returncode == 0 and ALLURE_INDEX.exists():
            print(f"Allure 报告: {ALLURE_INDEX}")
            if os.getenv("NO_BROWSER") != "1":
                webbrowser.open(ALLURE_INDEX.as_uri())
        else:
            print("Allure 报告生成失败：")
            print((proc.stdout or "")[-1000:])
            print((proc.stderr or "")[-1000:])
    else:
        print("未检测到 Allure CLI（.tools/allure-* 或 PATH），跳过 Allure 报告")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
