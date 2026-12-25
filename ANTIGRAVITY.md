# Experimental quota-only Antigravity collector

This reads the user-selected, already signed-in installed Antigravity CLI locally. It is a separate opt-in command, not automatic monitoring, not an OAuth connector, not a model API call, and not a background process. Version 1.5.22+ is required. The official documentation describes `agy usage --json` as a direct quota check; it does not publish a stable JSON envelope. We accept only a known provisional wrapper, with synthetic tests, and refuse other shapes. **Actual account collection has not been validated.**

1. Install Antigravity CLI from Google's official [getting-started guide](https://antigravity.google/docs/getting-started/) and authenticate yourself through the normal provider client if not already signed in.
2. Confirm the currently selected account and subscription. No new account, no credentials to AI Runway.
3. From the extracted AI Runway connector directory, run:

```sh
python collect_antigravity.py --collect --plan "Google AI Pro" > runway-reading.json
python quickstart.py --snapshot runway-reading.json
```

Replace the plan label with the plan you actually selected. The collector uses only fixed `agy --version` and `agy usage --json` arguments, reads bounded output, and produces only provider, explicitly chosen plan, timestamp, validated allowance scope, percentage remaining and reset countdown. It never reads CLI credentials or chat logs, uploads data, or calls private provider APIs. The provider command uses its normal existing authenticated quota connection. An unrecognized/unsupported result exits nonzero, with no fallback to another account or model call.

If you prefer to inspect a selected file before normalizing it:

```sh
agy usage --json > agy-usage-local.json
python collect_antigravity.py --check-json agy-usage-local.json --plan "Google AI Pro"
```

Keep the raw output local, and do not put it into an issue, chat or shared folder. The diagnostic never launches the CLI. Delete the raw file when no longer needed. No sample is presented as a real reading. A fresh complete normalized reading can be used by the existing local quickstart. Compare against provider displayed usage before relying on the experimental collector.

## Scope and limits

* The command is for the Antigravity subscription, not a Gemini API key or general Google Gemini Apps account. Do not equate the Antigravity Gemini model group and Gemini Apps allowance without provider evidence. Antigravity third-party Claude/GPT group is separate from each provider's direct subscriptions.
* Personal Free/Google AI Plus generally have weekly quotas; paid Google AI Pro/Ultra have five-hour and weekly limits, and trials may differ. Gemini Team members can have per-user five-hour and weekly Gemini quota. Workspace pay-as-you-go, Google Cloud and Gemini Enterprise can return informational groups or no personal quota bars. API-key sessions lack this subscription reading. Use the provider's own billing views for those costs and quotas.
* Percent windows only; count-only quota lacking a denominator, unrecognized groups, missing/expired resets, disabled/hidden windows, and malformed records are skipped. Zero remaining is valid when a real future reset is provided. Unknown schemas and ambiguous duplicates fail closed. No unsupported row is silently treated as zero usage. No estimate guarantees future availability.
* The provider may change JSON fields, quotas or limits. Check new versions against official documentation and obtain an authorized synthetic/redacted fixture locally before extending parsers. The supplied tests use only synthetic data and local mock process examples, never a real provider account.

Sources: [quota command](https://antigravity.google/docs/cli/commands/usage/), [plans and quota by device/auth type](https://antigravity.google/docs/plans/), [Google's repository maintainer confirmation of v1.5.22](https://github.com/google-antigravity/antigravity-cli/issues/543), [separate documented status-line payload](https://antigravity.google/docs/cli/statusline/).
