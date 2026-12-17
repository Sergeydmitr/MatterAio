![MatterAio](https://raw.githubusercontent.com/Sergeydmitr/MatterAio/main/.github/assets/banner.png)

# MatterAio

[English](https://github.com/Sergeydmitr/MatterAio/blob/main/README.md) · [Русский](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ru.md) · [Deutsch](https://github.com/Sergeydmitr/MatterAio/blob/main/README.de.md) · [Français](https://github.com/Sergeydmitr/MatterAio/blob/main/README.fr.md) · 日本語 · [简体中文](https://github.com/Sergeydmitr/MatterAio/blob/main/README.zh-CN.md)

[ドキュメント](https://sergeydmitr.github.io/MatterAio/) · [API リファレンス](https://sergeydmitr.github.io/MatterAio/endpoints/) · [変更履歴](https://github.com/Sergeydmitr/MatterAio/blob/main/CHANGELOG.md) · [サンプル](https://github.com/Sergeydmitr/MatterAio/tree/main/examples)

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

MatterAio は、Mattermost の REST API v4 と WebSocket イベントを扱う非同期 Python クライアントです。ビルド結果の通知、チャンネル履歴の取得、新しい投稿への応答に利用できます。REST メソッドは型付きの Pydantic モデルを返します。

## インストール

Python 3.11 以降が必要です。次のいずれかのコマンドで PyPI から最新版をインストールします。

```bash
python -m pip install matteraio
uv add matteraio
poetry add matteraio
```

`1.2.0` ブランチから直接インストールする場合は Git と pip を使います。

```bash
python -m pip install "git+https://github.com/Sergeydmitr/MatterAio.git@1.2.0"
```

## ボットのトークンを確認する

Mattermost でボットを作成し、テスト用チャンネルへのアクセスを許可します。`MM_URL` にはサーバーの最終的な HTTPS アドレスを指定します。末尾に `/api/v4` が付いていても構いません。REST クライアントはリダイレクトを拒否します。

シークレット管理ツールで `MM_TOKEN` を設定するか、次のように Bash の履歴に残さずにトークンを入力します。

```bash
export MM_URL="https://chat.example.org"
read -rsp "Mattermost token: " MM_TOKEN && echo
export MM_TOKEN
```

次のコードを `bot.py` に保存し、`python bot.py` を実行します。メッセージを送信せずにボットのユーザー名を表示します。ブロックを抜けるとコンテキストマネージャーが HTTP クライアントを閉じます。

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

パスワード認証では `token` を指定せずにクライアントを作成し、`await client.users.login(login_id=login, password=password)` を呼び出します。認証情報を変更する場合はクライアントを作り直してください。

## チャンネルの投稿を操作する

`MM_CHANNEL_ID` にテスト用チャンネルの ID を設定します。`bot.py` の `main` の前に以下の関数のいずれかを追加し、`async with` ブロックの `print` の後で `await send_message(client)` または `await read_history(client)` を呼び出します。

**メッセージの送信**　実行するたびにメッセージを 1 件投稿し、その ID を表示します。ボットにはチャンネルへの投稿権限が必要です。

```python
async def send_message(client: MattermostClient) -> None:
    channel_id = os.environ["MM_CHANNEL_ID"]
    post = await client.posts.create(
        channel_id=channel_id,
        message="Hello from MatterAio!",
    )
    print(post.id)
```

**履歴の取得**　イテレーターは必要に応じてページを取得し、件数が指定数に満たない場合や空の場合に停止します。1 ページだけ取得するには、チャンネル ID を指定して `await client.posts.list(channel_id, page=0, per_page=100)` を呼び出します。ページサイズは 1～200 です。

```python
async def read_history(client: MattermostClient) -> None:
    async for post in client.posts.iter_channel(os.environ["MM_CHANNEL_ID"], per_page=100):
        print(post.id)
```

## WebSocket イベントを受信する

同じ `MM_URL` と `MM_TOKEN` を使い、別のスクリプトとして実行します。ボットが閲覧できるチャンネルに投稿すると、ハンドラーがチャンネル ID と投稿 ID を表示します。Ctrl+C で停止します。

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

ディスパッチャーは起動時に認証を行います。型付きイベント、フィルター、明示的な再接続については [WebSocket リファレンス](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/endpoints/websocket.md)をご覧ください。

## エラー処理

| 例外 | 確認事項 |
| --- | --- |
| `AuthError` | トークン（401）またはチャンネルの権限（403）を確認します。 |
| `RateLimitError` | HTTP 429 の場合は `retry_after`（秒）を確認します。`None` の場合もあります。 |
| `TransportError` | 再試行の前に接続を確認します。タイムアウトしても書き込みが成功している場合があります。 |
| `ResponseValidationError` | サーバーの応答スキーマを確認します。応答本文をそのままログに残さないでください。 |
| `WebSocketError` | 再接続の前に接続状態と認証を確認します。 |

## 互換性

MatterAio 1.2.0 は Mattermost 10.11 以降に対応しています。CI では最小対応系列、サポート期間中の ESR、最新の安定版系列をテストします。10.11 はサポートが終了したため、本番環境ではサポート中のバージョンを使用してください。[サーバーの対応表と API の違い](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/compatibility.md)もご覧ください。

CI では Ubuntu 上の Python 3.11～3.15 と Windows 上の Python 3.15 を使い、各環境で利用可能な最新の安定パッチを選択します。

## AI アシスタント向けドキュメント

[llms.txt](https://sergeydmitr.github.io/MatterAio/llms.txt) · [llms-full.txt](https://sergeydmitr.github.io/MatterAio/llms-full.txt)

## 開発

ガイドやサンプルを変更したら Context7 用の Markdown を更新し、`ai/guides.md` をコミットしてください。

```bash
python scripts/build_ai_docs.py --update
```

両言語のドキュメントをビルドし、[ローカルサイト](http://localhost:8000/)を開きます。

```bash
uv run --locked --only-group docs python scripts/build_docs.py
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

[uv](https://docs.astral.sh/uv/getting-started/installation/) をインストールし、リポジトリのルートで以下のチェックを実行します。

```bash
uv sync --locked --all-groups
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked ruff check --select S src
uv run --locked mypy src tests
uv run --locked pytest -W error -m "not integration" --cov --cov-report=term --cov-report=xml --cov-report=html
uv run --locked python tests/check_coverage.py
```

単体テストのカバレッジの下限は行が 95%、分岐が 90% です。ローカルの `htmlcov/index.html` を開くか、完了した [CI ジョブ](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml?query=branch%3Amain)から `coverage` 成果物をダウンロードします。

### 結合テスト

サーバーのバージョンごとに新しい Docker Compose 環境を用意します。テストではアカウント、チーム、チャンネル、ファイル、投稿を作成します。使い捨てのローカルサーバーでのみ実行してください。最後のコマンドはテスト用のコンテナとボリュームを削除します。

```bash
unset MATTERAIO_BASE_URL
export MATTERAIO_MM_VERSION=12.1.1
docker compose -f docker-compose.integration.yml up -d
MATTERAIO_RUN_INTEGRATION=1 uv run --locked pytest tests/integration -m integration
docker compose -f docker-compose.integration.yml down -v
```

## 貢献方法

[問題の報告](https://github.com/Sergeydmitr/MatterAio/issues)には最小限の再現例と Python、MatterAio、Mattermost のバージョンを添えてください。トークンや個人情報は削除してください。プルリクエストには回帰テストを追加し、ローカルでチェックを実行してください。

## ライセンス

[Apache License 2.0](https://github.com/Sergeydmitr/MatterAio/blob/main/LICENSE)
