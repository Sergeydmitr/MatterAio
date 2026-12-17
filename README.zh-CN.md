![MatterAio](https://raw.githubusercontent.com/Sergeydmitr/MatterAio/main/.github/assets/banner.png)

# MatterAio

[English](https://github.com/Sergeydmitr/MatterAio/blob/main/README.md) · [Русский](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ru.md) · [Deutsch](https://github.com/Sergeydmitr/MatterAio/blob/main/README.de.md) · [Français](https://github.com/Sergeydmitr/MatterAio/blob/main/README.fr.md) · [日本語](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ja.md) · 简体中文

[文档](https://sergeydmitr.github.io/MatterAio/) · [API 参考](https://sergeydmitr.github.io/MatterAio/endpoints/) · [更新日志](https://github.com/Sergeydmitr/MatterAio/blob/main/CHANGELOG.md) · [示例](https://github.com/Sergeydmitr/MatterAio/tree/main/examples)

[![PyPI](https://img.shields.io/pypi/v/matteraio)](https://pypi.org/project/matteraio/)
[![Python](https://img.shields.io/pypi/pyversions/matteraio)](https://pypi.org/project/matteraio/)
[![Mattermost 10.11+](https://img.shields.io/badge/Mattermost-10.11%2B-316CF4)](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/compatibility.md)
[![CI](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml?query=branch%3Amain)
[![Documentation](https://github.com/Sergeydmitr/MatterAio/actions/workflows/docs.yml/badge.svg?branch=main)](https://github.com/Sergeydmitr/MatterAio/actions/workflows/docs.yml?query=branch%3Amain)
[![Package](https://github.com/Sergeydmitr/MatterAio/actions/workflows/package.yml/badge.svg?branch=main)](https://github.com/Sergeydmitr/MatterAio/actions/workflows/package.yml?query=branch%3Amain)
[![Codecov](https://img.shields.io/codecov/c/github/Sergeydmitr/MatterAio/main?logo=codecov)](https://app.codecov.io/gh/Sergeydmitr/MatterAio)
[![License](https://img.shields.io/github/license/Sergeydmitr/MatterAio)](https://github.com/Sergeydmitr/MatterAio/blob/main/LICENSE)
[![Monthly downloads](https://img.shields.io/pypi/dm/matteraio)](https://pypistats.org/packages/matteraio)
[![Context7 Verified](https://img.shields.io/badge/Context7-Verified-16803c)](https://context7.com/sergeydmitr/matteraio)

MatterAio 是适用于 Mattermost REST API v4 和 WebSocket 事件的异步 Python 客户端。你可以用它发送构建通知、读取频道历史记录或响应新消息。REST 方法返回带类型标注的 Pydantic 模型。

## 安装

需要 Python 3.11 或更高版本。任选以下一条命令从 PyPI 安装最新版本。

```bash
python -m pip install matteraio
uv add matteraio
poetry add matteraio
```

如需直接从 `1.2.0` 分支安装，请使用 Git 和 pip。

```bash
python -m pip install "git+https://github.com/Sergeydmitr/MatterAio.git@1.2.0"
```

## 检查机器人令牌

在 Mattermost 中创建机器人并授予它访问测试频道的权限。将 `MM_URL` 设为服务器最终的 HTTPS 地址，末尾可以包含 `/api/v4`。REST 客户端拒绝重定向。

通过密钥管理工具设置 `MM_TOKEN`，或在 Bash 中使用以下命令输入令牌，避免将令牌写入历史记录。

```bash
export MM_URL="https://chat.example.org"
read -rsp "Mattermost token: " MM_TOKEN && echo
export MM_TOKEN
```

将以下代码保存为 `bot.py` 并运行 `python bot.py`。脚本会打印机器人的用户名，不会发送消息。退出代码块时，上下文管理器会关闭 HTTP 客户端。

```python
import asyncio
import os

from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url=os.environ["MM_URL"],
        token=os.environ["MM_TOKEN"],
    ) as client:
        bot = await client.init_session()
        print(f"@{bot.username}")


asyncio.run(main())
```

如需使用密码登录，请在创建客户端时省略 `token`，然后调用 `await client.users.login(login_id=login, password=password)`。切换凭据时请创建新客户端。

## 处理频道消息

将 `MM_CHANNEL_ID` 设为测试频道的 ID。在 `bot.py` 的 `main` 前添加下面的任一函数，然后在 `async with` 块中的 `print` 之后调用 `await send_message(client)` 或 `await read_history(client)`。

**发送消息。** 每次运行都会发布一条消息并打印其 ID。机器人需要该频道的发言权限。

```python
async def send_message(client: MattermostClient) -> None:
    channel_id = os.environ["MM_CHANNEL_ID"]
    post = await client.posts.create(
        channel_id=channel_id,
        message="Hello from MatterAio!",
    )
    print(post.id)
```

**读取历史记录。** 迭代器按需分页获取数据，遇到不足一页或空页时停止。只需一页时，请传入频道 ID 并调用 `await client.posts.list(channel_id, page=0, per_page=100)`。每页条数可设为 1 到 200。

```python
async def read_history(client: MattermostClient) -> None:
    async for post in client.posts.iter_channel(os.environ["MM_CHANNEL_ID"], per_page=100):
        print(post.id)
```

## 监听 WebSocket 事件

使用相同的 `MM_URL` 和 `MM_TOKEN` 单独运行以下脚本。在机器人可读取的频道中发送消息，事件处理程序会打印频道 ID 和消息 ID。按 Ctrl+C 停止。

```python
import asyncio
import os

from matteraio import MattermostEventDispatcher, MattermostWebSocketClient, PostedEvent

dispatcher = MattermostEventDispatcher()


@dispatcher.on(PostedEvent)
async def on_posted(event: PostedEvent) -> None:
    post = event.data.post
    print(post.channel_id, post.id)


async def main() -> None:
    async with MattermostWebSocketClient(
        base_url=os.environ["MM_URL"],
        token=os.environ["MM_TOKEN"],
    ) as websocket:
        await dispatcher.start(websocket)


asyncio.run(main())
```

分发器会在启动时进行身份验证。有关事件类型、过滤器和手动重连的说明，请参阅 [WebSocket 参考](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/endpoints/websocket.md)。

## 错误处理

| 异常 | 检查项 |
| --- | --- |
| `AuthError` | 检查令牌（401）或频道权限（403）。 |
| `RateLimitError` | 收到 HTTP 429 时，请查看 `retry_after`（秒）。它的值可能是 `None`。 |
| `TransportError` | 重试前检查网络连接。写入请求即使超时也可能已经成功。 |
| `ResponseValidationError` | 检查服务器响应的数据结构。避免将原始响应正文写入日志。 |
| `WebSocketError` | 重新连接之前检查连接状态和身份验证。 |

## 兼容性

MatterAio 1.2.0 支持 Mattermost 10.11 及更高版本。CI 测试最低支持系列、仍受支持的 ESR 版本和最新稳定系列。10.11 已停止维护，生产环境请使用仍在维护的版本。详见[服务器兼容性矩阵与 API 差异](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/compatibility.md)。

CI 在 Ubuntu 上运行 Python 3.11 至 3.15，在 Windows 上运行 Python 3.15，每次均选择对应平台上最新的稳定补丁版本。

## AI 助手文档

[llms.txt](https://sergeydmitr.github.io/MatterAio/llms.txt) · [llms-full.txt](https://sergeydmitr.github.io/MatterAio/llms-full.txt)

## 开发

修改指南或示例脚本后，请重新生成 Context7 使用的 Markdown 并提交 `ai/guides.md`。

```bash
python scripts/build_ai_docs.py --update
```

构建两种语言的文档并打开[本地网站](http://localhost:8000/)。

```bash
uv run --locked --only-group docs python scripts/build_docs.py
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)，然后在仓库根目录运行以下检查。

```bash
uv sync --locked --all-groups
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked ruff check --select S src
uv run --locked mypy src tests
uv run --locked pytest -W error -m "not integration" --cov --cov-report=term --cov-report=xml --cov-report=html
uv run --locked python tests/check_coverage.py
```

单元测试的行覆盖率至少为 95%，分支覆盖率至少为 90%。可在本地打开 `htmlcov/index.html`，或从[已完成的 CI 任务](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml?query=branch%3Amain)下载 `coverage` 构件。

### 集成测试

每个服务器版本都应使用全新的 Docker Compose 环境。测试会创建账户、团队、频道、文件和消息，请仅在临时本地服务器上运行。最后一条命令将删除测试容器和数据卷。

```bash
unset MATTERAIO_BASE_URL
export MATTERAIO_MM_VERSION=12.1.1
docker compose -f docker-compose.integration.yml up -d
MATTERAIO_RUN_INTEGRATION=1 uv run --locked pytest tests/integration -m integration
docker compose -f docker-compose.integration.yml down -v
```

## 参与贡献

[报告问题](https://github.com/Sergeydmitr/MatterAio/issues)时请提供最小复现示例以及 Python、MatterAio 和 Mattermost 的版本，并删除令牌和隐私数据。提交拉取请求前请添加回归测试并运行本地检查。

## 许可证

[Apache License 2.0](https://github.com/Sergeydmitr/MatterAio/blob/main/LICENSE)
