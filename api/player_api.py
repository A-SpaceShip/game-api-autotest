"""玩家信息相关接口。"""
from api.base_api import BaseApi


class PlayerApi(BaseApi):
    def profile(self, token: str):
        """GET /api/player/profile"""
        return self.client.get("/api/player/profile", token=token)
