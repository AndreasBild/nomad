---
name: optimize-context
description: >-
  Use this skill when auditing context budgets, eliminating rule bloat, verifying glob triggers
  and .agents/hooks.json guardrails, running /learn improvements, or aligning with Antigravity Orchestrator.
---

# Optimize Context Skill

## 1. Context Budget & Hygiene Audit
1. **Root Kernel Budget:** Keep `AGENTS.md` strictly **<= 35 lines** (~400 tokens) with universal invariants only — zero duplicated skill router tables.
2. **Glob-Triggered Rules (`.agents/rules/*.md`):** Every rule requires YAML frontmatter (`trigger: glob`, `globs`, `description`) so domain rules (`code-quality-and-a11y.md`, `seo-and-performance.md`) load only when matching files are touched.
3. **Progressive Skills (`.agents/skills/*/SKILL.md`):** Keep 5 distinct, non-overlapping skills with concise third-person `description` fields.
4. **Deterministic Hooks (`.agents/hooks.json`):**
   - `SessionStart` (`./scripts/session-start.sh`): Live git branch and dirty-file summary once per session.
   - `PreToolUse` (`./scripts/pre-tool-guard.sh`): Blocks `master` edits/commits/pushes, secret read/write/staging, `git add .`, and unbounded vendor bundle/archive reads.
5. **Ignore Parity:** Keep `.geminiignore` aligned with `.gitignore` (excluding binaries, minified vendor bundles, and secrets).

## 2. Recursive Self-Improvement (`/learn`) & Execution Patterns
- Route 1-line absolute invariants to `AGENTS.md`, domain contracts to `.agents/rules/`, procedures to `.agents/skills/`, and hard blocks to `.agents/hooks.json`.
- Use Antigravity **Orchestrator** (plan/execute split across Gemini 4 Neon/Carbon & Hydrogen) for multi-step features, `invoke_subagent` for heavy audits, and `.agents/skills.json` `inherits` for cross-project skill sharing.
