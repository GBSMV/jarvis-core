# Arquitetura do JARVIS Core

## Estado da implementação

A versão em desenvolvimento é a **v0.2.0**. O núcleo continua usando um provedor simulado: isso valida a arquitetura e o fluxo de dados, não a qualidade de uma IA conversacional.

## Fluxo principal

\`\`\`text
CLI / WSGI HTTP API
        |
        v
    JarvisCore  <------> Personality profile
        |
        +--------------> MemoryStore (structured SQLite)
        |
        v
    AIProvider protocol
        |
        v
    MockProvider (v0.2.0)
\`\`\`

## Módulos

- **core.py:** recebe mensagens, processa comandos de memória e coordena recuperação e provedor.
- **memory.py:** persiste lembranças pessoais estruturadas, executa migrações SQLite e oferece busca lexical, edição, arquivamento, exclusão e exportação.
- **provider.py:** define o contrato de um provedor de linguagem. O MockProvider deixa claro que não há LLM conectado.
- **api.py:** oferece endpoints HTTP com WSGI da biblioteca padrão, valida JSON, limita tamanho do corpo e protege rotas com chave opcional.
- **cli.py:** permite executar o núcleo no terminal e iniciar o servidor WSGI local.
- **config.py:** centraliza configurações ambientais.

## Decisões

### Memória explícita e controlada

O usuário decide o que entra e sai da memória. A v0.2.0 não grava automaticamente mensagens e não permite ao provedor escrever diretamente no SQLite. Categorias, importância, origem, estado e validade acompanham cada registro. Sugestões de memória feitas pela IA só poderão ser persistidas depois de uma etapa explícita de aprovação, ainda não implementada.

### Migração sem apagar os dados

O armazenamento identifica a versão pelo \`PRAGMA user_version\` e amplia a tabela antiga em uma migração SQLite. Registros da v0.1.1 preservam conteúdo e timestamps e recebem metadados conservadores (\`note\`, \`legacy\`, importância 3 e ativo). A migração é testada com um arquivo temporário criado no esquema antigo.

### Provedor independente

O núcleo depende de um protocolo interno, não de uma empresa específica. Uma integração futura poderá usar modelo na nuvem ou local sem reescrever memória e interface.

### API com biblioteca padrão

A implementação HTTP usa \`wsgiref\`, \`json\` e \`secrets\`, incluídos no Python. Isso evita compilar dependências nativas no Termux. O servidor padrão é voltado a desenvolvimento e uso local, não a hospedagem pública ou alta concorrência.

### Execução local

A API usa \`127.0.0.1\` por padrão. Não use \`0.0.0.0\` nem encaminhe portas para a internet nesta fase. A chave opcional \`JARVIS_API_KEY\` protege todas as rotas, exceto \`/health\`.

### Ações e autonomia

Nenhum comando recebido é executado no sistema operacional. Ferramentas futuras deverão ter permissões individuais, validação de argumentos, logs e confirmação humana.

## Próximas etapas: pesquisa online

A [RESEARCH_ARCHITECTURE.md](RESEARCH_ARCHITECTURE.md) descreve pesquisa sob demanda e uma base de conhecimento externa ligada a fontes. Essa base deverá permanecer separada da memória pessoal. A pesquisa ainda não foi implementada: não existe crawler, adaptador de busca nem armazenamento de conhecimento externo.

## Limitações atuais

- O provedor é simulado e não gera respostas inteligentes.
- A API não inclui documentação OpenAPI automática.
- O servidor WSGI simples atende uma requisição por vez.
- A memória pessoal é texto simples em SQLite, sem criptografia.
- A busca é lexical; não entende sinônimos ou relações semânticas.
- A validação da migração no banco real e a estabilidade contínua ainda precisam ser confirmadas no Android A30.
- Pesquisa na internet, voz, wake word, histórico completo, notificações e tarefas em segundo plano ainda não estão implementados.
