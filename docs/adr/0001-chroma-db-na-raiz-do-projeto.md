# chroma_db reside na raiz do projeto, não do cofre

O banco vetorial ChromaDB (`chroma_db/`) é armazenado na raiz do projeto Python, não dentro do cofre do Obsidian. O cofre é configurado em runtime e pode estar em qualquer caminho absoluto no sistema do usuário; embutir dados de aplicação dentro dele introduziria poluição que o Obsidian indexaria. A raiz do projeto é o local canônico para artefatos de runtime da aplicação.
