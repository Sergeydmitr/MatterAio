![MatterAio](https://raw.githubusercontent.com/Sergeydmitr/MatterAio/main/.github/assets/banner.png)

# MatterAio

[English](https://github.com/Sergeydmitr/MatterAio/blob/main/README.md) · [Русский](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ru.md) · Deutsch · [Français](https://github.com/Sergeydmitr/MatterAio/blob/main/README.fr.md) · [日本語](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ja.md) · [简体中文](https://github.com/Sergeydmitr/MatterAio/blob/main/README.zh-CN.md)

[Dokumentation](https://sergeydmitr.github.io/MatterAio/) · [API-Referenz](https://sergeydmitr.github.io/MatterAio/endpoints/) · [Änderungen](https://github.com/Sergeydmitr/MatterAio/blob/main/CHANGELOG.md) · [Beispiele](https://github.com/Sergeydmitr/MatterAio/tree/main/examples)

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

MatterAio ist ein asynchroner Python-Client für die REST-API v4 und WebSocket-Ereignisse von Mattermost. Versende Build-Benachrichtigungen, lies den Kanalverlauf oder reagiere auf neue Nachrichten. Die REST-Methoden liefern typisierte Pydantic-Modelle.

## Installation

Verwende Python ab Version 3.11. Installiere die aktuelle Version von PyPI mit einem der folgenden Befehle.

```bash
python -m pip install matteraio
uv add matteraio
poetry add matteraio
```

So installierst du den Branch `1.2.0` direkt mit Git und pip.

```bash
python -m pip install "git+https://github.com/Sergeydmitr/MatterAio.git@1.2.0"
```

## Bot-Token prüfen

Erstelle einen Bot in Mattermost und gib ihm Zugriff auf einen Testkanal. Setze `MM_URL` auf die endgültige HTTPS-Adresse des Servers, wahlweise mit `/api/v4` am Ende. Der REST-Client lehnt Weiterleitungen ab.

Setze `MM_TOKEN` über deinen Secret-Manager oder gib das Token in Bash ein, ohne es im Befehlsverlauf zu speichern.

```bash
export MM_URL="https://chat.example.org"
read -rsp "Mattermost token: " MM_TOKEN && echo
export MM_TOKEN
```

Speichere den Code als `bot.py` und starte ihn mit `python bot.py`. Er gibt den Benutzernamen des Bots aus, ohne eine Nachricht zu senden. Der Kontextmanager schließt den HTTP-Client beim Verlassen des Blocks.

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

Für die Anmeldung per Passwort erstellst du den Client ohne `token` und rufst `await client.users.login(login_id=login, password=password)` auf. Erstelle beim Wechsel der Zugangsdaten einen neuen Client.

## Nachrichten im Kanal

Setze `MM_CHANNEL_ID` auf die ID des Testkanals. Füge eine der Funktionen vor `main` in `bot.py` ein. Rufe im Block `async with` nach `print` entweder `await send_message(client)` oder `await read_history(client)` auf.

**Nachricht senden.** Jeder Aufruf erstellt eine Nachricht und gibt ihre ID aus. Der Bot braucht Schreibrechte im Kanal.

```python
async def send_message(client: MattermostClient) -> None:
    channel_id = os.environ["MM_CHANNEL_ID"]
    post = await client.posts.create(
        channel_id=channel_id,
        message="Hello from MatterAio!",
    )
    print(post.id)
```

**Verlauf lesen.** Der Iterator lädt Seiten nach Bedarf bis zur ersten unvollständigen oder leeren Seite. Eine einzelne Seite erhältst du mit `await client.posts.list(channel_id, page=0, per_page=100)`. Zulässig sind 1 bis 200 Einträge pro Seite.

```python
async def read_history(client: MattermostClient) -> None:
    async for post in client.posts.iter_channel(os.environ["MM_CHANNEL_ID"], per_page=100):
        print(post.id)
```

## WebSocket-Ereignisse empfangen

Starte das Skript separat mit denselben Werten für `MM_URL` und `MM_TOKEN`. Sende eine Nachricht in einem für den Bot lesbaren Kanal. Der Handler gibt die IDs von Kanal und Nachricht aus. Beende das Skript mit Strg+C.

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

Der Dispatcher authentifiziert sich beim Start. Die [WebSocket-Referenz](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/endpoints/websocket.md) beschreibt typisierte Ereignisse, Filter und den manuellen Wiederaufbau der Verbindung.

## Fehlerbehandlung

| Ausnahme | Was du prüfen solltest |
| --- | --- |
| `AuthError` | Prüfe das Token (401) oder die Kanalberechtigungen (403). |
| `RateLimitError` | Prüfe bei HTTP 429 die Wartezeit `retry_after` in Sekunden. Sie kann `None` sein. |
| `TransportError` | Prüfe vor einem erneuten Versuch die Verbindung. Trotz Zeitüberschreitung kann der Schreibvorgang erfolgreich gewesen sein. |
| `ResponseValidationError` | Prüfe das Antwortschema des Servers. Protokolliere keine unverarbeiteten Antwortdaten. |
| `WebSocketError` | Prüfe vor dem erneuten Verbindungsaufbau die Verbindung und die Authentifizierung. |

## Kompatibilität

MatterAio 1.2.0 unterstützt Mattermost ab 10.11. Die CI prüft die älteste unterstützte Reihe, aktive ESR-Versionen und die aktuelle stabile Reihe. Für 10.11 ist der Herstellersupport ausgelaufen. Verwende im Produktivbetrieb eine gepflegte Version. Siehe [Serverversionen und API-Unterschiede](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/compatibility.md).

Die CI verwendet Python 3.11–3.15 unter Ubuntu und 3.15 unter Windows, jeweils mit dem neuesten stabilen Patch für die Plattform.

## Dokumentation für KI-Assistenten

[llms.txt](https://sergeydmitr.github.io/MatterAio/llms.txt) · [llms-full.txt](https://sergeydmitr.github.io/MatterAio/llms-full.txt)

## Entwicklung

Aktualisiere nach Änderungen an Anleitungen oder Beispielen das Markdown für Context7 und committe `ai/guides.md`.

```bash
python scripts/build_ai_docs.py --update
```

Erstelle beide Sprachversionen und öffne die [lokale Vorschau](http://localhost:8000/).

```bash
uv run --locked --only-group docs python scripts/build_docs.py
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

Installiere [uv](https://docs.astral.sh/uv/getting-started/installation/) und starte die Prüfungen im Stammverzeichnis des Repositorys.

```bash
uv sync --locked --all-groups
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked ruff check --select S src
uv run --locked mypy src tests
uv run --locked pytest -W error -m "not integration" --cov --cov-report=term --cov-report=xml --cov-report=html
uv run --locked python tests/check_coverage.py
```

Die Unit-Tests müssen mindestens 95 % der Zeilen und 90 % der Verzweigungen abdecken. Öffne `htmlcov/index.html` lokal oder lade das Artefakt `coverage` aus einem abgeschlossenen [CI-Lauf](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml?query=branch%3Amain) herunter.

### Integrationstests

Verwende für jede Serverversion einen neuen Docker-Compose-Stack. Die Tests erstellen Konten, Teams, Kanäle, Dateien und Nachrichten. Führe sie nur auf einem temporären lokalen Server aus. Der letzte Befehl entfernt die Testcontainer und Volumes.

```bash
unset MATTERAIO_BASE_URL
export MATTERAIO_MM_VERSION=12.1.1
docker compose -f docker-compose.integration.yml up -d
MATTERAIO_RUN_INTEGRATION=1 uv run --locked pytest tests/integration -m integration
docker compose -f docker-compose.integration.yml down -v
```

## Mitwirken

[Melde Probleme](https://github.com/Sergeydmitr/MatterAio/issues) mit einem Minimalbeispiel und den Versionen von Python, MatterAio und Mattermost. Entferne Tokens und private Daten. Ergänze bei Pull Requests einen Regressionstest und führe die lokalen Prüfungen aus.

## Lizenz

[Apache License 2.0](https://github.com/Sergeydmitr/MatterAio/blob/main/LICENSE)
