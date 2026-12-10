"""API 层基类：持有 HttpClient，子类只描述「调哪个接口、传什么参数」。"""
from common.request_util import HttpClient


class BaseApi:
    def __init__(self, client: HttpClient):
        self.client = client
