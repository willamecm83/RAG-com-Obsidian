# ObsidianRAG

Aplicação desktop Python que integra RAG local, gestão de banco vetorial e busca por memória contextual para cofres do Obsidian.

## Pré-requisitos

- Python 3.12+
- `tkinter` instalado no sistema (`python3-tk` no Debian/Ubuntu)

```bash
sudo apt install python3-tk
```

## Instalação

```bash
# Clone o repositório
git clone https://github.com/willamecm83/RAG-com-Obsidian.git
cd RAG-com-Obsidian

# Crie e ative o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# Instale as dependências
pip install -r requirements.txt

# Configure as credenciais
cp .env.example .env
# Edite .env e preencha API_KEY e MODEL
```

> ℹ️ **Modelo de Embeddings**: Na primeira execução da geração de embeddings (ou ao rodar os testes de embeddings), a biblioteca `sentence-transformers` fará automaticamente o download do modelo `all-MiniLM-L6-v2` (~90 MB) para o cache local.

## Execução

```bash
python main.py
```

A janela abrirá em modo escuro. Use a sidebar para navegar entre as telas:

| Botão | Tela |
|-------|------|
| 🏠 | Home |
| 🗄️ | Banco Vetorial |
| 🗄️⚙️ | Configurações do Banco Vetorial |
| ⚙️ | Configurações (API Key e Modelo) |

## Testes

```bash
pytest
```

## Configuração

- **API Key** e **Modelo**: salvos em `.env` via tela ⚙️ Configurações.
- **Caminho do Cofre** (`vault_path`): salvo em `config.json` na raiz.

> ⚠️ `.env` e `config.json` estão no `.gitignore` e nunca são versionados.
