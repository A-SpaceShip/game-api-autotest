"""背包相关接口。"""
from api.base_api import BaseApi


class BagApi(BaseApi):
    def items(self, token: str):
        """GET /api/bag/items"""
        return self.client.get("/api/bag/items", token=token)

    def use(self, token: str, item_id: int):
        """POST /api/bag/use"""
        return self.client.post("/api/bag/use", token=token, json={"itemId": item_id})
