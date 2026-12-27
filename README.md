# JARVIS Core

Assistente pessoal modular em desenvolvimento. O projeto está avançando por etapas testáveis, com execução leve no Android/Termux como requisito.

## Estado atual — v0.2.0

Inclui núcleo Python, memória pessoal estruturada em SQLite, migração automática da tabela antiga, interface de terminal, API HTTP local baseada na biblioteca padrão do Python, contrato para provedores de IA, provedor simulado e testes automatizados.

**Ainda não inclui:** modelo de linguagem real, pesquisa na internet, base de conhecimento externo, voz, palavra de ativação, notificações, tarefas em segundo plano, controle de dispositivos ou autonomia para executar ações externas.

## Requisitos

- Python 3.11 ou superior.
- Nenhuma dependência externa para executar o núcleo ou a API HTTP.
- \`pytest\` é usado apenas para desenvolvimento e testes.

## Instalação

\`\`\`bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
\`\`\`

Inicie a conversa no terminal:

\`\`\`bash
jarvis chat
# ou: python -m jarvis.cli chat
\`\`\`

## Comandos de memória

Todos os comandos abaixo são executados dentro do chat.

| Comando | Função |
|---|---|
| \`/help\` | Mostra os comandos disponíveis |
| \`/remember chave=valor\` | Salva uma lembrança explicitamente |
| \`/remember --kind preference --importance 5 chave=valor\` | Salva com categoria e importância |
| \`/remember --expires-at 2027-01-01T00:00:00+00:00 chave=valor\` | Salva com validade opcional |
| \`/recall termo\` | Procura lembranças ativas por palavras |
| \`/recall --kind project termo\` | Filtra a busca por categoria |
| \`/memories\` | Lista lembranças ativas e válidas |
| \`/memories --all\` | Inclui arquivadas e expiradas na listagem |
| \`/edit chave=novo valor\` | Corrige o conteúdo de uma lembrança |
| \`/archive chave\` | Arquiva sem apagar; deixa de entrar no contexto |
| \`/restore chave\` | Reativa uma lembrança arquivada |
| \`/forget chave\` | Apaga permanentemente uma lembrança |
| \`/export caminho.json\` | Exporta um backup JSON sem sobrescrever arquivos existentes |
| \`/exit\` | Encerra o chat |

Categorias aceitas: \`fact\`, \`preference\`, \`project\`, \`episode\`, \`procedure\` e \`note\`. A importância vai de 1 a 5. Lembranças antigas são migradas como \`note\`, origem \`legacy\` e importância 3; nenhuma categoria é adivinhada.

As datas de validade devem ser timestamps ISO 8601 com fuso horário. Lembranças arquivadas ou expiradas não são usadas na recuperação normal. A exportação inclui registros ativos, arquivados e expirados.

**Memória controlada:** a gravação continua explícita. A v0.2.0 não salva automaticamente mensagens nem sugestões de IA.

## API local

Inicie o servidor:

\`\`\`bash
jarvis serve
# ou: python -m jarvis.cli serve
\`\`\`

Por padrão, a API fica em \`http://127.0.0.1:8000\`. Esta versão não oferece a página automática \`/docs\`; os endpoints são:

| Método | Rota | Função |
|---|---|---|
| \`GET\` | \`/health\` | Estado do serviço; não exige chave |
| \`POST\` | \`/chat\` | Envia uma mensagem ao núcleo |
| \`GET\` | \`/memories\` | Lista; aceita \`q\`, \`kind\`, \`limit\`, \`include_archived\` e \`include_expired\` |
| \`POST\` | \`/memories\` | Salva com \`key\`, \`value\` e metadados opcionais |
| \`GET\` | \`/memories/{key}\` | Consulta uma lembrança |
| \`PATCH\` | \`/memories/{key}\` | Corrige conteúdo ou metadados |
| \`DELETE\` | \`/memories/{key}\` | Apaga permanentemente |
| \`GET\` | \`/memories/export\` | Exporta todas as lembranças e metadados em JSON |

Exemplo de filtro: \`GET /memories?q=JARVIS&kind=project&limit=10\`.

O \`PATCH\` aceita os campos \`value\`, \`kind\`, \`importance\`, \`status\` e \`expires_at\`. Para arquivar ou reativar, use \`status: "archived"\` ou \`status: "active"\`. Enviar \`expires_at: null\` remove a validade.

Os endpoints aceitam e retornam JSON. Quando \`JARVIS_API_KEY\` estiver configurada, todas as rotas exceto \`/health\` exigem o cabeçalho \`X-API-Key\`.

## Migração do banco antigo

Ao abrir um banco da v0.1.1, o JARVIS verifica as colunas existentes e acrescenta os novos metadados em uma migração SQLite transacional. O conteúdo das lembranças e os horários originais são preservados. Registros antigos recebem \`kind=note\`, \`source=legacy\`, \`importance=3\` e \`status=active\`.

A versão do esquema é registrada em \`PRAGMA user_version\`. Não é necessário apagar nem recriar \`data/jarvis.db\`.

## Configuração

As configurações são lidas de variáveis de ambiente. O projeto não carrega \`.env\` automaticamente nesta versão; \`.env.example\` serve como modelo.

| Variável | Padrão | Função |
|---|---|---|
| \`JARVIS_DB_PATH\` | \`data/jarvis.db\` | Caminho do banco SQLite |
| \`JARVIS_HOST\` | \`127.0.0.1\` | Endereço local da API |
| \`JARVIS_PORT\` | \`8000\` | Porta HTTP |
| \`JARVIS_API_KEY\` | vazio | Quando definida, exige \`X-API-Key\` em todas as rotas, exceto \`/health\` |

## Estrutura

\`\`\`text
src/jarvis/
  api.py          API HTTP WSGI usando a biblioteca padrão
  cli.py          interface de terminal e inicialização
  config.py       configurações por ambiente
  core.py         orquestração e comandos de memória
  memory.py       memória pessoal estruturada em SQLite
  personality.py  princípios de comportamento
  provider.py     contrato de provedor e modo simulado
tests/            testes automatizados
docs/             arquitetura, pesquisa e roadmap
\`\`\`

## Princípios de desenvolvimento

1. **Modularidade:** memória, inteligência, interface e ferramentas ficam separadas.
2. **Provedor substituível:** o núcleo não depende de uma empresa específica de IA.
3. **Memória controlada:** gravações explícitas; futuras sugestões exigirão aprovação.
4. **Conhecimento separado:** pesquisas na internet terão uma base própria, distinta das informações pessoais.
5. **Autonomia gradual:** ações externas só entram após permissões, logs e testes.
6. **Segurança por padrão:** API em localhost; sem execução arbitrária de comandos; sem segredos no Git.
7. **Compatibilidade:** o núcleo evita dependências nativas externas para facilitar a execução em Android/Termux.

## Segurança e privacidade

O servidor HTTP usa \`wsgiref\`, adequado ao protótipo local, não a uma implantação pública de produção. Mantenha a API em \`127.0.0.1\`; não a exponha diretamente à internet. O banco SQLite guarda texto sem criptografia nesta versão. Não salve senhas, tokens, dados bancários ou informações altamente sensíveis. Para acesso por outros dispositivos no futuro, primeiro será necessário implementar autenticação forte, HTTPS e regras de rede.

O repositório deve permanecer sem chaves de API e outros segredos. Configure credenciais apenas no ambiente de execução.

## Documentação

- [Arquitetura](docs/ARCHITECTURE.md)
- [Arquitetura da memória inteligente](docs/MEMORY_ARCHITECTURE.md)
- [Arquitetura de pesquisa e base de conhecimento (proposta)](docs/RESEARCH_ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Histórico de mudanças](CHANGELOG.md)

Este é um protótipo experimental. O roadmap descreve intenções, não funcionalidades já implementadas.
