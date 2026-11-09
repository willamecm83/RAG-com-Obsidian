# Nota indexada como documento único (sem chunking)

Cada nota `.md` é indexada como um único vetor no ChromaDB, usando o texto bruto integral como conteúdo. Chunking foi considerado (melhor precisão em notas longas), mas a Query de Busca já é limitada a título + 5000 caracteres, e a maioria das notas de um cofre Obsidian pessoal é curta. Introduzir chunking aumenta a complexidade de deduplicação de resultados e de mapeamento chunk → arquivo. Para a v1, documento único é a escolha pragmática; chunking pode ser adicionado como ADR de migração.

## Detecção de mudanças via hash (adendo)

A operação de atualização do Banco Vetorial usa detecção de mudanças baseada em SHA-256: o hash do conteúdo de cada nota é calculado em memória e comparado com o hash registrado nos metadados do Documento no ChromaDB (`metadata["content_hash"]`). Notas sem mudança são ignoradas (sem geração de embeddings). Notas modificadas têm seu Documento deletado (`collection.delete`) antes do upsert com o novo hash, evitando dados obsoletos. "Chunk" neste contexto é sinônimo informal de "nota inteira" — não há divisão em sub-trechos.
