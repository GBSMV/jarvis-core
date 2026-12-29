# JARVIS Core

Assistente pessoal modular em desenvolvimento. O projeto está avançando por etapas testáveis, com execução leve no Android/Termux como requisito.

## Estado atual — v0.3.0 (em desenvolvimento)

Inclui núcleo Python, memória pessoal estruturada em SQLite, histórico persistente de conversas, CLI, API WSGI local e um adaptador HTTP configurável para provedores compatíveis com o formato Chat Completions. O modo simulado continua sendo o padrão; o adaptador remoto e o adaptador local llama.cpp só são ativados quando suas configurações são fornecidas explicitamente. A integração usa a biblioteca padrão do Python e não adiciona dependências de execução.

**Ainda não inclui:** pesquisa na internet, base de conhecimento externo, voz, palavra de ativação, notificações, tarefas em segundo plano, controle de dispositivos ou autonomia para executar ações externas.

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
| \`/history\` | Mostra as mensagens da conversa atual |
| \`/new-chat\` | Inicia uma nova conversa |
| \`/conversations\` | Lista conversas salvas |
| \`/use id\` | Retoma uma conversa pelo identificador |
| \`/exit\` | Encerra o chat |

Categorias aceitas: \`fact\`, \`preference\`, \`project\`, \`episode\`, \`procedure\` e \`note\`. A importância vai de 1 a 5. Lembranças antigas são migradas como \`note\`, origem \`legacy\` e importância 3; nenhuma categoria é adivinhada.

As datas de validade devem ser timestamps ISO 8601 com fuso horário. Lembranças arquivadas ou expiradas não são usadas na recuperação normal. A exportação inclui registros ativos, arquivados e expirados.

**Memória pessoal controlada:** mensagens do chat são guardadas como histórico em um banco separado; isso não as transforma em lembranças pessoais. A gravação de novas lembranças continua explícita e nenhuma sugestão da IA é salva automaticamente.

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
| \`POST\` | \`/chat\` | Envia uma mensagem; aceita e devolve `conversation_id` |
| \`GET\` | \`/conversations\` | Lista conversas salvas |
| \`GET\` | \`/conversations/{id}\` | Recupera as mensagens de uma conversa |
| \`DELETE\` | \`/conversations/{id}\` | Apaga uma conversa e seu histórico |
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

As configurações são lidas de variáveis de ambiente. O projeto não carrega .env automaticamente; .env.example serve como modelo. No Android/Termux, defina as variáveis no ambiente da sessão antes de iniciar o JARVIS. Nunca inclua uma chave real no repositório.

| Variável | Padrão | Função |
|---|---|---|
| JARVIS_DB_PATH | data/jarvis.db | Caminho do banco de memória pessoal |
| JARVIS_CONVERSATIONS_DB_PATH | data/conversations.db | Caminho separado do histórico de conversas |
| JARVIS_HOST | 127.0.0.1 | Loopback por padrão; IP privado RFC1918 do A30 exige chave forte |
| JARVIS_PORT | 8000 | Porta HTTP |
| JARVIS_API_KEY | vazio | Quando definida, exige X-API-Key em todas as rotas, exceto /health |
| JARVIS_AI_PROVIDER | mock | mock, openai-compatible ou llama.cpp (local-only) |
| JARVIS_AI_BASE_URL | vazio | URL-base do serviço compatível (HTTPS remoto; HTTP apenas em localhost) |
| JARVIS_AI_MODEL | vazio | Identificador do modelo |
| JARVIS_AI_API_KEY | vazio | Credencial do serviço; não salve no Git, banco ou logs |
| JARVIS_AI_TIMEOUT_SECONDS | 30 | Tempo limite por solicitação, de 5 a 180 segundos |
| JARVIS_AI_MAX_TOKENS | 700 | Limite de tokens de resposta enviado ao serviço, de 1 a 4000 |

O adaptador envia o limite de saída como `max_completion_tokens`, parâmetro atual da API Chat Completions. A seleção remota exige URL-base, modelo e chave. O limite de tokens controla o tamanho máximo solicitado para a resposta, mas não é um teto financeiro garantido. O serviço escolhido pode cobrar pelo uso e impor requisitos próprios de idade, região e conta. O plano ChatGPT não fornece automaticamente uma chave de API para o JARVIS. Revise termos, privacidade e custos com um responsável antes de ativar um serviço remoto. O modo mock funciona sem rede e permanece como padrão.

## Estrutura

\`\`\`text
src/jarvis/
  api.py          API HTTP WSGI usando a biblioteca padrão
  cli.py          interface de terminal e inicialização
  config.py       configurações por ambiente
  conversations.py histórico de conversa em SQLite
  core.py         orquestração e comandos de memória
  memory.py       memória pessoal estruturada em SQLite
  personality.py  princípios de comportamento
  provider.py     contrato, modo simulado e adaptador HTTP compatível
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

O servidor HTTP usa \`wsgiref\`, adequado ao protótipo local, não a uma implantação pública de produção. Mantenha a API em \`127.0.0.1\` quando não estiver usando o M54. O modo LAN aceita somente IP privado RFC1918 específico e exige chave forte; ele usa HTTP sem TLS e deve ser usado apenas em Wi-Fi doméstico confiável. Nunca exponha a API à internet. O banco SQLite guarda texto sem criptografia nesta versão. Não salve senhas, tokens, dados bancários ou informações altamente sensíveis. Para acesso por outros dispositivos no futuro, primeiro será necessário implementar autenticação forte, HTTPS e regras de rede.

O repositório deve permanecer sem chaves de API e outros segredos. Configure credenciais apenas no ambiente de execução.

## Documentação

- [Configuração e diagnóstico no Termux](docs/TERMUX_SETUP.md)
- [IA local no Galaxy A30 com llama.cpp](docs/LOCAL_AI_A30.md)
- [Arquitetura](docs/ARCHITECTURE.md)
- [Arquitetura da memória inteligente](docs/MEMORY_ARCHITECTURE.md)
- [Arquitetura de pesquisa e base de conhecimento (proposta)](docs/RESEARCH_ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Histórico de mudanças](CHANGELOG.md)

**Custos e credenciais:** o JARVIS não inclui uma chave de API nem herda o acesso do plano ChatGPT. O serviço remoto escolhido pode cobrar pelo uso e ter requisitos próprios de idade, região e conta. Revise esses termos e custos com um responsável antes de ativar qualquer provedor; nunca compartilhe uma chave aqui ou a comite no Git. O modo `mock` permanece gratuito e funciona sem rede.

O adaptador envia a mensagem atual, até cinco memórias recuperadas e, quando disponível, as últimas 12 mensagens completas da conversa (até 12.000 caracteres). O histórico fica em `data/conversations.db`, separado da memória pessoal em `data/jarvis.db`. Ele não expira automaticamente nesta versão; o usuário pode listar, consultar e apagar conversas pela API. No terminal, use `/history`, `/conversations`, `/new-chat` e `/use id`. O conteúdo dos bancos SQLite fica em texto simples; não armazene segredos ou informações altamente sensíveis. O limite de tokens controla a resposta, mas não representa um teto monetário garantido pelo provedor.

Este é um protótipo experimental. O roadmap descreve intenções, não funcionalidades já implementadas.
