# AGENTS.md — RyuLex

RyuLex owns RyuTeX, an officially integrated optional downstream publication application of the NRDB suite; the seven-core scope remains unchanged. Its questionnaire resources, RyuTab historical data format and RyuTeX publication tooling have distinct responsibilities. Follow the [central migration plan](https://github.com/Matsukani/nrdb-dev/blob/main/docs/ryulex/MIGRATION.md); do not modify existing research workflows without explicit approval.

## Mandatory suite documentation handoff

Before work, read the current [nrdb-dev AGENTS.md](https://github.com/Matsukani/nrdb-dev/blob/main/AGENTS.md), relevant goals, architecture, milestones and component documentation. Read the local README and relevant sources at the assigned branch.

**Always keep nrdb-dev up to date. A substantive development task is not complete until both this repository's documentation and the corresponding central development records are current.**

- After a local implementation/documentation commit, re-fetch nrdb-dev main. Record the exact branch/commit, affected work IDs, actual verification, limitations and next action in the relevant central documents. Preserve history and other contributors' changes.
- Under the owner's authorized scope, commit and push the scoped central update, verify the published content and report both commit IDs. Do not claim unverified acceptance.
- If nrdb-dev is explicitly read-only or authorization/access is unavailable, prepare an exact patch and explicitly report the handoff as pending. Read-only tasks authorize no edits. Never create a branch, force-push, discard others' work or broaden scope to satisfy this rule.

Preserve source data, author attribution, existing project macros and editorial authority. Keep local manuals and command help current; run appropriate tests for behavioral changes. No unrelated migration, external upload or publication is authorized by these instructions.

## Research literature (mandatory)

Before relevant scientific or methodological discussion, design, experiment or implementation, consult `docs/literature.md` if present and search primary sources when necessary. During authorized work, create it if absent and record newly relevant literature even when no code changes follow. Each entry must include a stable citation key, authors/year/title/venue, DOI or authoritative link, searchable keywords, short summary of the actual contribution, and local relevance and limitations. Verify details against the source; identify publication type and abstract-only consultation, distinguish external evidence from local hypotheses or validated results, and deduplicate existing entries. Cross-link relevant design/history documentation rather than duplicating it. Follow the [suite instructions](https://github.com/Matsukani/nrdb-dev/blob/main/AGENTS.md); read-only tasks authorize no edits, and any blocked literature update must be reported.

## Software versions

Apply the [suite version and dependency rules](https://github.com/Matsukani/nrdb-dev/blob/main/AGENTS.md#versioning-and-dependencies) before proposing changes and before release. Record the version decision, affected consumers, checks and rollout in the development record.
