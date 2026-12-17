![MatterAio](https://raw.githubusercontent.com/Sergeydmitr/MatterAio/main/.github/assets/banner.png)

# MatterAio

[English](https://github.com/Sergeydmitr/MatterAio/blob/main/README.md) · [Русский](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ru.md) · [Deutsch](https://github.com/Sergeydmitr/MatterAio/blob/main/README.de.md) · Français · [日本語](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ja.md) · [简体中文](https://github.com/Sergeydmitr/MatterAio/blob/main/README.zh-CN.md)

[Documentation](https://sergeydmitr.github.io/MatterAio/) · [Référence de l’API](https://sergeydmitr.github.io/MatterAio/endpoints/) · [Historique des versions](https://github.com/Sergeydmitr/MatterAio/blob/main/CHANGELOG.md) · [Exemples](https://github.com/Sergeydmitr/MatterAio/tree/main/examples)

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

MatterAio est un client Python asynchrone pour l’API REST v4 et les événements WebSocket de Mattermost. Envoyez des notifications de compilation, consultez l’historique d’un canal ou réagissez aux nouveaux messages. Les méthodes REST renvoient des modèles Pydantic typés.

## Installation

Utilisez Python 3.11 ou une version ultérieure. Choisissez une seule commande pour installer la dernière version publiée sur PyPI.

```bash
python -m pip install matteraio
uv add matteraio
poetry add matteraio
```

Pour installer directement la branche `1.2.0`, utilisez Git et pip.

```bash
python -m pip install "git+https://github.com/Sergeydmitr/MatterAio.git@1.2.0"
```

## Vérifier le jeton du bot

Créez un bot dans Mattermost et donnez-lui accès à un canal de test. Affectez à `MM_URL` l’adresse HTTPS finale du serveur, avec ou sans le suffixe `/api/v4`. Le client REST refuse les redirections.

Définissez `MM_TOKEN` via votre gestionnaire de secrets ou saisissez le jeton dans Bash sans le conserver dans l’historique.

```bash
export MM_URL="https://chat.example.org"
read -rsp "Mattermost token: " MM_TOKEN && echo
export MM_TOKEN
```

Enregistrez ce code dans `bot.py` et lancez `python bot.py`. Le script affiche le nom du bot sans envoyer de message. Le gestionnaire de contexte ferme le client HTTP à la sortie du bloc.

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

Pour vous connecter par mot de passe, créez le client sans `token` et appelez `await client.users.login(login_id=login, password=password)`. Créez un nouveau client si vous changez d’identifiants.

## Messages d’un canal

Définissez `MM_CHANNEL_ID` avec l’identifiant du canal de test. Ajoutez l’une des fonctions avant `main` dans `bot.py`. Dans le bloc `async with`, appelez `await send_message(client)` ou `await read_history(client)` après `print`.

**Envoyer un message.** Chaque exécution publie un message et affiche son identifiant. Le bot doit pouvoir écrire dans le canal.

```python
async def send_message(client: MattermostClient) -> None:
    channel_id = os.environ["MM_CHANNEL_ID"]
    post = await client.posts.create(
        channel_id=channel_id,
        message="Hello from MatterAio!",
    )
    print(post.id)
```

**Lire l’historique.** L’itérateur charge les pages à la demande et s’arrête à la première page incomplète ou vide. Pour une seule page, appelez `await client.posts.list(channel_id, page=0, per_page=100)` avec l’identifiant du canal. Une page contient de 1 à 200 éléments au maximum selon le réglage choisi.

```python
async def read_history(client: MattermostClient) -> None:
    async for post in client.posts.iter_channel(os.environ["MM_CHANNEL_ID"], per_page=100):
        print(post.id)
```

## Écouter les événements WebSocket

Lancez ce script séparément avec les mêmes variables `MM_URL` et `MM_TOKEN`. Envoyez un message dans un canal accessible au bot. Le gestionnaire affiche les identifiants du canal et du message. Appuyez sur Ctrl+C pour arrêter le script.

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

Le répartiteur s’authentifie au démarrage. Consultez la [référence WebSocket](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/endpoints/websocket.md) pour les événements typés, les filtres et la reconnexion explicite.

## Gestion des erreurs

| Exception | Vérification |
| --- | --- |
| `AuthError` | Vérifiez le jeton (401) ou les autorisations du canal (403). |
| `RateLimitError` | En cas de réponse HTTP 429, consultez `retry_after` en secondes. Sa valeur peut être `None`. |
| `TransportError` | Vérifiez la connexion avant de réessayer. Une écriture peut avoir abouti malgré l’expiration du délai. |
| `ResponseValidationError` | Vérifiez le schéma de réponse du serveur. Évitez de journaliser le corps brut des réponses. |
| `WebSocketError` | Vérifiez la connexion et l’authentification avant de vous reconnecter. |

## Compatibilité

MatterAio 1.2.0 prend en charge Mattermost à partir de la version 10.11. La CI teste la série minimale, les versions ESR actives et la dernière série stable. La maintenance de la série 10.11 a pris fin. En production, choisissez une version maintenue. Voir les [versions des serveurs et les différences d’API](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/compatibility.md).

La CI utilise Python 3.11 à 3.15 sous Ubuntu et Python 3.15 sous Windows, avec le dernier correctif stable disponible sur chaque plateforme.

## Documentation pour les assistants IA

[llms.txt](https://sergeydmitr.github.io/MatterAio/llms.txt) · [llms-full.txt](https://sergeydmitr.github.io/MatterAio/llms-full.txt)

## Développement

Après toute modification des guides ou des exemples, régénérez le Markdown destiné à Context7 et incluez `ai/guides.md` dans votre commit.

```bash
python scripts/build_ai_docs.py --update
```

Générez les deux versions linguistiques et ouvrez [le site local](http://localhost:8000/).

```bash
uv run --locked --only-group docs python scripts/build_docs.py
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

Installez [uv](https://docs.astral.sh/uv/getting-started/installation/) et lancez les vérifications depuis la racine du dépôt.

```bash
uv sync --locked --all-groups
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked ruff check --select S src
uv run --locked mypy src tests
uv run --locked pytest -W error -m "not integration" --cov --cov-report=term --cov-report=xml --cov-report=html
uv run --locked python tests/check_coverage.py
```

Les tests unitaires doivent couvrir au moins 95 % des lignes et 90 % des branches. Ouvrez `htmlcov/index.html` en local ou téléchargez l’artefact `coverage` d’une [exécution terminée de la CI](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml?query=branch%3Amain).

### Tests d’intégration

Utilisez une nouvelle pile Docker Compose pour chaque version du serveur. Les tests créent des comptes, des équipes, des canaux, des fichiers et des messages. Exécutez-les uniquement sur un serveur local temporaire. La dernière commande supprime les conteneurs et volumes de test.

```bash
unset MATTERAIO_BASE_URL
export MATTERAIO_MM_VERSION=12.1.1
docker compose -f docker-compose.integration.yml up -d
MATTERAIO_RUN_INTEGRATION=1 uv run --locked pytest tests/integration -m integration
docker compose -f docker-compose.integration.yml down -v
```

## Contribuer

[Signalez un problème](https://github.com/Sergeydmitr/MatterAio/issues) avec un exemple minimal et les versions de Python, MatterAio et Mattermost. Supprimez les jetons et les données privées. Pour une pull request, ajoutez un test de régression et lancez les vérifications locales.

## Licence

[Apache License 2.0](https://github.com/Sergeydmitr/MatterAio/blob/main/LICENSE)
