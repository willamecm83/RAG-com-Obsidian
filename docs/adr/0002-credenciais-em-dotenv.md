# Credenciais de API armazenadas em .env via python-dotenv

As credenciais de API (`API_KEY`, `MODEL`) são persistidas em um arquivo `.env` na raiz do projeto carregado via `python-dotenv`. Alternativas consideradas: `config.json` (mais simples, mas sem convenção de exclusão de secrets) e keychain do OS (mais seguro, mas adiciona dependência nativa por plataforma). O `.env` é o padrão da indústria para segredos em projetos Python, tem ecossistema maduro, e o risco de vazar para o git é mitigado com `.gitignore`. O caminho do cofre, por não ser um segredo, persiste em `config.json` separado.
