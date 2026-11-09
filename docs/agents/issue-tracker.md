# Issue tracker: GitHub

Issues e specs deste repo vivem como GitHub Issues. Use o `gh` CLI para todas as operações.

> **Nota:** o `gh` CLI ainda não está instalado nesta máquina. Instale com:
> ```bash
> sudo apt install gh   # Debian/Ubuntu
> gh auth login
> ```
> Até lá, crie issues manualmente em https://github.com/willamecm83/RAG-com-Obsidian/issues

## Repo

`willamecm83/RAG-com-Obsidian` — inferido via `git remote -v`.

## Conventions

- **Criar issue**: `gh issue create --title "..." --body "..."`. Use heredoc para corpos multi-linha.
- **Ler issue**: `gh issue view <número> --json number,title,body,labels,comments`
- **Listar issues**: `gh issue list --state open --json number,title,body,labels,comments --jq '[.[] | {number, title, body, labels: [.labels[].name], comments: [.comments[].body]}]'`
- **Sub-issue de um parent**: `gh issue create --parent <parent> ...` ou `gh issue edit <parent> --add-sub-issue <child>` (`gh` 2.94+). Em versões mais antigas: `gh api --method POST repos/willamecm83/RAG-com-Obsidian/issues/<parent>/sub_issues -F sub_issue_id=<child-db-id>`
- **Bloquear**: `gh issue create --blocked-by <n>,<n> ...` ou `gh issue edit <child> --add-blocked-by <blocker>` (`gh` 2.94+). Fallback: linha `Blocked by: #<n>` no topo do body.
- **Comentar**: `gh issue comment <número> --body "..."`
- **Labels**: `gh issue edit <número> --add-label "..."` / `--remove-label "..."`
- **Fechar**: `gh issue comment <número> --body "..."` + `gh issue close <número>`

Antes do primeiro `gh issue create` de uma sessão, confirme o repo alvo com `gh repo view --json nameWithOwner`.

## Pull requests as a triage surface

**PRs as a request surface: no.**

## When a skill says "publish to the issue tracker"

Crie um GitHub Issue.

## When a skill says "fetch the relevant ticket"

`gh issue view <número> --json number,title,body,labels,comments`

## Wayfinding operations

Usado por `/wayfinder`. O **map** é uma issue única com issues **filho** como tickets.

- **Map**: issue com label `wayfinder:map`. `gh issue create --label wayfinder:map`
- **Child ticket**: issue linkada ao map como GitHub sub-issue. Labels: `wayfinder:<tipo>` (`research`/`prototype`/`grilling`/`task`).
- **Frontier query**: listar os filhos abertos do map sem bloqueadores e sem assignee; primeiro na ordem do map vence.
- **Claim**: `gh issue edit <n> --add-assignee @me`
- **Resolve**: `gh issue comment <n> --body "<resposta>"` + `gh issue close <n>`
