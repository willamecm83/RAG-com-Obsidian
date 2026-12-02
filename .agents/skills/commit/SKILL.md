---
name: commit
description: "Verify the current Git branch, create a feature branch from the active GitHub issue if on main, and commit changes using Conventional Commits."
disable-model-invocation: true
---

Before committing any changes, ensure you are not committing directly to `main`.

1. **Check the current branch:**
   Run `git branch --show-current`.

2. **Create a task branch if on `main`:**
   - If the current branch is `main` (or `master`):
     1. Identify the active task/issue. If a ticket number was referenced in the conversation (e.g., `#4`), fetch its title using `gh issue view <number> --json title -q .title`. Otherwise, list open issues with `gh issue list --state open --limit 5` and select the matching task (ask only if ambiguous).
     2. Generate a clean branch slug from the issue title:
        - Choose the appropriate prefix (`feat/`, `fix/`, `refactor/`, `docs/`, `chore/`).
        - Remove task prefixes like `T3:`, issue numbers, accents/diacritics, and special characters.
        - Summarize into 3 to 5 kebab-case words (e.g., `T3: VectorStore core com detecção de mudanças via SHA-256 #4` -> `feat/vectorstore-deteccao-mudanca-sha256`).
     3. Create and switch to the branch: `git switch -c <prefix>/<slug>`.
   - If already on a feature branch, stay on it.

3. **Stage and commit:**
   - Check `git status` and `git diff` to ensure no unstaged or unintended debug files are included.
   - Commit the changes following this strict standard:
     - Format: `<type>: <short description>` (or `<type>(<scope>): <short description>` if scope is necessary)
     - Types allowed: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `perf` (in English)
     - Write the description in Brazilian Portuguese (lowercase, no period at the end)
     - Include `Refs #<number>` in the commit footer if tied to an issue so `code-review` can trace the spec automatically
     - Example: `feat: configuração da aplicação env e main.py`