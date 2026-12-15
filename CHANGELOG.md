# Changelog

## 1.2.0 - Unreleased

### Compatibility

- Support Python 3.11 through 3.15 and Mattermost 10.11 or later with one API v4 client.
  See the [compatibility matrix](docs/compatibility.md) for tested versions and server quirks.
- Keep the existing public API. REST redirects now raise `ApiError`, including for downloads.
  Configure the final server URL. Invalid thread filters and empty, `.` or `..` path segments
  now raise `ValueError` before the client sends a request.

### Security

- Hide credentials in configuration and authentication model representations.
  Serialized payloads still contain secrets and should stay out of logs.
- Reject WebSocket redirects that change the scheme, host or effective port.
- Require certifi 2026.10.18 or later to address PYSEC-2026-4320.

### Fixed

- Return an empty reaction list when Mattermost sends `null` after the last removal.
  Preserve search results when highlight matches are `null`.
- Parse numeric and HTTP-date `Retry-After` headers. Ignore invalid delays.
- Close dispatcher-owned WebSocket connections on cancellation. Stop retrying permanent
  connection errors such as invalid certificates and failed authorization.

### Maintenance

- Share REST response validation, request serialization and pagination across resources.
- Refresh dependencies and run unit tests on seven Python and OS combinations.
  Enforce 95% line and 90% branch coverage and test three Mattermost releases with PostgreSQL.
- Validate distributions and run CI before publishing to PyPI. Add English and Russian
  guides with runnable examples.

## 1.1.3 - 2026-09-01

- Include the changes from the 1.1.2 Git tag in the PyPI package.
- Allow websockets 17 and mypy 2. Refresh the lockfile and GitHub Actions.

## 1.1.2 - 2026-08-31 (Git tag)

- Validate page bounds, reject router cycles and report malformed WebSocket payloads
  as `WebSocketProtocolError`. Expose structured WebSocket reply errors.
- The package metadata at this tag still reported 1.1.1.

## 1.1.1 - 2026-05-05

### Added

- Async pagination iterators for teams, team members, channels, channel members, and channel
  posts.
- `ResponseValidationError` for successful REST responses that do not match expected typed
  models.

### Fixed

- Quote dynamic REST path segments before sending requests.

## 1.1.0 - 2026-05-05 (Git tag)

- This tag contained the changes listed under 1.1.1. Its package metadata still reported 1.0.2.

## 1.0.2 - 2026-05-05

### Fixed

- Pinned `astral-sh/setup-uv` to the resolvable `v8.1.0` tag in GitHub Actions
  workflows.

## 1.0.1 - 2026-05-04

### Fixed

- Updated GitHub Actions workflow actions to Node.js 24-compatible versions.

## 1.0.0 - 2026-05-04

First production/stable release.

### Added

- Async Mattermost REST client for users/auth, teams, channels, posts, reactions, and files.
- Typed Pydantic response models for supported Mattermost REST resources.
- Mattermost WebSocket client with typed `hello`, `posted`, and `status_change` events.
- Decorator-based WebSocket event routers and dispatcher.
- Resource-level endpoint documentation with returned data structures and request examples.
- GitHub Actions workflow for publishing distributions to PyPI.

### Notes

- MatterAio keeps the client explicit and async-only; methods map directly to Mattermost API
  calls without hidden multi-step workflows.
- Live Mattermost coverage remains opt-in via `MATTERAIO_RUN_INTEGRATION=1`.
