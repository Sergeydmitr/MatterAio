# MatterAio 1.2.0 development baseline

This snapshot describes MatterAio 1.1.3 at [98fc4da](https://github.com/Sergeydmitr/MatterAio/commit/98fc4dab50598d8d09a9957c5d8a3beacfe47b66) on 15 December 2026.
It records the starting point for the 1.2.0 branch. It does not certify server compatibility.

## Scope and checks

The package exposes 69 names through `__all__`. All resolve on import.
Six REST resources expose 66 public methods, including pagination helpers.
The REST client owns the HTTP session and response validation. The WebSocket client
manages a separate connection. Event parsing and handler dispatch are separate layers.

| Check on Linux with CPython 3.12.14 | Result |
| --- | --- |
| Locked environment | 25 external packages in the lock, including conditional dependencies |
| Ruff format, lint and security rules on package code | Passed |
| mypy on source and tests | Passed |
| Default pytest suite | 81 passed, 2 opt-in integration tests skipped |
| Build from source | sdist and wheel built successfully |

## Unit coverage

Measured with coverage.py 7.18.0, including branches. Live tests are excluded so
that the baseline can be reproduced without a running Mattermost server.

| Metric | Covered | Total | Coverage |
| --- | ---: | ---: | ---: |
| Statements | 1,031 | 1,134 | 90.92% |
| Branches | 109 | 168 | 64.88% |
| Combined | 1,140 | 1,302 | 87.56% |

Prioritize invalid pagination arguments, team and channel member iteration, post
filters, unexpected response formats, WebSocket failures and dispatcher shutdown.
Track statement and branch coverage separately when setting CI thresholds.

## Follow-up work

| Priority | Action | Stage |
| --- | --- | --- |
| High | Refresh the locked TLS trust store and repeat the advisory check across all platform markers. | 3 |
| High | Keep credentials out of object representations and add regression tests with synthetic values. | 4 |
| Medium | Ensure redirects cannot be mistaken for successful file downloads. | 4 |
| Medium | Test retry delays expressed as HTTP dates and reject invalid numeric delays. | 4 |
| Medium | Define connection ownership on cancellation and distinguish permanent WebSocket configuration errors from transient failures. | 4–5 |
| Medium | Compare REST models and events against supported server releases before adding version-specific behavior. | 2, 5 |
| Medium | Consolidate repeated pagination and list validation without changing public signatures or request counts. | 5 |
| Medium | Test versioned Mattermost images and run the seven agreed OS and Python combinations in CI. | 6–7 |
| Low | Align contributor guidance with the Python 3.11 minimum and reconcile the changelog through 1.1.3. | 9–10 |

## Reproduce the baseline

Run from the repository root at the linked revision.

```sh
uv sync --locked --all-groups --python 3.12.14
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked ruff check src --select S
uv run --locked mypy src tests
uv run --locked --with coverage==7.18.0 coverage run --branch --source=matteraio -m pytest -q
uv run --locked --with coverage==7.18.0 coverage report -m
uv build
```

Dependency advisories change over time. Check all versions pinned in `uv.lock`,
including Windows-only dependencies, against current advisory data before release.

## Python compatibility probes

On Linux x86-64, CPython 3.11.18, 3.12.16, 3.13.18 and 3.14.10 each passed
81 tests with the original lock. The two live tests were disabled in each run.

On CPython 3.15.2, the locked `pydantic-core==2.46.5` has no matching wheel.
Building it from source with Rust succeeded and all 81 tests passed with the original lock.
An isolated installation of the MatterAio 1.1.3 wheel with Pydantic 2.14.4 and
pydantic-core 2.50.5 passed all 81 unit tests. That run used freshly resolved
dependencies. Repeat with the updated lock in stage 3 and set an explicit
pytest-asyncio fixture loop scope to address the deprecation warning.

## Live integration run

Both opt-in tests passed on CPython 3.12.14 against a local Mattermost Preview
12.1.1 instance. They exercised REST resources and WebSocket delivery of a
`posted` event. The server was bound to loopback only.

The Docker VFS driver exhausted the available disk while unpacking the original
image. For this run, the official Linux amd64 filesystem was exported and
imported as one layer. A temporary Compose override restored the image environment,
working directory and entrypoint. The repository Compose file was unchanged.

Image reference used for the export:

```text
mattermost/mattermost-preview@sha256:3de9ec8473ce4c7ddc33abe6fa13bb7087162d404a4fda6f29e7bc0d85c18192
```

This single preview build does not establish support for current or ESR releases.
