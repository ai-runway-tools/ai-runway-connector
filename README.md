# AI Runway — Local Connector Alpha

[Try the free calculator](https://ai-runway.goodbluff18.chatgpt.site/) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## Start here

- [Free web calculator](https://ai-runway.goodbluff18.chatgpt.site/#calculator) — no installation.
- [One-command synthetic demo and optional local MCP](QUICKSTART.md). Optional experimental Claude Code and Antigravity CLI status-line warnings are documented in QUICKSTART.md. Native automatic account pairing and push are not available in this alpha.

A privacy-conscious, monitor-only local connector for AI quota runway planning. This repository contains no hosted private account backend or user data. Provider API billing and consumer subscription quotas are distinct. Live account pairing is experimental and should be verified locally.

# AI Runway — local developer connector alpha
Python 3.9+; no dependencies. Read-only stdio MCP, monitor-only. Selected local snapshot only; no API keys, network, program or chat contents. This developer test is not yet a live provider connector, remote MCP, auto-sync, or push notification. A fixed synthetic clock is for the sample only. Do not send real account data into the sample file.

1. Extract this folder.
2. Run tests: python -B -m unittest -v
3. For Claude Code and Codex, use absolute paths and replace python3 with your Python launcher. Approve local tool installation in the client normally:
   claude mcp add --transport stdio ai-runway -- python3 /abs/connector/server.py --metadata /abs/connector/fixture.json --as-of 2026-12-25T00:00:00Z
   codex mcp add ai-runway -- python3 /abs/connector/server.py --metadata /abs/connector/fixture.json --as-of 2026-12-25T00:00:00Z
4. Gemini CLI: merge the following into settings.json after backing it up:
   {"mcpServers":{"ai-runway":{"command":"python3","args":["/abs/connector/server.py","--metadata","/abs/connector/fixture.json","--as-of","2026-12-25T00:00:00Z"]}}}
5. Ask the client to call forecast(provider="example", window="weekly", proposed_units=10). Expected base at reset 74, high 90 out of 100.
6. For real imported data use source_type user_import with actual authorized usage/limit/reset and >=3 daily burn observations of the same unit; omit --as-of. Stale, unknown, expired or invalid data is REVIEW, never zero. No silent changes.

Official client guides: https://developers.openai.com/codex/mcp ; https://code.claude.com/docs/en/mcp ; https://geminicli.com/docs/tools/mcp-server/ .

## Normalize metadata from any supported developer API
normalize.py accepts explicitly extracted **final usage metadata only**, not the actual request/response contents or conversation. Provide provider openai/grok (Responses), anthropic (Messages), gemini (GenerateContent usageMetadata), model, observed_at, and usage. It preserves reported counts; avoids double-counting reasoning or cache tokens; unknown fields remain null. xAI reports actual cost in USD ticks (10^10 ticks per USD). Other provider billed costs are not assumed from token counts. No calls are made to any model or billing API. Sources: https://developers.openai.com/api/docs/guides/agents-api/observability ; https://platform.claude.com/docs/en/build-with-claude/prompt-caching ; https://ai.google.dev/api/generate-content ; https://docs.grok.com/developers/cost-tracking . 

Native MCP Events transport prototype: events_transport.py implements webhook signing, public-address validation with DNS pinning + TLS hostname validation, challenge verification and deterministic subscription identity, with tests restricted to mocked destinations. No live subscriptions or callback deliveries. The current managed Cloudflare Site has HTTP fetch but no raw TCP; do not wire arbitrary callback URLs to Worker fetch. A production backend needs encrypted signing-secret storage, expiry, event filter and identity enforcement, durable deduplicated outbox, retry with stable IDs, revocation, and actual authorized callback verification/delivery test. Official docs: https://developers.openai.com/plugins/build/mcp-events .

Assisted installation (Windows/macOS/Linux with Python and the selected vendor CLI installed). From the extracted package, run:
- python setup_connector.py --client codex
- python setup_connector.py --client claude
- python setup_connector.py --client gemini
Review the dry-run command; add --apply only if you choose to modify that client's MCP configuration. Uses the client’s standard listing/add command, refuses overwriting ai-runway, never passes auto-trust flags or signs into providers. Bundled fixture is synthetic; choose --metadata /path/authorized.json for fresh user-import data. Client configuration syntax is documented and generated command tests passed; actual installations on those clients are not yet verified. The hosted ChatGPT Site plugin is separate, available in its owner's Plugins.

### Subscription allowance collection (local alpha)
- **Codex**: on a device you have selected and signed into, run `python collect_codex.py --plan Plus`. The official [Codex App Server](https://learn.chatgpt.com/docs/app-server) supports `account/rateLimits/read` and optional `account/usage/read`. The collector outputs only normalized account allowance metadata; use the local manual quickstart handoff (see QUICKSTART.md); it is not directly compatible with the MCP historical burn schema. Optional `--include-daily` is reported activity tokens, not bills or quota. Select and verify the account locally before import. No upload, login, session history or model invocation. Tested with fixtures; signed-in end-to-end test pending.
- **Claude Code**: the [documented statusline](https://code.claude.com/docs/en/statusline) supplies five-hour/seven-day percentages and reset timestamps on eligible plans after a response. `claude_snapshot` normalizes only these fields. Actual statusline installation and account testing pending; no changes to current user settings.
- **Google Antigravity**: [statusline metadata](https://antigravity.google/docs/cli/statusline/) has eligible model-group quota windows. `antigravity_status_snapshot` normalizes a documented sample shape. The [usage command](https://antigravity.google/docs/cli/commands/usage/) supports JSON. Alpha.3 includes an explicit opt-in [experimental collector](ANTIGRAVITY.md) for a provisional shape; the real output still needs an authorized device test. These coding-plan limits are not Gemini Apps quota.
- **Grok**: consumer quota may be viewed on supported surfaces; no verified programmatic consumer meter yet. Manual snapshots only. The API billing adapter is separate.

## Directory links

[ToolIndex](https://toolindex.org/) — directory of developer and AI agent tools.
