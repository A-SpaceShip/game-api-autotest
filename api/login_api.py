"""登录相关接口。"""
from api.base_api import BaseApi


class LoginApi(BaseApi):
    def login(self, username: str, password: str):
        """POST /api/auth/login"""
        return self.client.post(
            "/api/auth/login",
            json={"username": username, "password": password},
        )

    def logout(self, token: str):
        """POST /api/auth/logout"""
        return self.client.post("/api/auth/logout", token=token)
