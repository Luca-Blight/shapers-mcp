# Shapers MCP

[![Shapers MCP connector](https://glama.ai/mcp/connectors/si.shapers/shapers/badges/score.svg)](https://glama.ai/mcp/connectors/si.shapers/shapers) [![PyPI version](https://img.shields.io/pypi/v/shapers-mcp)](https://pypi.org/project/shapers-mcp/) [![npm version](https://img.shields.io/npm/v/shapers-mcp)](https://www.npmjs.com/package/shapers-mcp)

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-luca-blight-shapers-mcp-493c5fd4/badge.svg)](https://www.tensorblock.co/mcp/servers/github-luca-blight-shapers-mcp-493c5fd4)

Find engineers and scientists through public work. Ask for a shortlist with sources, look up a builder, or find related projects. [Check tool costs](https://shapers.si/pricing).

The remote endpoint is `https://mcp.shapers.si/mcp` and uses Streamable HTTP. Sign in when your client prompts you.

| Client | Connect |
| --- | --- |
| Claude Code | Run `claude mcp add --transport http shapers https://mcp.shapers.si/mcp`, then open `/mcp` to authenticate. |
| Codex / Agent Plugins | Run `codex mcp add shapers --url https://mcp.shapers.si/mcp` (and `codex mcp login shapers`), or load the root [plugin.json](plugin.json) manifest. |
| VS Code | Run **MCP: Add Server**, select HTTP, enter the endpoint, and name it `shapers`. |
| Cursor | Copy the Shapers entry from [.mcp.json](.mcp.json) into your MCP settings. |
| Grok Build | The [.grok-plugin manifest](.grok-plugin/plugin.json) uses the same remote MCP configuration. |
| Grok Web | Open `grok.com/connectors`, select **New Connector -> Custom**, and enter `https://mcp.shapers.si/mcp`. |
| Gemini CLI | Run `gemini extensions install https://github.com/Luca-Blight/shapers-mcp`, enter your Shapers API key at the prompt, restart Gemini CLI, and run `gemini mcp list`. |
| Perplexity | Add `https://mcp.shapers.si/mcp` as a **Custom Remote Connector** in Account or Project settings. |
| Mistral Le Chat | Go to **Connectors -> + Add Connector -> Custom MCP Connector** and enter `https://mcp.shapers.si/mcp`. |
| Amazon Q CLI | Run `uvx shapers-mcp` via `~/.aws/amazonq/mcp.json` (`q mcp add`). |
| Kiro Powers | Open the Kiro Powers panel, select **Add power from GitHub**, and enter `https://github.com/Luca-Blight/shapers-mcp`. |

The Gemini CLI extension sends the key to the Shapers endpoint in the `X-API-Key` header. Keep it in your client’s private settings. OAuth clients discover the sign-in service from the MCP endpoint.

## Local stdio bridge (npm & PyPI)

For MCP clients or registries that expect a local `stdio` command, run the zero-dependency `shapers-mcp` bridge via Node (`npx`) or Python (`uvx` / `pip`), forwarding JSON-RPC over Streamable HTTP to `https://mcp.shapers.si/mcp`:

```bash
npx -y shapers-mcp
```

Or with Python:

```bash
uvx shapers-mcp
# or: pip install shapers-mcp && shapers-mcp
```

Set `SHAPERS_API_KEY` (sent as `X-API-Key`) or `SHAPERS_ACCESS_TOKEN` (sent as `Authorization: Bearer ...`) when calling authenticated tools, and `SHAPERS_MCP_URL` to override the endpoint.

## What Shapers verifies

Shapers retrieves candidates across **26 public record systems**—GitHub merged PRs and repositories, Hugging Face model cards, IETF RFCs/Internet-Drafts, ORCID/OpenAlex publications, USPTO granted patents, DoD SBIR/STTR awards, NASA NTRS & TechPort projects, US NRC ADAMS filings, SEC EDGAR Qualified Person (QP) mining consents, and national scientific report archives—explicitly separating individual authorship from project administration. See the [public-work verification guide](docs/public-work-verification.md), [source coverage ledger](https://shapers.si/coverage), and [Shapers vs. GitHub Search](https://shapers.si/guides/shapers-vs-github-search).

## Pay-per-call x402 (Base USDC)

Autonomous agents and CLI callers without an API key can pay per request in `USDC` on Base mainnet (`eip155:8453`) against `https://mcp.shapers.si/tools/*` (full machine-readable spec: [`shapers.si/x402/SKILL.md`](https://shapers.si/x402/SKILL.md)):

| Endpoint | Spot Price (Base USDC) | Scope |
| --- | --- | --- |
| `GET https://mcp.shapers.si/tools/coverage` | Free (no auth) | Live source census and inclusion notes |
| `POST https://mcp.shapers.si/tools/get_profile` | `$0.10` | One candidate profile + recent public artifacts |
| `POST https://mcp.shapers.si/tools/find_similar_projects` | `$0.10` | Up to 5 adjacent open-source projects + contributors |
| `POST https://mcp.shapers.si/tools/find_candidates` | `$0.35` | 5 evidence-ranked candidates per page (`offset` paginated; empty pages uncharged) |

## Agent Skills

Install portable Shapers workflow skills (`shapers-shortlist` and `shapers-x402`) for Claude Code, Cursor, Codex, Windsurf, and compatible agents:

```bash
npx skills add Luca-Blight/shapers-mcp
```

## Inspect tools on Glama

You can browse tool definitions, check the TDQS quality score, and test the live endpoint in [Glama](https://glama.ai/mcp/connectors/si.shapers/shapers) or [MCP Inspector](https://glama.ai/mcp/inspector).

Try “Look up the builder torvalds and show me the public work that supports the profile.” Open a returned source to check what work it establishes.

[MCP documentation](https://shapers.si/docs/mcp) · [Source coverage](https://shapers.si/coverage) · [Shapers account](https://shapers.si/account) · Official MCP Registry: `si.shapers/shapers`
