# Shapers MCP

[![Shapers MCP connector](https://glama.ai/mcp/connectors/si.shapers/shapers/badges/score.svg)](https://glama.ai/mcp/connectors/si.shapers/shapers) [![PyPI version](https://img.shields.io/pypi/v/shapers-mcp)](https://pypi.org/project/shapers-mcp/)

Find engineers and scientists through public work. Ask for a shortlist with sources, look up a builder, or find related projects. [Check tool costs](https://shapers.si/pricing).

The remote endpoint is `https://mcp.shapers.si/mcp` and uses Streamable HTTP. Sign in when your client prompts you.

| Client | Connect |
| --- | --- |
| Claude Code | Run `claude mcp add --transport http shapers https://mcp.shapers.si/mcp`, then open `/mcp` to authenticate. |
| Codex | Run `codex mcp add shapers --url https://mcp.shapers.si/mcp`, then `codex mcp login shapers`. |
| VS Code | Run **MCP: Add Server**, select HTTP, enter the endpoint, and name it `shapers`. |
| Cursor | Copy the Shapers entry from [.mcp.json](.mcp.json) into your MCP settings. |
| Grok Build | The [.grok-plugin manifest](.grok-plugin/plugin.json) uses the same remote MCP configuration. |
| Gemini CLI | Run `gemini extensions install https://github.com/Luca-Blight/shapers-mcp`, enter your Shapers API key at the prompt, restart Gemini CLI, and run `gemini mcp list`. |

The Gemini CLI extension sends the key to the Shapers endpoint in the `X-API-Key` header. Keep it in your client’s private settings. OAuth clients discover the sign-in service from the MCP endpoint.

## Local stdio bridge (PyPI)

For MCP clients or registries that expect a local `stdio` command, install or run the `shapers-mcp` Python bridge (zero runtime dependencies, forwards JSON-RPC over Streamable HTTP to `https://mcp.shapers.si/mcp`):

```bash
uvx shapers-mcp
```

Or install with `pip`:

```bash
pip install shapers-mcp
shapers-mcp
```

Set `SHAPERS_API_KEY` (sent as `X-API-Key`) or `SHAPERS_ACCESS_TOKEN` (sent as `Authorization: Bearer ...`) when calling authenticated tools, and `SHAPERS_MCP_URL` to override the endpoint.

## Agent Skills

Install portable Shapers workflow skills (`shapers-shortlist` and `shapers-x402`) for Claude Code, Cursor, Codex, Windsurf, and compatible agents:

```bash
npx skills add Luca-Blight/shapers-mcp
```

## Inspect tools on Glama

You can browse tool definitions, check the TDQS quality score, and test the live endpoint in [Glama](https://glama.ai/mcp/connectors/si.shapers/shapers) or [MCP Inspector](https://glama.ai/mcp/inspector).

Try “Look up the builder torvalds and show me the public work that supports the profile.” Open a returned source to check what work it establishes.

[MCP documentation](https://shapers.si/docs/mcp) · [Source coverage](https://shapers.si/coverage) · [Shapers account](https://shapers.si/account) · Official MCP Registry: `si.shapers/shapers`
