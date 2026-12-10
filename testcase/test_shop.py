"""商城模块用例：商品列表、购买成功、参数/库存/余额/鉴权异常。"""
import allure
import pytest

from api.login_api import LoginApi
from api.player_api import PlayerApi
from api.shop_api import ShopApi
from common.assert_util import Assertions
from common.yaml_util import load_test_cases
from conf.settings import BASE_DIR

SHOP_SCHEMA = BASE_DIR / "data" / "schema" / "shop_items_schema.json"
BUY_CASES = load_test_cases(BASE_DIR / "data" / "shop_buy_data.yaml")

TESTER_ID_SQL = "(select id from players where username='tester')"


@allure.feature("商城模块")
class TestShop:
    @pytest.mark.smoke
    @allure.story("查询商品列表")
    @allure.title("登录后查询商品列表成功")
    def test_shop_items(self, token, http):
        result = ShopApi(http).items(token)

        Assertions.status_code(result, 200)
        Assertions.business_code(result, 0)
        Assertions.schema(result.body, SHOP_SCHEMA)

        item_ids = [item["itemId"] for item in result.body["data"]]
        assert 1001 in item_ids, f"商品列表应包含新手铁剑，实际 {item_ids}"

    @allure.story("鉴权校验")
    @allure.title("未登录查询商品列表，返回 401")
    def test_shop_items_without_token(self, http):
        result = ShopApi(http).items("")

        Assertions.status_code(result, 401)
        Assertions.business_code(result, 1002)

    @pytest.mark.smoke
    @allure.story("购买商品")
    @allure.title("购买成功：余额扣减、订单落库、背包数量正确")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_buy_success(self, token, http, db):
        before = PlayerApi(http).profile(token).body["data"]

        result = ShopApi(http).buy(token, 1001, 1)

        Assertions.status_code(result, 200)
        Assertions.business_code(result, 0)
        data = result.body["data"]
        Assertions.equal(data["totalPrice"], 500, "订单总价")
        Assertions.equal(data["gold"], before["gold"] - 500, "接口返回余额")

        player = db.query_one("select gold from players where username='tester'")
        Assertions.equal(player["gold"], before["gold"] - 500, "数据库余额")

        order = db.query_one("select * from orders where id=?", (data["orderId"],))
        assert order is not None, "订单应写入 orders 表"
        Assertions.equal(order["item_id"], 1001, "订单商品 id")
        Assertions.equal(order["total_price"], 500, "订单总价")

    @allure.story("购买商品")
    @allure.title("一次购买多件：总价与背包数量正确")
    def test_buy_multiple_count(self, token, http, db):
        result = ShopApi(http).buy(token, 1002, 2)

        Assertions.status_code(result, 200)
        Assertions.business_code(result, 0)
        Assertions.equal(result.body["data"]["totalPrice"], 200, "两瓶生命药水总价")

        bag = db.query_one(
            f"select count from bag where player_id={TESTER_ID_SQL} and item_id=1002"
        )
        Assertions.equal(bag["count"], 5, "背包生命药水数量（初始 3 个 + 购买 2 个）")

    @allure.story("购买商品")
    @allure.title("余额不足时购买失败，余额不变")
    def test_buy_insufficient_gold(self, http, db):
        http.post("/api/test/reset")
        login = LoginApi(http).login("tester2", "123456")
        token2 = login.body["data"]["token"]

        result = ShopApi(http).buy(token2, 1003, 1)

        Assertions.status_code(result, 400)
        Assertions.business_code(result, 2004, "余额不足")

        player = db.query_one("select gold from players where username='tester2'")
        Assertions.equal(player["gold"], 50, "失败后余额不应变化")

    @allure.story("鉴权校验")
    @allure.title("未登录购买商品，返回 401")
    def test_buy_without_token(self, http):
        result = ShopApi(http).buy("", 1001, 1)

        Assertions.status_code(result, 401)
        Assertions.business_code(result, 1002)

    @allure.story("鉴权校验")
    @allure.title("使用伪造 token 购买商品，返回 401")
    def test_buy_with_invalid_token(self, http):
        result = ShopApi(http).buy("not-a-valid-token", 1001, 1)

        Assertions.status_code(result, 401)
        Assertions.business_code(result, 1002)

    @pytest.mark.parametrize(
        "case",
        BUY_CASES,
        ids=lambda case: case["case_name"],
    )
    @allure.story("购买参数与业务校验")
    def test_buy_invalid_cases(self, token, http, case):
        allure.dynamic.title(f"购买异常：{case['case_name']}")

        result = ShopApi(http).buy(token, case["item_id"], case["count"])

        Assertions.status_code(result, case["expected_status"])
        Assertions.business_code(result, case["expected_code"])
