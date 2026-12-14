# Mattermost server compatibility

Review date: 15 December 2026. Scope: the API exposed by MatterAio 1.1.3
as the starting point for 1.2.0.

## Server targets

MatterAio 1.2.0 targets Mattermost **10.11 and later** with one API v4 client.
Run integration tests on the latest patch of the minimum series, every active
Extended Support Release (ESR) and the current stable series. This matrix samples
the supported range. It does not cover every intermediate release or patch.
Mattermost has ended vendor support for 10.11. Use a maintained release for
production deployments.

| Server release | Role | Evidence | Integration plan |
| --- | --- | --- | --- |
| [12.1.1](https://github.com/mattermost/mattermost/releases/tag/v12.1.1) | Latest stable | API review and two live Preview smoke tests | Required |
| [11.7.16](https://github.com/mattermost/mattermost/releases/tag/v11.7.16) | Active ESR through 15 May 2027 | API review only | Required |
| [12.2.0](https://github.com/mattermost/mattermost/releases/tag/v12.2.0) | Marked as a prerelease at review time | Forward compatibility review only | Recheck when stable |
| [10.11.26](https://github.com/mattermost/mattermost/releases/tag/v10.11.26) | Minimum series, vendor support ended 15 August 2026 | API review only | Required |

The [official release policy](https://github.com/mattermost/docs/blob/bd09d959514c34e72a33c24663b5946682b656ec/source/product-overview/release-policy.md)
sets the ESR dates. The [server release table](https://github.com/mattermost/docs/blob/bd09d959514c34e72a33c24663b5946682b656ec/source/product-overview/mattermost-server-releases.md)
in that snapshot lists older patch levels. Use [published releases](https://github.com/mattermost/mattermost/releases)
to refresh patches and check prerelease flags before pinning CI images and before publishing.
The [Preview run](baseline-1.2.0.md#live-integration-run) covered a REST workflow
and delivery of a posted event. Full live compatibility remains to be verified.

## API comparison

Compared the tagged API v4 sources for [10.11.26](https://github.com/mattermost/mattermost/tree/v10.11.26/api/v4/source),
[11.7.16](https://github.com/mattermost/mattermost/tree/v11.7.16/api/v4/source)
and [12.1.1](https://github.com/mattermost/mattermost/tree/v12.1.1/api/v4/source).
The comparison matched HTTP verbs and normalized route templates, checked changes
in parameters, request bodies and response schemas, and examined server handlers
where the specification left questions open. It does not prove runtime behavior
for every permission, edition or server configuration.

| Resource | Direct methods | Additional helpers | Findings |
| --- | ---: | ---: | --- |
| Users | 6 | 0 | All three releases accept `me` in the user ID slot. Login adds optional `voip_device_id` in the newer schema. |
| Teams | 14 | 2 | The lookup placeholder changed from `name` to `team_name`. The URL on the wire stays the same. |
| Channels | 19 | 6 | The four membership and archive aliases and two iterators reuse existing operations. All three delete handlers read the permanent flag. |
| Posts | 12 | 1 | Newer specs expose optional `silent` on create and `propertyGroup` on get, list and thread. Existing calls omit them. |
| Files | 3 | 0 | Upload, metadata and byte download routes match. Check multipart field ordering and empty client IDs in live tests. |
| Reactions | 3 | 0 | Add, remove and list contracts match. |
| **Total** | **57** | **9** | **66 public resource methods** |

All 57 direct methods map to all three target releases. The `users.me()` method uses the
[documented current-user alias](https://github.com/mattermost/mattermost/blob/v12.1.1/api/v4/source/introduction.yaml#L56-L57).
The other helpers add no routes. No change in the reviewed response fields
requires a separate model family. Keep accepting additional fields while
validating required fields and reporting invalid response bodies.

The [10.11](https://github.com/mattermost/mattermost/blob/v10.11.26/server/public/model/websocket_message.go),
[active ESR](https://github.com/mattermost/mattermost/blob/v11.7.16/server/public/model/websocket_message.go)
and [stable](https://github.com/mattermost/mattermost/blob/v12.1.1/server/public/model/websocket_message.go)
WebSocket definitions share `authentication_challenge`, `hello`, `posted` and
`status_change`. Preserve the generic message fallback for other events.
The server version in `hello` is useful for diagnostics. REST calls should
work independently of WebSocket connections and avoid an extra version probe.

## Limitations in the minimum series

The [10.11 channel patch model](https://github.com/mattermost/mattermost/blob/v10.11.26/server/public/model/channel.go)
supports `group_constrained` but lacks `autotranslation` and `managed_category_name`.
The [11.7](https://github.com/mattermost/mattermost/blob/v11.7.16/server/public/model/channel.go)
and [12.1](https://github.com/mattermost/mattermost/blob/v12.1.1/server/public/model/channel.go)
models include both fields. Omit those two options on 10.11. MatterAio already
omits unset fields. Test ordinary channel updates on all three servers and verify
the resulting state before claiming support for optional fields.

## Checks for implementation and integration

The [10.11 post handler](https://github.com/mattermost/mattermost/blob/v10.11.26/server/channels/api4/post.go),
[active ESR post handler](https://github.com/mattermost/mattermost/blob/v11.7.16/server/channels/api4/post.go)
and [stable post handler](https://github.com/mattermost/mattermost/blob/v12.1.1/server/channels/api4/post.go)
apply the same thread rules. Add regression tests before changing validation.

- A nonempty `from_post` requires a nonzero `from_create_at`.
- Nonzero `from_create_at` and `from_update_at` are mutually exclusive.
- `updates_only=True` requires a nonzero `from_update_at` and excludes direction `up`.
- A nonempty direction must be `up` or `down`.
- For channel posts, the handler prioritizes `after` over `before` when both
  are supplied. Document the ambiguity and test the behavior.
- The [10.11 specification](https://github.com/mattermost/mattermost/blob/v10.11.26/api/v4/source/posts.yaml)
  omits the `type` query parameter for channel posts. The [11.7](https://github.com/mattermost/mattermost/blob/v11.7.16/api/v4/source/posts.yaml#L613-L617)
  and [12.1](https://github.com/mattermost/mattermost/blob/v12.1.1/api/v4/source/posts.yaml#L759-L763)
  specifications document it, but none of the three reviewed handlers visibly
  applies it. Check mixed post types on each server before promising filtered
  results. Local filtering would change pagination.
- Verify authentication, member pagination, reactions, file round trips,
  post search, denied operations and WebSocket authentication and events on
  all three pinned releases. Explicitly record any skipped scenarios.

MatterAio 1.2.0 keeps the existing public API. The new `silent`, `propertyGroup`
and `voip_device_id` parameters are outside the scope of this release.
