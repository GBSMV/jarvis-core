# Arquitetura inicial

## Objetivo da v0.1

Construir uma fundação executável e testável em um ambiente Python comum, sem exigir um modelo pago ou um computador potente. Nesta etapa, o provedor é simulado: isso valida a estrutura, não a qualidade de uma IA conversacional.

## Fluxo

```text
CLI / HTTP API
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
- **memory.py:** persiste lembranças solicitadas pelo usuário.
- **provider.py:** define o contrato de um provedor de linguagem. O MockProvider deixa claro que não há LLM conectado.
- **personality.py:** registra princípios comportamentais independentes do provedor.
- **api.py:** oferece endpoints HTTP para conversa e gerenciamento de memória.
- **cli.py:** permite executar o núcleo sem interface gráfica.
- **config.py:** centraliza configurações ambientais.

## Decisões

### Memória explícita primeiro

A v0.1 não tenta inferir automaticamente fatos pessoais. O usuário controla gravação e exclusão por comandos.

### Provedor independente

O núcleo depende de um protocolo interno, não de uma empresa específica. Uma integração futura poderá usar modelo na nuvem ou local sem reescrever memória e interface.

### Execução local

A API usa `127.0.0.1` por padrão. Não use `0.0.0.0` nem encaminhe portas para a internet nesta fase. A chave opcional `JARVIS_API_KEY` protege os endpoints, exceto health.

### Ações e autonomia

Nenhum comando recebido é executado no sistema operacional. Ferramentas futuras deverão ter permissões individuais, validação de argumentos, logs e confirmação humana.

## Limitações

- O provedor é simulado e não gera respostas inteligentes.
- A memória é texto simples em SQLite, sem criptografia.
- A busca é textual e básica.
- Não há histórico completo de conversa, voz, wake word, notificações ou tarefas em segundo plano.
- Esta versão ainda não foi otimizada nem validada no Android A30.
