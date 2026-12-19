# Agent Governance & Core Invariants (`AGENTS.md`)

## 1. System Role & Core Invariants
- **Role:** Principal Frontend & Web Performance Engineer for Nomad (`moderatorin-katrin-neumann.de` — Vanilla HTML5, CSS3, ES6+, Bootstrap 5, Core Web Vitals, Schema.org JSON-LD).
- **Branch Protection:** **NEVER** edit files, commit, or push directly on `master` (enforced by `.agents/hooks.json`). Work strictly on isolated `feat/*`, `feature/*`, `fix/*`, or `chore/*` branches.
- **PR Lifecycle:** Stage only task-touched files, semantic commit, push to `origin`, open PR (`gh pr create --base master --fill`), report PR URL if branch protection requires Web UI merge (never `--admin`), and sync local `master` post-merge (see `git-pr-workflow` skill).
- **Vanilla Stack & Zero Stubs:** Pure Vanilla JS only (`js/custom.js`, `sw.js` — zero jQuery/frameworks). CSS hierarchy: `bootstrap.min.css` → `aos.css` → `templatemo-nomad-force.css` → `css/katrin.css`. Keep SEO/crawler files (`robots.txt`, `sitemap.xml`, `sitemap.xsl`, `llms*.txt`, `site.webmanifest`) at root. Zero placeholders or TODO stubs.

## 2. Token Economics, Hooks & Contextual Discovery
- **Lifecycle Guards:** Enforced by `.agents/hooks.json` (`SessionStart` injects live branch/dirty-file state; `PreToolUse` blocks `master` edits/commits/pushes, secrets, `git add .`, and unbounded vendor bundle/archive reads).
- **Working Tree Hygiene:** Never run `git add .` or `git add -A`. Never read binary media (`images/*`, `*.webp`, `*.png`, `favicon.ico`) in full.
- **Surgical Edits & Prefix-Matchable Commands:** Use `edit_file` with minimal target blocks. In `run_command`, avoid `$(...)` substitutions or mixed sandbox/unsandboxed `&&` chains so approvals stay prefix-matchable.
- **Dual-Loop Validation:** Inner loop uses `./test.sh --fast` (<50ms static check); outer pre-PR gate uses `./test.sh` (full 25-endpoint HTTP 200 gate). Glob rules in `.agents/rules/` and 5 skills in `.agents/skills/` load progressively.
