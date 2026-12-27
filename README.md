# JARVIS Core

Assistente pessoal modular em desenvolvimento. O objetivo desta primeira etapa é criar uma base local, testável e segura, sem fingir que já existe uma IA conectada.

## Estado atual — v0.1.1

Inclui núcleo Python, memória explícita SQLite, interface de terminal, API HTTP local baseada na biblioteca padrão do Python, contrato para provedores de IA, provedor simulado e testes automatizados.

**Ainda não inclui:** modelo de linguagem real, voz, palavra de ativação, notificações, tarefas em segundo plano, controle de dispositivos ou autonomia para executar ações externas.

## Requisitos

- Python 3.11 ou superior.
- Nenhuma dependência externa para executar o núcleo ou a API HTTP.
- `pytest` é usado apenas para desenvolvimento e testes.

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Inicie a conversa no terminal:

```bash
jarvis chat
# ou: python -m jarvis.cli chat
```

Comandos disponíveis dentro do chat:

- `/help` — mostra os comandos.
- `/remember chave=valor` — salva uma lembrança explicitamente.
- `/recall termo` — procura lembranças; sem termo, lista as recentes.
- `/forget chave` — apaga uma lembrança pela chave.
- `/exit` — encerra a conversa.

Inicie a API local:

```bash
jarvis serve
# ou: python -m jarvis.cli serve
```

Por padrão, a API fica em `http://127.0.0.1:8000`. Esta versão não oferece a página automática `/docs`; os endpoints são:

| Método | Rota | Função |
|---|---|---|
| `GET` | `/health` | Estado do serviço; não exige chave |
| `POST` | `/chat` | Envia uma mensagem ao núcleo |
| `GET` | `/memories` | Lista lembranças recentes |
| `POST` | `/memories` | Salva uma lembrança |
| `DELETE` | `/memories/{key}` | Apaga uma lembrança |

Os endpoints aceitam e retornam JSON. Os pedidos de escrita e conversa exigem o cabeçalho `X-API-Key` quando `JARVIS_API_KEY` estiver configurada.

## Configuração

As configurações são lidas de variáveis de ambiente. O projeto não carrega `.env` automaticamente nesta versão; `.env.example` serve como modelo.

| Variável | Padrão | Função |
|---|---|---|
| `JARVIS_DB_PATH` | `data/jarvis.db` | Caminho do banco SQLite |
| `JARVIS_HOST` | `127.0.0.1` | Endereço local da API |
| `JARVIS_PORT` | `8000` | Porta HTTP |
| `JARVIS_API_KEY` | vazio | Quando definida, exige `X-API-Key` nos endpoints, exceto `/health` |

## Estrutura

```text
src/jarvis/
  api.py          API HTTP WSGI usando a biblioteca padrão
  cli.py          interface de terminal e inicialização
  config.py       configurações por ambiente
  core.py         orquestração da conversa e comandos
  memory.py       memória persistente SQLite
  personality.py  princípios de comportamento
  provider.py     contrato de provedor e modo simulado
tests/            testes automatizados
docs/             arquitetura e roadmap
```

## Princípios de desenvolvimento

1. **Modularidade:** memória, inteligência, interface e ferramentas ficam separadas.
2. **Provedor substituível:** o núcleo não depende de uma empresa específica de IA.
3. **Memória controlada:** a v0.1 só grava informações quando o usuário pede; pesquisas futuras terão base separada e gravação mediante aprovação.
4. **Autonomia gradual:** ações externas só entram após permissões, logs e testes.
5. **Segurança por padrão:** API em localhost; sem execução arbitrária de comandos; sem segredos no Git.
6. **Compatibilidade:** o núcleo inicial evita dependências nativas externas para facilitar a execução em Android/Termux.

## Segurança e privacidade

O servidor HTTP desta versão usa `wsgiref`, adequado ao protótipo local, não a uma implantação pública de produção. Mantenha a API em `127.0.0.1`; não a exponha diretamente à internet. O banco SQLite guarda texto sem criptografia nesta versão. Não salve senhas, tokens, dados bancários ou informações altamente sensíveis. Para acesso por outros dispositivos no futuro, primeiro será necessário implementar autenticação forte, HTTPS e regras de rede.

O repositório deve permanecer sem chaves de API e outros segredos. Configure credenciais apenas no ambiente de execução.

## Documentação

- [Arquitetura](docs/ARCHITECTURE.md)
- [Arquitetura da memória inteligente (proposta)](docs/MEMORY_ARCHITECTURE.md)
- [Arquitetura de pesquisa e base de conhecimento (proposta)](docs/RESEARCH_ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Histórico de mudanças](CHANGELOG.md)

Este é um protótipo experimental. O roadmap descreve intenções, não funcionalidades já implementadas.
