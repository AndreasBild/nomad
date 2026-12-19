---
name: git-pr-workflow
description: >-
  Use this skill when executing the 6-stage development lifecycle, branching, staging files selectively,
  committing changes, pushing to origin, opening a Pull Request via GitHub CLI, or syncing master after merge.
---

# Git & PR Workflow Skill

## 6-Stage Development Lifecycle

1. **Analysis & Context:** Inspect target sections (`#hero`, `#about`, `#moderation`, `#kontakt`), CSS cascade in `css/katrin.css`, or metadata using `grep` and bounded `read_file` slices.
2. **Architecture & Design:** Ensure pure Vanilla JS (`js/custom.js`, `sw.js`) and Bootstrap 5 + `css/katrin.css` overrides.
3. **Branch Isolation:** Never edit or commit on `master` (enforced by `.agents/hooks.json`). Create a branch from `master`:
   ```bash
   git checkout -b <feat|fix|chore>/<slug>
   ```
4. **Implementation & Inner Loop:** Apply surgical `edit_file` changes, update `sitemap.xml` `<lastmod>` if pages change, and validate continuously:
   ```bash
   ./test.sh --fast
   ```
5. **Quality Gate (Outer Loop):** Run the full test suite and verify 0 errors across all 25 HTTP endpoints:
   ```bash
   ./test.sh
   ```
6. **Selective Staging, Commit, PR & Sync:**
   ```bash
   git add <file1> <file2>
   git commit -m "<type>: <concise imperative summary>"
   git push -u origin <branch-name>
   gh pr create --base master --fill
   ```
   - If branch protection allows CLI merge, run `gh pr merge --squash --delete-branch`. If GitHub base branch policy prohibits CLI merge, **never** bypass with `--admin` — report the PR URL for Web UI merge.
   - Once merged, sync local `master` with separate prefix-matchable commands:
     ```bash
     git fetch origin master
     git checkout master
     git merge --ff-only origin/master
     git branch -d <branch-name>
     ```
