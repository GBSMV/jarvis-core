# Arquitetura do JARVIS Core

## Estado da implementação

A versão em desenvolvimento prepara três modos: provedor simulado por padrão, serviço remoto compatível com Chat Completions e servidor local llama.cpp. O provedor local aceita apenas loopback HTTP e não exige chave por padrão. A integração local não altera a memória nem o histórico SQLite.

## Fluxo principal

\`\`\`text
CLI / WSGI HTTP API
        |
        v
    JarvisCore  <------> Personality profile
        |
        +--------------> MemoryStore (personal SQLite)
        |
        +--------------> ConversationStore (chat history SQLite)
        |
        v
    AIProvider protocol
       /          \
 MockProvider  OpenAICompatibleProvider
                    |
              HTTPS API endpoint
\`\`\`

## Módulos

- **core.py:** recebe mensagens, processa comandos de memória, recupera contexto pessoal e coordena o provedor. Erros do serviço são apresentados sem simular uma resposta bem-sucedida.
- **memory.py:** persiste lembranças pessoais estruturadas, executa migrações SQLite e oferece busca lexical, edição, arquivamento, exclusão e exportação.
- **conversations.py:** guarda turnos completos em outro banco SQLite, recupera contexto recente e permite listar, consultar e excluir conversas.
- **provider.py:** define o contrato de IA, o MockProvider e um adaptador HTTP que usa somente a biblioteca padrão do Python.
- **api.py:** oferece endpoints HTTP com WSGI da biblioteca padrão, valida JSON, limita tamanho do corpo e protege rotas com chave opcional.
- **cli.py:** permite executar o núcleo no terminal e iniciar o servidor WSGI local.
- **config.py:** valida configurações ambientais, incluindo provedor, URL, modelo, chave, timeout e limite de tokens.

## Decisões

### Memória explícita e controlada

Memória pessoal e histórico de conversa são armazenados separadamente. As mensagens são persistidas como transcrição, mas não se convertem automaticamente em lembranças pessoais. Até cinco lembranças recuperadas e as últimas 12 mensagens completas (com orçamento de 12.000 caracteres) podem ser encaminhadas como contexto. O conteúdo recuperado é marcado como contexto, não como instrução de nível superior. Sugestões de memória feitas pela IA só poderão ser persistidas depois de uma etapa explícita de aprovação, ainda não implementada.

### Provedor substituível

O núcleo depende de um protocolo interno. O adaptador atual usa o formato HTTP de Chat Completions e permite trocar serviço e modelo por configuração. O modo simulado continua disponível para testes sem rede. O adaptador não executa retries automáticos, evitando cobranças duplicadas e mantendo o comportamento previsível diante de falhas.

### Credenciais, rede e limites

As credenciais são lidas de variáveis de ambiente e não são escritas no banco, nos logs ou nas respostas de erro. URLs remotas precisam usar HTTPS; HTTP é aceito apenas para localhost, permitindo teste de um serviço local. O timeout é configurável de 5 a 180 segundos e o limite de resposta é configurável de 1 a 4000 tokens. Esse limite não é um teto financeiro: o preço e a contabilização dependem do serviço escolhido.

O projeto não traz chave de API. O plano ChatGPT não é convertido automaticamente em uma chave de API para o JARVIS. A escolha de um serviço real precisa considerar termos, idade mínima, privacidade, região e orçamento, com um responsável quando necessário.

### API com biblioteca padrão

A implementação HTTP usa \`wsgiref\`, \`json\`, \`secrets\` e \`urllib\`, incluídos no Python. Isso evita compilar dependências nativas no Termux. O servidor padrão é voltado a desenvolvimento e uso local, não a hospedagem pública ou alta concorrência.

### Execução local

A API usa \`127.0.0.1\` por padrão. Não use \`0.0.0.0\` nem encaminhe portas para a internet nesta fase. A chave opcional \`JARVIS_API_KEY\` protege todas as rotas, exceto \`/health\`.

### Ações e autonomia

Nenhum comando recebido é executado no sistema operacional. Ferramentas futuras deverão ter permissões individuais, validação de argumentos, logs e confirmação humana.

## Próximas etapas

- Exportação/importação e política de retenção configurável para conversas.
- Melhor controle de tamanho do contexto e observabilidade sem registrar dados sensíveis.
- Pesquisa online e base de conhecimento independente, com referências e proteção contra conteúdo malicioso.
- Interface móvel, voz e proatividade supervisionada apenas depois de testes de privacidade, recursos e estabilidade.

## Limitações atuais

- O adaptador HTTP foi validado com respostas simuladas nos testes; uma chamada real ainda depende de serviço e credenciais configurados.
- O histórico é armazenado em texto simples em SQLite, não expira automaticamente e deve ser apagado pelo usuário quando não for mais necessário.
- A API não inclui documentação OpenAPI automática.
- O servidor WSGI simples atende uma requisição por vez.
- A memória pessoal é texto simples em SQLite, sem criptografia.
- A busca é lexical; não entende sinônimos ou relações semânticas.
- A validação do banco real e a estabilidade contínua ainda precisam ser confirmadas no Android A30.
- Pesquisa na internet, voz, wake word, notificações e tarefas em segundo plano ainda não estão implementadas.


### Inferência local no A30

O adaptador LlamaCppProvider envia Chat Completions para um servidor llama.cpp em localhost. A configuração bloqueia URLs que não sejam loopback, reduzindo o risco de enviar o contexto pessoal a um host arbitrário. O servidor do modelo deve permanecer em 127.0.0.1. O M54 não executa inferência; o acesso futuro do aplicativo pela rede é separado e exigirá autenticação e proteção próprias.
