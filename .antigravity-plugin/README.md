# Shapers for Google Antigravity

Find engineers and scientists through public work. Shapers connects to [the remote MCP server](https://shapers.si/docs/mcp) at `https://shapers.si/mcp` and includes two optional workflows.

## Install

Extract the ZIP into a new folder and open that folder in your terminal. Review `mcp_config.json` and the skills, then run the following commands.

```sh
agy plugin validate . --strict
agy plugin install .
agy plugin list
```

In Antigravity, open `/plugin`, expand **shapers** under **Installed**, and choose **Sign in**. Use your Shapers account. If you already configured this MCP server manually, keep only one connection active.

Try asking “Which sources cover robotics?” or “Who maintains ROS 2 navigation packages? Link the package declarations.” Check the linked evidence for each contributor.

## Data and costs

MCP tool requests go to Shapers. Share only the inputs needed for the search. Review [privacy](https://shapers.si/privacy) and [plan limits](https://shapers.si/pricing) before searching.

- **shapers-shortlist** helps check public artifacts and distinguish authorship from maintenance.
- **shapers-x402** describes an optional, separate USDC payment flow on Base. Use it only after explicit approval for the requested payment. Never share a private key or recovery phrase.

Get help at [support@shapers.si](mailto:support@shapers.si).

## Build from source

In the [client repository](https://github.com/Luca-Blight/shapers-mcp), run `python3 scripts/package_antigravity.py` from the root to create the standalone ZIP in `dist/`. Validate that ZIP with `agy plugin validate <path-to-zip> --strict`. A direct install from a checkout also works. Validation of the full repository warns that the top-level `plugin.json` and `.mcp.json` belong to other clients. The standalone ZIP omits both and uses the native manifest as its own `plugin.json`.
