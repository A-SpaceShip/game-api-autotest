"""商城相关接口。"""
from api.base_api import BaseApi


class ShopApi(BaseApi):
    def items(self, token: str):
        """GET /api/shop/items"""
        return self.client.get("/api/shop/items", token=token)

    def buy(self, token: str, item_id: int, count: int = 1):
        """POST /api/shop/buy"""
        return self.client.post(
            "/api/shop/buy",
            token=token,
            json={"itemId": item_id, "count": count},
        )
