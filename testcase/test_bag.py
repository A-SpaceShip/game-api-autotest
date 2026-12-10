"""背包模块用例：查看背包、使用道具升级、异常与鉴权。"""
import allure
import pytest

from api.bag_api import BagApi
from api.player_api import PlayerApi
from common.assert_util import Assertions

TESTER_ID_SQL = "(select id from players where username='tester')"


@allure.feature("背包模块")
class TestBag:
    @allure.story("查看背包")
    @allure.title("查看背包，初始道具数量正确")
    def test_bag_items(self, token, http):
        result = BagApi(http).items(token)

        Assertions.status_code(result, 200)
        Assertions.business_code(result, 0)

        counts = {item["itemId"]: item["count"] for item in result.body["data"]}
        Assertions.equal(counts.get(1002), 3, "生命药水初始数量")
        Assertions.equal(counts.get(1003), 1, "经验丹初始数量")

    @pytest.mark.smoke
    @allure.story("使用道具")
    @allure.title("使用经验丹后等级提升、背包扣减、数据库一致")
    def test_use_exp_item_level_up(self, token, http, db):
        before = PlayerApi(http).profile(token).body["data"]

        result = BagApi(http).use(token, 1003)

        Assertions.status_code(result, 200)
        Assertions.business_code(result, 0)
        data = result.body["data"]
        assert data["level"] > before["level"], f"等级应提升，原 {before['level']}，现 {data['level']}"

        bag = db.query_one(
            f"select count from bag where player_id={TESTER_ID_SQL} and item_id=1003"
        )
        Assertions.equal(bag["count"], 0, "经验丹使用后数量")

        player = db.query_one("select level from players where username='tester'")
        Assertions.equal(player["level"], data["level"], "数据库等级")

    @allure.story("使用道具")
    @allure.title("使用背包中不存在的道具，提示背包没有该道具")
    def test_use_item_not_in_bag(self, token, http):
        result = BagApi(http).use(token, 1005)

        Assertions.status_code(result, 400)
        Assertions.business_code(result, 2005, "背包中没有该道具")

    @allure.story("鉴权校验")
    @allure.title("未登录使用道具，返回 401")
    def test_use_without_token(self, http):
        result = BagApi(http).use("", 1003)

        Assertions.status_code(result, 401)
        Assertions.business_code(result, 1002)
