# Verifying Engineers and Scientists by Primary-Source Public Work

Most technical recruiting tools search self-written profile blurbs and job titles. On specialist roles, a generic keyword like *"inference"*, *"photonics"*, *"ROS 2"*, or *"licensing"* returns managers, students, and tangential participants alongside actual practitioners.

**[Shapers](https://shapers.si)** (`https://mcp.shapers.si/mcp`) retrieves candidates directly from primary-source engineering, scientific, patent, and regulatory records—**26 public record systems** listed in the live [source coverage ledger](https://shapers.si/coverage) (`GET https://mcp.shapers.si/tools/coverage`).

## What Shapers Covers

| Domain | Public Record Systems |
|---|---|
| **Software, AI & Standards** | GitHub repositories & merged PR evidence, Hugging Face model cards, IETF Datatracker RFCs / Internet-Drafts (author, editor, chair), technical competitions |
| **Publications, Patents & Grants** | ORCID / OpenAlex publications (with CRediT role awareness), U.S. Patent and Trademark Office (USPTO) granted patents, U.S. SBIR / STTR awards |
| **Nuclear, Energy & Regulation** | U.S. NRC ADAMS regulatory filings, U.S. DOE OSTI technical reports, Japan Atomic Energy Agency (JAEA JOPSS) |
| **Space, Aerospace & Defense** | NASA Technical Reports Server (NTRS), NASA TechPort projects, German Aerospace Center (DLR eLib), National Research Council Canada (NRCAN/NPARC), U.S. Army Corps of Engineers ERDC |
| **Mining & Earth Science** | SEC EDGAR mining Qualified Person (QP) consents, U.S. Geological Survey (USGS), Natural Resources Canada GEOSCAN, French Geological Survey InfoTerre (BRGM), UK NERC NORA, SINTEF |
| **Industry, Transportation & Environment** | U.S. NIST, Fraunhofer Publica, U.S. DOT ROSA P, U.S. NOAA, U.S. Forest Service Treesearch |

Check live record counts, inclusion notes, and exclusions at any time without authentication:

```bash
curl -fsS https://mcp.shapers.si/tools/coverage
```

## Authorship vs. Association Boundaries

A name appearing near a project or document is not treated as blanket proof of individual contribution:

- **Code & Repositories:** `find_candidates` and `get_profile` separate authored commits and merged pull requests from casual issue/discussion participation.
- **NASA TechPort & Standards:** Individual leadership and technical roles (`principal investigator`, `co investigator`, RFC `author`/`editor`/`chair`) are separated from project administration roles (`project manager` stored for context, excluded from technical ranking).
- **Regulated Mining & Regulatory Filings:** An SEC EDGAR mining Qualified Person (QP) consent establishes a specific recorded regulatory role tied to an exact filing and report scope—not unrelated work across an entire issuer.
- **Zero-Overclaim Guarantee:** If coverage is missing or an underlying link is unavailable, Shapers reports explicit coverage status (`not_covered`) rather than fabricating names or credentials. Empty-result queries consume **0 credits** and trigger **no x402 settlement**.

## Guides & References

- [Full Source Coverage Ledger](https://shapers.si/coverage)
- [MCP Server & Auth Documentation](https://shapers.si/docs/mcp)
- [Shapers vs. GitHub Search](https://shapers.si/guides/shapers-vs-github-search)
- [Technical Talent Search Overview](https://shapers.si/guides/talent-search)
- [x402 Machine-Readable Skill (`SKILL.md`)](https://shapers.si/x402/SKILL.md)
