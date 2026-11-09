# Filtro de similaridade rígido [0.85, 0.99) sem fallback

A busca semântica retorna apenas Documentos com similaridade de cosseno em [0.85, 0.99). Resultados abaixo de 0.85 são omitidos silenciosamente. Quando nenhum resultado passa no filtro, a UI exibe aviso explícito ("Aviso: notas com similaridade < 85% foram omitidas") em vez de relaxar o threshold. O limite superior 0.99 (em vez de 1.0) garante exclusão da Nota Atual mesmo sem comparação explícita de caminho — mas o ID do documento (caminho absoluto) é usado como segunda linha de defesa para garantir a exclusão.
