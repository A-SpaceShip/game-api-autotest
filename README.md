# 游戏服务端接口自动化测试框架

基于 **Pytest + Requests** 的接口自动化测试项目。被测服务是项目内置的 **mock 游戏服务端**（Flask + SQLite），覆盖登录鉴权、商城购买、背包使用和完整业务链路。

> 这是照着课程《Python + Pytest 搭建接口自动化》的框架思路重写的干净版：保留 YAML 数据驱动、分层封装、Allure 报告等核心设计，去掉 PyQt5 / ClickHouse / MongoDB 等用不到的重依赖，在 Python 3.15 + Pytest 9 上可以直接跑通。

## 技术栈

| 分类 | 选型 |
| --- | --- |
| 测试框架 | Pytest 9 |
| HTTP 请求 | Requests（Session 复用、统一超时、自动带 token） |
| 数据驱动 | PyYAML + `@pytest.mark.parametrize` |
| 响应校验 | JSON Schema（jsonschema） |
| 报告 | Allure（单文件 HTML）+ pytest-html |
| 日志 | Loguru（控制台 + 按天滚动文件） |
| 被测服务 | Flask + SQLite（内置 mock，自动拉起） |
| CI | GitHub Actions |

## 目录结构

```
game-api-autotest/
├── api/                      # 接口封装层：一个接口一个方法
│   ├── base_api.py           # 持有 HttpClient
│   ├── login_api.py          # 登录 / 退出
│   ├── player_api.py         # 玩家信息
│   ├── shop_api.py           # 商品列表 / 购买
│   └── bag_api.py            # 背包列表 / 使用道具
├── common/                   # 公共能力
│   ├── request_util.py       # HttpClient：日志、token、Allure 附件
│   ├── assert_util.py        # 状态码 / 业务码 / Schema / 字段断言
│   ├── db_util.py            # SQLite 查询（接口 + 数据库双重校验）
│   ├── yaml_util.py          # YAML 用例数据加载
│   └── logger.py             # 统一日志
├── conf/                     # 配置层
│   ├── config.yaml           # 服务地址、超时、mock 开关、DB 路径
│   └── settings.py           # 配置类
├── data/                     # 数据层
│   ├── login_data.yaml       # 登录数据驱动用例
│   ├── shop_buy_data.yaml    # 购买异常场景
│   └── schema/               # JSON Schema 文件
├── mock_server/              # 被测服务（Flask + SQLite）
│   └── app.py                # 登录/商城/背包/购买/使用 + 测试数据重置
├── testcase/                 # 用例层
│   ├── test_login.py         # 登录模块（8 条）
│   ├── test_shop.py          # 商城模块（12 条）
│   ├── test_bag.py           # 背包模块（4 条）
│   └── test_purchase_flow.py # 端到端业务链路（1 条）
├── conftest.py               # 全局 fixtures：拉起服务、登录、重置数据
├── pytest.ini                # 运行参数与 marker
├── run.py                    # 一键：跑用例 + 生成 Allure 报告
├── requirements.txt
└── .tools/allure-2.46.2/     # 内置 Allure CLI（不提交 Git）
```

## 快速开始

### 1. 用 PyCharm 打开

用 PyCharm 打开本目录，解释器选择项目自带的虚拟环境：

```
.venv\Scripts\python.exe
```

### 2. 装依赖（换电脑时）

```bash
pip install -r requirements.txt
```

### 3. 运行

```bash
python run.py
```

执行过程：

1. pytest 启动时自动拉起 mock 游戏服务端（端口 8787），已启动则复用；
2. 每个用例开始前调用 `/api/test/reset` 重置数据，用例之间互不影响；
3. 执行 26 条用例，生成 Allure 结果和 pytest-html 报告；
4. 结束后自动生成单文件 Allure 报告并打开浏览器。

只跑冒烟 / 单个文件：

```bash
python run.py -m smoke
python run.py testcase/test_shop.py
```

单独启动被测服务（配合 Postman 调试）：

```bash
python mock_server/app.py
```

## 接口清单

| 方法 | 路径 | 说明 | 鉴权 |
| --- | --- | --- | --- |
| GET | `/api/health` | 健康检查 | 否 |
| POST | `/api/auth/login` | 账号密码登录，返回 token | 否 |
| POST | `/api/auth/logout` | 退出登录，token 失效 | 是 |
| GET | `/api/player/profile` | 玩家信息（等级/经验/金币） | 是 |
| GET | `/api/shop/items` | 商品列表 | 是 |
| POST | `/api/shop/buy` | 购买商品（扣金币、减库存、加背包） | 是 |
| GET | `/api/bag/items` | 背包列表 | 是 |
| POST | `/api/bag/use` | 使用道具（经验丹升级、金币袋加钱） | 是 |
| POST | `/api/test/reset` | 测试专用：重置种子数据 | 否 |

## 测试覆盖（26 条）

| 模块 | 条数 | 覆盖点 |
| --- | --- | --- |
| 登录 | 8 | 成功登录、密码错误、用户不存在、空用户名/密码、未登录访问、退出登录后 token 失效 |
| 商城 | 13 | 商品列表与 Schema、鉴权、购买成功（余额/订单/背包）、多件购买、余额不足、库存不足、参数非法、商品不存在 |
| 背包 | 4 | 查看背包、使用经验丹升级并校验数据库、道具不存在、未登录 |
| 业务场景 | 1 | 登录 → 查商品 → 购买 → 背包 → 使用 → 升级 全链路 |
| **合计** | **26** | |

断言分四层：**HTTP 状态码 → 业务码 → JSON Schema → 数据库落库**。

## 报告

| 报告 | 路径 | 说明 |
| --- | --- | --- |
| Allure | `report/allure-report/index.html` | 单文件，可直接双击打开；含用例步骤、请求响应附件、环境信息 |
| pytest-html | `report/report.html` | 轻量 HTML 报告，CI 里方便查看 |

## CI 集成

`.github/workflows/api-test.yml`：push / PR 时自动装依赖、跑用例、上传 Allure 结果和 HTML 报告。

```yaml
- run: pip install -r requirements.txt
- run: pytest --alluredir=allure-results
```

## 常见问题

**8787 端口被占用？**
改 `conf/config.yaml` 里的 `mock_port` 和 `base_url`，或先关掉占用端口的程序。

**想连真实测试环境？**
改 `conf/config.yaml` 的 `base_url`，并把 `auto_start_mock` 设为 `false`，同时按真实接口调整 `api/` 层和用例。

**Allure 命令找不到？**
项目已内置 `.tools/allure-2.46.2`，`run.py` 会自动找到；换电脑后可重新下载解压到 `.tools/`，或把 Allure 装进 PATH。

**用例数据被改乱了？**
每个用例前都会重置数据库；手动调试时也可以直接调 `POST /api/test/reset`。

## 更多文档

- [框架详解](docs/框架详解.md)：请求链路、模块职责、fixture 执行顺序、如何新增用例
- [简历与面试](docs/简历与面试.md)：简历项目描述、2 分钟讲解稿、高频追问
- [面试速成·严苛追问版](docs/面试速成-严苛追问版.md)：项目全景、11 题标准答案、30 个追问、现场讲解脚本
- [接口文档](docs/接口文档.md)：Mock 服务的接口明细、错误码、种子数据
