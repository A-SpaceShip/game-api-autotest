"""业务场景用例：登录 → 查商品 → 购买 → 查背包 → 使用 → 升级。

面试时最值得讲的就是这种「跨接口串联」的场景，
它验证的不是单个接口，而是一条真实的玩家行为链路。
"""
import allure
import pytest

from api.bag_api import BagApi
from api.player_api import PlayerApi
from api.shop_api import ShopApi
from common.assert_util import Assertions

TESTER_ID_SQL = "(select id from players where username='tester')"


@allure.feature("业务场景")
class TestPurchaseFlow:
    @pytest.mark.regression
    @allure.story("购买并使用经验丹的完整链路")
    @allure.title("登录→查询商品→购买经验丹→背包校验→使用→等级提升")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_buy_and_use_exp_item(self, auth, http, db):
        token = auth["token"]

        with allure.step("1. 查询玩家初始信息"):
            before = PlayerApi(http).profile(token)
            Assertions.status_code(before, 200)
            gold_before = before.body["data"]["gold"]
            level_before = before.body["data"]["level"]

        with allure.step("2. 查询商城，找到经验丹"):
            shop = ShopApi(http).items(token)
            Assertions.business_code(shop, 0)
            exp_item = next(
                (item for item in shop.body["data"] if item["itemId"] == 1003), None
            )
            assert exp_item is not None, "商品列表中没有经验丹"
            assert exp_item["stock"] >= 1, "经验丹库存不足，无法继续下单"

        with allure.step("3. 购买经验丹，校验余额扣减"):
            buy = ShopApi(http).buy(token, 1003, 1)
            Assertions.status_code(buy, 200)
            Assertions.business_code(buy, 0)
            Assertions.equal(
                buy.body["data"]["gold"], gold_before - exp_item["price"], "购买后余额"
            )

        with allure.step("4. 校验背包：原有 1 个 + 购买 1 个 = 2 个"):
            bag = BagApi(http).items(token)
            Assertions.business_code(bag, 0)
            counts = {item["itemId"]: item["count"] for item in bag.body["data"]}
            Assertions.equal(counts.get(1003), 2, "背包经验丹数量")

        with allure.step("5. 使用经验丹，校验等级提升"):
            use = BagApi(http).use(token, 1003)
            Assertions.status_code(use, 200)
            Assertions.business_code(use, 0)
            assert use.body["data"]["level"] > level_before, "使用经验丹后等级应提升"

        with allure.step("6. 数据库校验：订单与背包"):
            order = db.query_one("select * from orders order by id desc limit 1")
            assert order is not None, "订单应写入 orders 表"
            Assertions.equal(order["item_id"], 1003, "订单商品 id")

            bag_row = db.query_one(
                f"select count from bag where player_id={TESTER_ID_SQL} and item_id=1003"
            )
            Assertions.equal(bag_row["count"], 1, "使用后背包剩余数量")
