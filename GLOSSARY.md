# ObsidianRAG

Aplicação desktop Python que integra RAG local, gestão de banco vetorial e busca por memória contextual para cofres do Obsidian.

## Language

**Cofre (Vault)**:
O diretório raiz configurado pelo usuário que contém todas as notas `.md` do Obsidian. É o escopo de indexação do sistema.
_Avoid_: pasta, diretório de notas, projeto Obsidian

**Nota Atual (Current Note)**:
O arquivo `.md` que o usuário está ativamente editando no Obsidian. Fornecida via caminho absoluto na tela Home; não persiste entre sessões.
_Avoid_: nota aberta, nota ativa, arquivo atual

**Query de Busca (Search Query)**:
Fragmento de texto derivado da Nota Atual — título + primeiros 5000 caracteres — usado como entrada para a busca semântica no ChromaDB.
_Avoid_: consulta, input de busca

**Banco Vetorial (Vector Database)**:
Instância persistida do ChromaDB armazenada no diretório `chroma_db/` na raiz do projeto. Indexa todas as notas `.md` do Cofre ativo em uma única coleção.
_Avoid_: banco de dados, índice, store

**Documento (Document)**:
Representação de uma nota `.md` no Banco Vetorial. O ID do documento é o caminho absoluto do arquivo. O conteúdo é o texto bruto integral da nota.
_Avoid_: registro, entrada, item

**Similaridade (Similarity)**:
Score de similaridade de cosseno entre a Query de Busca e um Documento, normalizado para o intervalo [0, 1]. Apenas documentos com similaridade em [0.85, 0.99) são exibidos como resultados.
_Avoid_: score, distância, relevância

**Resultado Relevante (Relevant Result)**:
Documento cujo score de Similaridade está no intervalo [0.85, 0.99). O limite superior 0.99 exclui a Nota Atual (que retornaria ~1.0). Máximo de 5 resultados por busca.
_Avoid_: match, nota sugerida

**Injeção de Wikilinks (Wikilink Injection)**:
Ação de escrever no EOF da Nota Atual os wikilinks (`[[Nome da Nota]]`) das notas selecionadas no checklist, precedidos de `\n`.
_Avoid_: inserção, append, escrita de links

**Memória Contextual (Contextual Memory)**:
Entrada de texto no formato `[[nome da nota]] descrição contextual` que associa um wikilink a uma descrição semântica, persiste em JSON individual dentro de `.memorySearch/` no Cofre.
_Avoid_: anotação, tag, metadata

**Arquivo de Memória (Memory File)**:
Arquivo JSON nomeado como `<nome-base-da-nota>.json` dentro de `.memorySearch/`. Schema: `{"memories": [{"timestamp": "ISO8601", "context": "..."}]}`. Entradas são acumuladas (append), nunca sobrescritas.
_Avoid_: registro de memória, cache, histórico

**Configuração (Config)**:
Arquivo `.env` na raiz do projeto carregado via `python-dotenv`. Contém `API_KEY` e `MODEL`. O caminho do Cofre também é persistido em `config.json` na raiz.
_Avoid_: settings, preferências, variáveis de ambiente
