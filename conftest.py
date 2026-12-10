"""pytest 全局配置。

核心职责：
1. 测试开始前自动拉起 mock 游戏服务端（也可以手动先启动，框架会复用）；
2. 提供 http / auth / token / db 这些 fixture；
3. 把环境信息写进 Allure 报告；
4. 测试结束后打印结果汇总。
"""
import threading
import time
from pathlib import Path

import pytest
import requests
from werkzeug.serving import make_server

from api.login_api import LoginApi
from common.db_util import DbUtil
from common.logger import logger
from common.request_util import HttpClient
from conf.settings import config


class MockServer(threading.Thread):
    """在后台线程里运行 Flask，避免测试还要手动开两个终端。"""

    def __init__(self, port: int):
        super().__init__(daemon=True)
        from mock_server.app import app, init_db

        init_db()
        self.server = make_server("127.0.0.1", port, app, threaded=True)

    def run(self):
        self.server.serve_forever()

    def stop(self):
        self.server.shutdown()


def _is_ready(health_url: str, timeout: float = 1.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if requests.get(health_url, timeout=1).status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(0.1)
    return False


@pytest.fixture(scope="session", autouse=True)
def allure_environment(request):
    """把项目、地址、环境写进 Allure 结果目录，报告首页可读。"""
    alluredir = request.config.getoption("--alluredir", default=None)
    if alluredir:
        path = Path(alluredir)
        path.mkdir(parents=True, exist_ok=True)
        # 用 XML 而不是 properties：Allure 读 properties 默认按 ISO-8859-1，中文会乱码
        environment_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            "<environment>\n"
            "    <parameter><key>Project</key><value>游戏服务端接口自动化测试</value></parameter>\n"
            f"    <parameter><key>BaseUrl</key><value>{config.base_url}</value></parameter>\n"
            "    <parameter><key>Environment</key><value>测试环境</value></parameter>\n"
            "    <parameter><key>Tester</key><value>宇宙飞船</value></parameter>\n"
            "</environment>\n"
        )
        (path / "environment.xml").write_text(environment_xml, encoding="utf-8")
    yield


@pytest.fixture(scope="session")
def mock_server():
    """被测服务：已启动就复用，没启动就自动拉起。"""
    health_url = f"{config.base_url}/api/health"
    if _is_ready(health_url, timeout=1):
        logger.info("检测到被测服务已在运行，直接复用")
        yield config.base_url
        return

    if not config.auto_start_mock:
        pytest.fail(f"被测服务未启动：{config.base_url}（或把 auto_start_mock 改为 true）")

    logger.info(f"自动启动 mock 游戏服务端，端口 {config.mock_port}")
    server = MockServer(config.mock_port)
    server.start()
    if not _is_ready(health_url, timeout=15):
        pytest.fail("mock 服务启动失败，请检查 8787 端口是否被占用")
    yield config.base_url
    server.stop()


@pytest.fixture(scope="session")
def base_url(mock_server):
    return mock_server


@pytest.fixture()
def http(base_url):
    """每个用例独立的 HTTP 客户端。"""
    return HttpClient(base_url, timeout=config.timeout)


@pytest.fixture()
def auth(http):
    """用例前置：重置测试数据 → 登录 tester，返回 token 和玩家信息。"""
    http.post("/api/test/reset")
    result = LoginApi(http).login("tester", "123456")
    assert result.status_code == 200 and result.body.get("code") == 0, (
        f"登录前置失败: {result.text}"
    )
    data = result.body["data"]
    return {"token": data["token"], "player": data["player"]}


@pytest.fixture()
def token(auth):
    return auth["token"]


@pytest.fixture()
def db():
    """直接查 SQLite，用于「接口 + 数据库」双重校验。"""
    return DbUtil(config.db_path)


def pytest_terminal_summary(terminalreporter):
    stats = terminalreporter.stats
    passed = len(stats.get("passed", []))
    failed = len(stats.get("failed", []))
    error = len(stats.get("error", []))
    skipped = len(stats.get("skipped", []))
    total = passed + failed + error + skipped
    terminalreporter.write_sep("=", "测试结果汇总")
    terminalreporter.write_line(
        f"共 {total} 条用例：通过 {passed}，失败 {failed}，错误 {error}，跳过 {skipped}"
    )
