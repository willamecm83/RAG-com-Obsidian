# Domain Docs

Como as skills de engenharia devem consumir a documentação de domínio deste repo ao explorar o código.

## Antes de explorar, leia estes

- **`GLOSSARY.md`** na raiz do repo (single-context)
- **`docs/adr/`**: leia os ADRs que tocam a área em que você vai trabalhar

Se algum desses arquivos não existir, **prossiga silenciosamente**. Não sinalize a ausência; não sugira criá-los de antemão. A skill `/domain-modeling` (acessada via `/grill-with-docs` e `/improve-codebase-architecture`) os cria de forma lazy quando termos ou decisões são efetivamente resolvidos.

## Estrutura de arquivos

Repo single-context (layout atual):

```
/
├── GLOSSARY.md
├── docs/
│   ├── adr/
│   │   ├── 0001-chroma-db-na-raiz-do-projeto.md
│   │   ├── 0002-credenciais-em-dotenv.md
│   │   ├── 0003-nota-como-documento-unico.md
│   │   └── 0004-filtro-similaridade-rigido.md
│   └── agents/
│       ├── domain.md
│       ├── issue-tracker.md
│       └── triage-labels.md
└── obsidianrag/   ← pacote principal (a criar)
```

## Use o vocabulário do glossário

Quando sua saída nomear um conceito de domínio (em título de issue, proposta de refactor, hipótese, nome de teste), use o termo conforme definido em `GLOSSARY.md`. Não derive para sinônimos que o glossário evita explicitamente.

Termos canônicos deste projeto: **Cofre**, **Nota Atual**, **Query de Busca**, **Banco Vetorial**, **Documento**, **Similaridade**, **Resultado Relevante**, **Injeção de Wikilinks**, **Memória Contextual**, **Arquivo de Memória**, **Configuração**.

## Sinalize conflitos com ADRs

Se sua saída contradisser um ADR existente, sinalize explicitamente em vez de sobrescrever silenciosamente:

> _Contradiz ADR-0004 (filtro de similaridade rígido), mas vale reabrir porque…_
