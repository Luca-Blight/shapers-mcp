# Shapers for Dify

Find engineers and scientists through evidence of their public work. Use the
linked contributions to check what each person did before making a shortlist.

## Setup

Install this tool package in Dify. In **Integrations → Tools → Tool Plugin**,
open Shapers and add a [workspace API key](https://shapers.si/account) in
the secret credential field. The plugin needs outbound HTTPS to `shapers.si`.
It checks access by requesting the MCP tool catalog without running a search.

If you previously used the development OAuth plugin, add a new Shapers
credential and reconnect workflow nodes. For OAuth, use Dify's built-in MCP
connection with `https://shapers.si/mcp` and dynamic client registration.

## Use the tools

| Action | Input | Output |
| --- | --- | --- |
| Find Candidates | A role brief, job description or GitHub repository in `job_description`. Optional `limit` from 1 to 20. | Candidates with evidence of relevant work |
| Get Profile | An exact `handle` or identifier from a candidate result | A single profile and available evidence |
| Find Similar Projects | A GitHub `repo` such as `ros-navigation/navigation2`. Optional `limit` from 1 to 25. | Related projects and available contributor information |

For example, search for “Engineers who implemented ROS 2 path planning for
mobile robots” and review the linked changes. Use Get Profile for a selected
result. A new verified shortlist costs 15 [Shapers workspace credits](https://shapers.si/pricing).
Empty or cached candidate searches cost zero. A profile lookup costs 2 credits
and a similar-project search costs 3. Check usage before retrying after a timeout.

See the [connection guide](https://shapers.si/docs/mcp) or email
[support@shapers.si](mailto:support@shapers.si). This development build still
needs testing inside a Dify workspace.

## Source and local checks

The [Shapers MCP repository](https://github.com/Luca-Blight/shapers-mcp)
contains the plugin in `integrations/dify/shapers` and its tests in
`integrations/dify/tests`. During review, use the `feat/dify-shapers` branch.
From the plugin directory, use Python 3.12, uv and the Dify CLI.

```sh
uv sync --frozen
uv run --frozen python -B -m unittest discover -s ../tests
cd ..
dify plugin package ./shapers
```

The tests load all three tools through the Dify SDK and simulate Shapers
responses. They require no workspace key. The CLI exports dependencies from
the lockfile during packaging.
