# Shapers for Dify privacy

Dify manages the workspace API key. The plugin sends the key in the
`X-API-Key` header over HTTPS to `shapers.si`. Credential validation requests
the MCP tool catalog. A tool call sends the supplied role or project text,
profile identifier or repository and any result limit to Shapers.

Shapers returns candidate, profile or project data to the calling Dify
workflow. Results may include personal information and contact details,
depending on the workspace key. Restrict access to workflow runs and outputs.
Review any downstream model, logging or storage configuration before use.

The plugin does not write results or keys to disk, log request bodies or
send requests to other services. Dify and Shapers process requests under their
own policies. See the [Shapers privacy policy](https://shapers.si/privacy)
and [terms](https://shapers.si/terms). Contact support@shapers.si for help.
