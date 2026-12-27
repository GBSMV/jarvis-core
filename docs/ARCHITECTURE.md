# Arquitetura inicial

## Objetivo da v0.1

Construir uma fundação executável e testável em um ambiente Python comum, sem exigir um modelo pago ou um computador potente. Nesta etapa, o provedor é simulado: isso valida a estrutura, não a qualidade de uma IA conversacional.

## Fluxo

```text
CLI / WSGI HTTP API
        |
        v
    JarvisCore  <------> Personality profile
        |
        +--------------> MemoryStore (SQLite)
        |
        v
    AIProvider protocol
        |
        v
    MockProvider (v0.1)
```

## Módulos

- **core.py:** recebe mensagens, interpreta comandos explícitos e coordena memória e provedor.
- **memory.py:** persiste lembranças pessoais autorizadas pelo usuário. A futura base de conhecimento externo terá armazenamento separado.
- **provider.py:** define o contrato de um provedor de linguagem. O MockProvider deixa claro que não há LLM conectado.
- **api.py:** oferece endpoints HTTP usando WSGI da biblioteca padrão do Python, valida JSON, limita o tamanho do corpo e protege endpoints com chave opcional.
- **cli.py:** permite executar o núcleo sem interface gráfica e inicia o servidor WSGI local.
- **config.py:** centraliza configurações ambientais.

## Decisões

### Memória explícita primeiro

A v0.1 não tenta inferir automaticamente fatos pessoais. O usuário controla gravação e exclusão por comandos.

### Provedor independente

O núcleo depende de um protocolo interno, não de uma empresa específica. Uma integração futura poderá usar modelo na nuvem ou local sem reescrever memória e interface.

### API com biblioteca padrão

A implementação HTTP usa `wsgiref`, `json` e `secrets`, todos incluídos no Python. Isso remove FastAPI, Pydantic, Uvicorn e HTTPX da instalação inicial, evitando a compilação nativa de `pydantic-core` no Termux. O servidor padrão é voltado a desenvolvimento e uso local, não a hospedagem pública ou alta concorrência.

### Execução local

A API usa `127.0.0.1` por padrão. Não use `0.0.0.0` nem encaminhe portas para a internet nesta fase. A chave opcional `JARVIS_API_KEY` protege os endpoints, exceto health.

### Ações e autonomia

Nenhum comando recebido é executado no sistema operacional. Ferramentas futuras deverão ter permissões individuais, validação de argumentos, logs e confirmação humana.

## Evolução da memória e pesquisa

A proposta [MEMORY_ARCHITECTURE.md](MEMORY_ARCHITECTURE.md) descreve a memória pessoal estruturada, sua recuperação e migração. A proposta [RESEARCH_ARCHITECTURE.md](RESEARCH_ARCHITECTURE.md) descreve pesquisa online sob demanda e uma base de conhecimento externa ligada a fontes. Ambas ainda são documentação de arquitetura, não funcionalidades implementadas.

O fluxo futuro será: interface -> núcleo -> ferramenta de pesquisa -> provedor de busca/leitura -> análise -> resposta com fontes. A persistência de conhecimentos externos ocorrerá em armazenamento separado e somente após aprovação do usuário. O conteúdo obtido na web será tratado como dado não confiável.

## Limitações

- O provedor é simulado e não gera respostas inteligentes.
- A API não inclui documentação OpenAPI automática nesta versão.
- O servidor WSGI simples atende uma requisição por vez.
- A memória pessoal é texto simples em SQLite, sem criptografia.
- Pesquisa online e base de conhecimento externo ainda não foram implementadas.
- A busca é textual e básica.
- Não há histórico completo de conversa, voz, wake word, notificações ou tarefas em segundo plano.
- A execução no Android A30 ainda precisa ser confirmada no próprio aparelho.
