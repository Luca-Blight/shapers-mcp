# Shapers MCP

[![Shapers MCP connector](https://glama.ai/mcp/connectors/si.shapers/shapers/badges/score.svg)](https://glama.ai/mcp/connectors/si.shapers/shapers) [![PyPI version](https://img.shields.io/pypi/v/shapers-mcp)](https://pypi.org/project/shapers-mcp/)

Find engineers and scientists through public work. Ask for a shortlist with sources, look up a builder, or find related projects. [Check tool costs](https://shapers.si/pricing).

[Privacy policy](https://shapers.si/privacy) · [Support](mailto:support@shapers.si)

**Streamable HTTP endpoint** — `https://shapers.si/mcp`. The Python bridge defaults to this URL starting with version 0.1.1. Keep existing connections on their configured URL until the [release checks](https://github.com/Luca-Blight/shapers-mcp/blob/main/docs/origin-migration.md) pass.

## Client setup after verification

For a new connection, sign in when prompted. Use a fresh OAuth session when changing hosts.
The Kiro and VS Code links open the server configuration for review. Confirm the URL is `https://shapers.si/mcp` before installing.

| Client | Connect |
| --- | --- |
| Claude Code | Run `claude mcp add --transport http shapers https://shapers.si/mcp`, then open `/mcp` to authenticate. |
| Codex / Agent Plugins | Run `codex mcp add shapers --url https://shapers.si/mcp` (and `codex mcp login shapers`), or load the root [plugin.json](plugin.json) manifest. |
| VS Code | [Install in VS Code](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522shapers%2522%252C%2522type%2522%253A%2522http%2522%252C%2522url%2522%253A%2522https%253A%252F%252Fshapers.si%252Fmcp%2522%257D) or run **MCP: Add Server**, select HTTP, enter the endpoint, and name it `shapers`. |
| Kiro IDE | [![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=shapers&config=%7B%22url%22%3A%22https%3A%2F%2Fshapers.si%2Fmcp%22%2C%22disabled%22%3Afalse%2C%22autoApprove%22%3A%5B%5D%7D) or add `"shapers": {"url": "https://shapers.si/mcp"}` under `mcpServers` in `~/.kiro/settings/mcp.json`. |
| Cursor | Copy the Shapers entry from [.mcp.json](.mcp.json) into your MCP settings. |
| Grok Build | The [.grok-plugin manifest](.grok-plugin/plugin.json) uses the same remote MCP configuration. |
| Grok Web | Open `grok.com/connectors`, select **New Connector -> Custom**, and enter `https://shapers.si/mcp`. |
| Google Antigravity | From a reviewed checkout, run `agy plugin install .`. Open `/plugin`, expand **shapers** under **Installed**, and choose **Sign in**. See the [native package guide](.antigravity-plugin/README.md). |
| Gemini CLI | Run `gemini extensions install https://github.com/Luca-Blight/shapers-mcp`, enter your Shapers API key at the prompt, restart Gemini CLI, and run `gemini mcp list`. |
| Perplexity | Add `https://shapers.si/mcp` as a **Custom Remote Connector** in Account or Project settings. |
| Mistral Le Chat | Go to **Connectors -> + Add Connector -> Custom MCP Connector** and enter `https://shapers.si/mcp`. |
| Amazon Q CLI | Once [PyPI](https://pypi.org/project/shapers-mcp/#history) lists 0.1.1, set `uvx` as the command and `shapers-mcp@0.1.1` as its argument in `~/.aws/amazonq/mcp.json`. |
| Kiro Powers | Open the Kiro Powers panel, select **Add power from GitHub**, and enter `https://github.com/Luca-Blight/shapers-mcp`. |

The Gemini CLI extension sends the key to the Shapers endpoint in the `X-API-Key` header. Keep it in your client’s private settings. OAuth clients discover the sign-in service from the MCP endpoint.

## Local stdio bridge (npm & PyPI)

This revision of the zero-dependency bridge forwards JSON-RPC to `https://shapers.si/mcp`. To test this checkout locally without changing installed clients, run one of the following from the repository root.

```bash
node ./bin/shapers-mcp.mjs --help
PYTHONPATH=src python -m shapers_mcp --help
```

Once [PyPI](https://pypi.org/project/shapers-mcp/#history) lists 0.1.1, check the Python bridge with `uvx shapers-mcp@0.1.1 --version` and `uvx shapers-mcp@0.1.1 --help`. Confirm the default URL is `https://shapers.si/mcp` before connecting. Omit `--help` to run the bridge. Use Node from a reviewed checkout until an official npm release is verified.

Set `SHAPERS_API_KEY` (sent as `X-API-Key`) or `SHAPERS_ACCESS_TOKEN` (sent as `Authorization: Bearer ...`) when calling authenticated tools. The bridge chooses `--url` first, then a nonempty `SHAPERS_MCP_URL`, then its default. Only override with a trusted endpoint. Redirects are refused.

**Compatibility** — To keep a client on its existing host, pin `SHAPERS_MCP_URL=https://mcp.shapers.si/mcp` in its private bridge environment and remove any conflicting `--url`. For direct HTTP clients, keep the existing server URL in client settings. The bridge override does not change manifests or paid HTTP requests.

## What Shapers verifies

Shapers retrieves candidates across **26 public record systems**—GitHub merged PRs and repositories, Hugging Face model cards, IETF RFCs/Internet-Drafts, ORCID/OpenAlex publications, USPTO granted patents, DoD SBIR/STTR awards, NASA NTRS & TechPort projects, US NRC ADAMS filings, SEC EDGAR Qualified Person (QP) mining consents, and national scientific report archives—explicitly separating individual authorship from project administration. See the [public-work verification guide](docs/public-work-verification.md), [source coverage ledger](https://shapers.si/coverage), and [Shapers vs. GitHub Search](https://shapers.si/guides/shapers-vs-github-search).

## Pay-per-call x402 (Base USDC)

Autonomous agents and CLI callers without an API key can pay per request in `USDC` on Base mainnet (`eip155:8453`) against `https://shapers.si/tools/*` (full machine-readable spec: [`shapers.si/x402/SKILL.md`](https://shapers.si/x402/SKILL.md)):

| Endpoint | Spot Price (Base USDC) | Scope |
| --- | --- | --- |
| `GET https://shapers.si/tools/listing` | Free (no auth) | Tool metadata and pricing |
| `GET https://shapers.si/tools/coverage` | Free (no auth) | Live source census and inclusion notes |
| `POST https://shapers.si/tools/get_profile` | `$0.10` | One candidate profile + recent public artifacts |
| `POST https://shapers.si/tools/find_similar_projects` | `$0.10` | Up to 5 adjacent open-source projects + contributors |
| `POST https://shapers.si/tools/find_candidates` | `$0.35` | 5 evidence-ranked candidates per page (`offset` paginated; empty pages uncharged) |

## Agent Skills

Install portable Shapers workflow skills (`shapers-shortlist` and `shapers-x402`) for Claude Code, Cursor, Codex, Windsurf, and compatible agents:

```bash
npx skills add Luca-Blight/shapers-mcp
```

## Inspect tools on Glama

You can browse tool definitions, check the TDQS quality score, and test the live endpoint in [Glama](https://glama.ai/mcp/connectors/si.shapers/shapers) or [MCP Inspector](https://glama.ai/mcp/inspector).

Try “Look up the builder torvalds and show me the public work that supports the profile.” Open a returned source to check what work it establishes.

[MCP documentation](https://shapers.si/docs/mcp) · [Source coverage](https://shapers.si/coverage) · [Shapers account](https://shapers.si/account) · Official MCP Registry: `si.shapers/shapers`
