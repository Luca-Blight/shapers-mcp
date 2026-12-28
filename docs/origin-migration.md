# Moving the bridge to shapers.si

The target is `https://shapers.si/mcp`. Treat merging to the default branch as a client rollout. Git-based installs and skill crawlers can consume the new files before a package release. Keep this change off the default branch until the checks below pass.

## Before merging

1. Run the offline tests and inspect the packages on the candidate commit. Use Python 3.12 with the build frontend installed and Node 22.

   ```sh
   python -m unittest discover -s tests -v
   npm test
   npm pack --dry-run
   python -m build
   git grep -niF 'mcp.shapers.si'
   ```

   Only the compatibility pin, rollback instructions, this audit command and test fixtures should still name the old host. Check the installed npm executable and Python entry point in separate clean environments. Both should print the intended version and show the apex URL in `--help`. Test the API key privately with a read-only MCP handshake and `tools/list`. Keep secrets out of logs.

2. Run `python scripts/check_origin.py` from the checkout. Record the commit, UTC time and result. Any redirect, unexpected status, missing field or mismatched resource blocks release. The script uses no credentials or payments. It checks direct OpenAPI, x402 discovery, MCP and agent cards, the initialize challenge and protected resource, both listings, coverage and all three unpaid POST challenges. Expected Base USDC amounts are 0.35 for a candidate page and 0.10 each for similar projects and profiles.

3. Verify a **fresh OAuth sign-in** in an isolated client configured for the apex. Check that the advertised issuer supports discovery, consent completes, authenticated initialize and `tools/list` succeed, and the session survives reconnect. A public 401 alone cannot verify this. Keep existing connections intact and verify a pinned client still works on the compatibility host. Never transfer tokens or session IDs across origins.

4. Check the actual resolved server in Gemini, Cursor, Grok and the root plugin. Preserve Gemini's private API-key setting. Check the two installed skills and the public MCP docs. Recheck the distribution checklist and standing holds with the owner before any rollout.

## Package and listing decisions

- Confirm which repository owns the npm release. The main Shapers repository also contains a bridge under `tools/shapers-mcp-npm` with the same package name. Use one publishing source. Verify registry versions and choose unused versions separately for npm and PyPI. Keep package metadata, runtime versions and release tags consistent. MCP Registry versions and plugin versions have independent release histories.
- The workflows in this revision require the exact checked-out commit in the GitHub Actions repository variable `SHAPERS_NPM_RELEASE_SHA` or `SHAPERS_PYPI_RELEASE_SHA`, respectively. Leave both unset during preparation. Only a separately approved release should set the corresponding variable after the checks above. Clear it after the attempt. Both workflows rerun the tests and public checks. Old workflow revisions and direct registry uploads lack these safeguards.
- The existing triggers include `npm-v*` tags, published GitHub releases for PyPI and manual dispatch. Keep triggers idle during review. Verify a released artifact independently before promoting it.
- Package approval does not authorize directory changes. Preserve existing registry records, pending submissions and pinned commits. After separate approval, verify each listing's actual provider URL, version and pricing individually. A result mentioning Shapers or advertising the right price on another host is insufficient.

## Rollback and compatibility

Stop rollout on any failure. Restore the prior known-good package or Git revision and pin the bridge explicitly with `SHAPERS_MCP_URL=https://mcp.shapers.si/mcp` (remove conflicting `--url`). Direct HTTP clients need their previous URL restored in their own settings. Restart and reauthenticate on the selected origin. Retest initialize and `tools/list`. Never automatically fail over or resend signed x402 payments.

Retain the alias and DNS until clients and directories have migrated and traffic measurements confirm zero remaining use. Host retirement is a separate infrastructure decision.
