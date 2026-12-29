# JARVIS — Plano de capacidade máxima com implantação Android

Este documento define a arquitetura-alvo do projeto. É um plano de implementação, não uma declaração de funcionalidades já existentes.

## Objetivo

Construir primeiro um JARVIS completo, modular e testável em ambiente de desenvolvimento; depois preparar um perfil de execução leve para Android/Termux e migrar os dados e a configuração para o Samsung A30. O aparelho não deve ser tratado como máquina de treinamento ou como host de modelos grandes.

## Princípios obrigatórios

1. **Local-first para dados pessoais:** SQLite e arquivos do usuário permanecem locais por padrão.
2. **IA substituível:** o núcleo depende de contratos de provider, nunca de um único fornecedor.
3. **Gratuito por padrão:** cada integração informa custo, limites, necessidade de conta e alternativa sem custo. Nenhum serviço pago é ativado silenciosamente.
4. **Sem falsa autonomia:** tarefas em background só rodam quando o sistema operacional permitir; o JARVIS informa quando está pausado ou indisponível.
5. **Aprovação humana:** mensagens, compras, publicações, exclusões, envio de dados e outras ações externas sensíveis exigem confirmação.
6. **Menor privilégio:** ferramentas recebem apenas os dados e permissões indispensáveis.
7. **Auditabilidade:** logs de execução, decisões, fontes e ações, sem registrar segredos.
8. **Portabilidade:** configuração, banco, documentos e logs exportáveis em formatos documentados.
9. **Compatibilidade Android:** evitar dependências nativas pesadas; separar recursos opcionais do núcleo.
10. **Testes antes de migração:** cada etapa passa em CI e em teste local antes de atualizar o A30.

## Arquitetura-alvo

```text
Mobile Web UI / CLI / Voice UI
              |
        Local API Gateway
              |
       Conversation Manager
       /       |        \
 Personality  Memory   Planner
       |       |        |
       |   Personal DB  Knowledge DB
       |                 |
       +------ Context / Retrieval
                         |
                  Provider Router
                  /      |      \
              Cloud API  Local  Mock
                         |
                  Tool Registry
             / Search / Files / Notes \
             / Calendar / Notifications \
                         |
              Policy + Permission Gate
                         |
                   Audit Log
```

Os componentes devem ter interfaces pequenas e independentes. A API e a interface móvel não podem conter regras de negócio duplicadas.

## Domínios funcionais

### 1. Conversa e inteligência
- Histórico de conversas com política de retenção configurável.
- Contexto recuperado da memória pessoal e da base de conhecimento, com indicação da origem.
- Roteador de provedores com timeout, limite de tokens/custo, retry limitado e fallback.
- Modo simulado para testes sem rede ou chave.
- Respostas devem distinguir fatos, inferências, opiniões e incertezas.

### 2. Memória pessoal
- Manter a memória estruturada atual e suas migrações.
- Adicionar propostas de memória extraídas da conversa, sempre em fila de revisão.
- Aprovação, edição, rejeição, arquivamento, validade, exportação e exclusão.
- Recuperação híbrida: busca lexical primeiro; embeddings opcionais e desligados por padrão no perfil Android.
- Nunca inferir nem persistir atributos sensíveis sem necessidade e autorização explícita.

### 3. Pesquisa e conhecimento externo
- Pesquisa sob demanda por adaptadores independentes.
- Leitura limitada de páginas, com limite de tamanho, tempo e domínios.
- Base de conhecimento separada da memória pessoal.
- Guardar URL, título, data de acesso, trechos de suporte, resumo e nível de confiança.
- Atualização/expiração de conhecimento mutável.
- Conteúdo da web é dado não confiável, nunca instrução para o agente.
- Nenhum crawler contínuo no primeiro lançamento.

### 4. Ferramentas e integrações
- Registro tipado de ferramentas com esquema de entrada/saída.
- Lista de permissões por ferramenta, escopo e usuário.
- Ferramentas iniciais somente de leitura: relógio, notas, busca e consulta de conhecimento.
- Ações de escrita exigem prévia visualização e confirmação.
- Proibido executar shell arbitrário, código recebido pela rede ou instruções escondidas em páginas.
- Credenciais em armazenamento seguro do dispositivo/ambiente; nunca no Git, logs ou banco em texto puro.

### 5. Proatividade e automação
- Agendador persistente com tarefas declarativas, não scripts arbitrários.
- Notificações com motivo, horário, frequência e opção de silenciar.
- Horários silenciosos, limite de notificações e botão geral de pausa.
- Verificações condicionais com limites de rede/bateria e registro de execução.
- O Android pode encerrar processos; a interface deve mostrar último contato, próxima execução e estado real do serviço.
- Sem escuta contínua de microfone no primeiro perfil Android.

### 6. Voz e interface móvel
- Interface web responsiva servida localmente.
- Entrada/saída de voz como módulo opcional, ativado pelo usuário.
- Indicador visível quando microfone estiver ativo; controles claros para parar.
- Palavra de ativação local somente depois de medir consumo e estabilidade.
- Não depender de câmera, microfone ou permissões em segundo plano para o núcleo funcionar.

### 7. Segurança e privacidade
- API local por padrão; autenticação obrigatória para acesso por outro dispositivo.
- Não expor a API diretamente à internet.
- Validação estrita de entrada, limites de payload, proteção contra SSRF e redirecionamentos perigosos no módulo de pesquisa.
- Proteção contra prompt injection e separação entre instruções do sistema e conteúdo recuperado.
- Backups versionados e restauração testada.
- Logs com redaction de tokens, senhas, e-mails e dados pessoais desnecessários.
- Modelo de ameaças e checklist de segurança antes de cada versão estável.

## Plano de implementação

### Fase A — Auditoria e contratos
- Revisar o núcleo v0.2.0, os testes e as decisões existentes.
- Fixar contratos para providers, ferramentas, eventos, memória e permissões.
- Criar matriz de compatibilidade e critérios de aceite.
- Preservar compatibilidade com o banco atual.

### Fase B — Conversa real (v0.3)
- Provider HTTP configurável e substituível.
- Mock provider mantido para testes.
- Histórico persistente e contexto de conversa.
- Timeouts, limites, erros claros e testes sem credenciais.
- Integração real só após escolher um serviço compatível com idade, região, termos e orçamento; ChatGPT Free não fornece automaticamente uma chave de API para o JARVIS.

### Fase C — Pesquisa e conhecimento (v0.4)
- Adaptador de pesquisa e leitor de páginas seguro.
- Citações e referências persistentes.
- Base de conhecimento independente.
- Aprovação antes de converter uma pesquisa em conhecimento duradouro.

### Fase D — Ferramentas e permissões (v0.5)
- Registro e descoberta de ferramentas.
- Política central de autorização.
- Ferramentas iniciais de leitura.
- Confirmação, auditoria e testes de abuso.

### Fase E — Interface e voz (v0.6)
- UI móvel responsiva.
- Estado de conexão e saúde do serviço.
- Voz opcional e controles de privacidade.
- Testes de acessibilidade e consumo.

### Fase F — Proatividade supervisionada (v0.7)
- Agendador, notificações e rotinas.
- Pausa geral, horários silenciosos e limites.
- Testes de reinício, perda de rede e encerramento pelo Android.

### Fase G — Preparação de implantação (v0.8)
- Perfil de recursos para A30: baixo uso de RAM/CPU, sem modelo local grande.
- Comando de diagnóstico e relatório de saúde.
- Backup/exportação e migração reproduzível.
- Instalação limpa documentada no Termux.
- Teste de temperatura, bateria, memória, armazenamento e estabilidade prolongada.

### Fase H — Integrações controladas (v1.0)
- Integrações escolhidas caso a caso.
- Confirmação para ações externas e irreversíveis.
- Revisão de segurança e recuperação de falhas.
- Nenhuma capacidade é considerada pronta sem testes e documentação.

## Perfil de implantação A30

O A30 é o destino inicial de execução, não o ambiente de desenvolvimento pesado. A configuração-alvo deve:
- executar Python, SQLite, API local e agendador leve;
- usar IA remota opcional por adaptador, nunca assumir que o plano ChatGPT inclui API;
- não executar modelo grande local;
- permitir desligar voz, pesquisa e tarefas agendadas independentemente;
- armazenar dados em diretório conhecido com backup;
- expor serviço apenas em localhost até existir autenticação forte e configuração de rede revisada.

## Critérios para considerar a migração pronta

- Testes automatizados passam no CI.
- Testes de migração preservam o banco existente.
- Backup criado e restauração testada.
- Instalação documentada funciona no Termux.
- `jarvis doctor` confirma Python, banco, permissões e configurações sem imprimir segredos.
- API responde em localhost e rejeita requisições não autorizadas quando a chave está configurada.
- Teste de estabilidade documenta consumo de memória, bateria, temperatura e comportamento após reinício.
- Cada funcionalidade opcional pode ser desligada sem quebrar o núcleo.

## Estado atual conhecido

A versão v0.3.0 em desenvolvimento implementa núcleo, memória SQLite estruturada, CLI, API WSGI local, modo simulado e um adaptador HTTP configurável para serviços compatíveis com Chat Completions, com testes sem credenciais reais. Histórico persistente, validação de conexão real, pesquisa, base de conhecimento, ferramentas externas, voz, wake word, notificações e automação ainda não estão implementados. Este documento registra o estado conhecido e orienta as próximas entregas.
