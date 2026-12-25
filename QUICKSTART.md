# AI Runway: get your first result

**No installation:** [free browser calculator](https://ai-runway.goodbluff18.chatgpt.site/#calculator). No account, download or API key required.

## Developer offline demo
Download and extract the versioned ZIP. Open a terminal in the folder containing quickstart.py, check Python 3.9+ and run:

- Windows PowerShell: `py -3 -B quickstart.py`
- macOS/Linux: `python3 -B quickstart.py`

The synthetic fixture prints **74 units base, 90 high scenario** and MONITOR. No sign-in, network request, MCP installation or settings change occurs.

## Optional local MCP setup
Run `python3 -B setup_connector.py --client codex` or replace codex with claude (Windows: replace python3 with py -3). Review the dry-run command; add --apply only if you choose to modify the local client settings. Approve the tool normally. Signed-in client installation and provider pairing are not yet end-to-end verified. The README describes the legacy Gemini CLI configuration separately.

Call forecast(provider="example", window="weekly", proposed_units=10) for the bundled synthetic fixture.

## Experimental read-only Codex collector (optional)
On your own explicitly selected, signed-in Codex device, verify the selected account. Only if you want to read your own quota, run:

- Windows: `py -3 -B collect_codex.py --plan Plus | py -3 -B quickstart.py --snapshot -`
- macOS/Linux: `python3 -B collect_codex.py --plan Plus | python3 -B quickstart.py --snapshot -`

Replace Plus with the correct plan. The handoff validates an observation five minutes old or less, displays same-window length, time to reset at reading and remaining percentage. Copy one window at a time into the free browser calculator. Refresh after large tasks or reset. No account labels, chat content or tokens are uploaded via the handoff. No native automatic account sync or push.

Normalized collector snapshots are not interchangeable with the local MCP history schema; that requires actual same-unit historical burn readings. Do not invent history.

## Integrity and tests
Compare the ZIP SHA-256 with the published checksum. Windows: `Get-FileHash .\ai-runway-connector-v0.1.0-alpha.3.zip -Algorithm SHA256`. macOS: `shasum -a 256 ai-runway-connector-v0.1.0-alpha.3.zip`. Linux: `sha256sum ai-runway-connector-v0.1.0-alpha.3.zip`. RELEASE-MANIFEST.json identifies allowed files and individual digests. Run `python3 -B -m unittest -v` (or py -3 on Windows). MIT, monitor-only, no automatic pairing or push in this release.

## Optional native CLI status-line warning (experimental)

Claude Code and Antigravity CLI documented status-line hooks can display usage and monitor-only pace warnings from their own metadata, without any new model calls. Do not overwrite an existing custom status line; review and merge or chain the command. This has been tested against synthetic fixtures, not live signed-in clients. Claude data may only appear after a response. Missing or expired windows show unavailable. The pace estimate is straight-line, not a confidence interval; gateway spend percentages are separate from quota and are not billed amounts.

Claude Code settings, optional setup:

```json
{"statusLine":{"type":"command","command":"python3 -B \"/absolute/path/ai-runway/statusline.py\" --provider claude --plan Pro"}}
```

Antigravity CLI settings (~/.gemini/antigravity-cli/settings.json):

```json
{"statusLine":{"type":"command","command":"python3 -B \"/absolute/path/ai-runway/statusline.py\" --provider antigravity --plan Pro","stack_with_default":true}}
```

Replace plan and Python launcher as appropriate. See https://code.claude.com/docs/en/statusline and https://antigravity.google/docs/cli/statusline/. No remote push or provider auto-sync.

## Experimental Antigravity CLI quota check (optional)

On a selected, already signed-in account, Antigravity v1.5.22+ supports its official quota-only command. AI Runway accepts only a provisional JSON wrapper and has not verified a real account. Follow [ANTIGRAVITY.md](ANTIGRAVITY.md) for explicit local collection, validation and limitations; unrecognized or unsupported output fails closed. No data upload, provider pairing or background monitoring is enabled.
