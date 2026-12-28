---
name: shapers-x402
description: Discover and verify engineers and scientists from public work (GitHub PRs, ORCID/OpenAlex papers, patents, SBIR/STTR) over stateless Base USDC x402 endpoints — no API key or subscription required.
---

# Shapers x402 Talent & Provenance Skill

Call Shapers' paid HTTP tools directly with Base mainnet (`eip155:8453`) USDC (`0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`) via x402 v2. Each paid endpoint returns a standard `HTTP 402` challenge (`PAYMENT-REQUIRED` header + JSON body) before executing, and settles only after returning a non-empty result.

- **Payee (`payTo`):** `0xE3D9241cac33977c00A7D4B56b77764834A484f4` (`USD Coin`, EIP-3009)
- **MCP connection** (separate authentication) — `https://shapers.si/mcp` (Streamable HTTP)
- **Free discovery endpoints:**
  - `https://shapers.si/tools/listing`
  - `https://shapers.si/tools/coverage` (free measured source-coverage JSON snapshot)
  - `https://shapers.si/.well-known/x402`
  - `https://shapers.si/mcp/x402/listing`
  - `https://shapers.si/openapi.json`

## Paid Base Mainnet Endpoints

| Endpoint | Price (Base USDC) | Input JSON Example | What It Returns |
|---|---:|---|---|
| `POST https://shapers.si/tools/get_profile` | **$0.10 USDC** | `{"handle": "karpathy"}` | Verified public-work profile (GitHub PRs, ORCID iDs, papers, patents) |
| `POST https://shapers.si/tools/find_similar_projects` | **$0.10 USDC** | `{"repo": "karpathy/llm.c", "limit": 5}` | Up to 5 adjacent repositories and active contributor pools |
| `POST https://shapers.si/tools/find_candidates` | **$0.35 USDC** | `{"input": "Senior Rust engineer working on distributed consensus", "limit": 5, "offset": 0}` | Ranked page of up to 5 engineers & scientists with source links (`has_more`, `next_offset`) |

## Recommended Workflow

1. **Check coverage & discovery (free):** Fetch `GET https://shapers.si/tools/coverage` to inspect measured source coverage and caveats, or `https://shapers.si/mcp/x402/listing` to confirm current pricing and schemas. For single-person verification, start with `get_profile` ($0.10 USDC).
2. **Source from a role brief or seed repo:**
   - Call `POST https://shapers.si/tools/find_candidates` ($0.35 USDC / page of 5) with the role criteria to retrieve ranked builders and primary-source artifact links. Pass `"offset": 5` (then `10`, `15`, ...) to page through additional matches.
   - Or call `POST https://shapers.si/tools/find_similar_projects` ($0.10 USDC) with `owner/repo` to expand up to 5 adjacent repositories from a reference open-source project.
3. **Deep-verify candidates:** Call `POST https://shapers.si/tools/get_profile` ($0.10 USDC) with a GitHub login, ORCID iD, or unlocked candidate ID from `find_candidates` to inspect recent attributed public work. Do not invent a GitHub handle for research or deep-tech candidates.
4. **Deliver the brief & team handoff:** Cite exact artifact URLs and credit boundaries. For current plan details, refer to `https://shapers.si/pricing`.

## Guardrails

- Before payment, verify the unpaid 402 challenge matches the exact requested URL, Base network, USDC asset, payee and amount above. Stop on a redirect or mismatch. Never replay a payment on a different host.
- Never invent individual authorship, employer status, or hiring availability beyond what the linked primary source proves.
- Keep `x402` identity lookups separate across sources unless an explicit link exists in the returned evidence.
- Check wallet spend limits before paging through `find_candidates` ($0.35/page).
