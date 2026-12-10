"""登录模块用例：成功登录、参数校验、数据驱动异常场景。"""
import allure
import pytest

from api.login_api import LoginApi
from api.player_api import PlayerApi
from common.assert_util import Assertions
from common.yaml_util import load_test_cases
from conf.settings import BASE_DIR

LOGIN_SCHEMA = BASE_DIR / "data" / "schema" / "login_schema.json"
LOGIN_CASES = load_test_cases(BASE_DIR / "data" / "login_data.yaml")


@allure.feature("登录模块")
class TestLogin:
    @pytest.mark.smoke
    @allure.story("账号密码登录")
    @allure.title("正确账号密码登录成功，返回 token")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_login_success(self, http):
        result = LoginApi(http).login("tester", "123456")

        Assertions.status_code(result, 200)
        Assertions.business_code(result, 0)
        Assertions.schema(result.body, LOGIN_SCHEMA)

        data = result.body["data"]
        assert data["token"], "token 不能为空"
        Assertions.equal(data["player"]["username"], "tester", "登录玩家")

    @pytest.mark.parametrize(
        "case",
        LOGIN_CASES,
        ids=lambda case: case["case_name"],
    )
    @allure.story("登录参数校验")
    def test_login_cases(self, http, case):
        allure.dynamic.title(f"登录用例：{case['case_name']}")

        result = LoginApi(http).login(case["username"], case["password"])

        Assertions.status_code(result, case["expected_status"])
        Assertions.business_code(result, case["expected_code"], case.get("expected_msg"))

    @allure.story("鉴权校验")
    @allure.title("未登录调用玩家信息接口，返回 401")
    def test_profile_without_token(self, http):
        result = PlayerApi(http).profile("")
        Assertions.status_code(result, 401)
        Assertions.business_code(result, 1002, "未登录")

    @allure.story("退出登录")
    @allure.title("退出登录后旧 token 立即失效")
    def test_logout_invalidates_token(self, auth, http):
        token = auth["token"]

        logout = LoginApi(http).logout(token)
        Assertions.status_code(logout, 200)
        Assertions.business_code(logout, 0, "退出成功")

        profile = PlayerApi(http).profile(token)
        Assertions.status_code(profile, 401)
        Assertions.business_code(profile, 1002)
