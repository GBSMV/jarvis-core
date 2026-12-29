# Roadmap

O roadmap descreve o estado das etapas e as próximas intenções. Cada etapa termina com testes e documentação; mudanças no dispositivo também exigem validação local.

## v0.1 — Fundação

- [x] Projeto Python modular.
- [x] Memória explícita com SQLite.
- [x] Interface de terminal.
- [x] API HTTP local.
- [x] Interface independente para provedores.
- [x] Testes automatizados básicos.

## v0.2 — Memória estruturada

- [x] Ampliar o modelo SQLite com tipos, origem, importância, estado e validade.
- [x] Migrar registros existentes sem descartar conteúdo ou timestamps.
- [x] Permitir consulta, correção, arquivamento, restauração, exportação e exclusão.
- [x] Melhorar a recuperação lexical sem adicionar dependências pesadas.
- [x] Manter gravação explícita; nenhuma sugestão é salva automaticamente.
- [x] Documentar comandos, API e migração.
- [x] Executar a suíte completa no CI em Python 3.11 e 3.14 (18 testes por versão).
- [ ] Validar a migração e a operação no banco do Android A30.

Referência: [arquitetura da memória pessoal](MEMORY_ARCHITECTURE.md) e [plano de capacidade máxima](FULL_CAPABILITY_BLUEPRINT.md).

## v0.3 — Conversa com modelo real

- Integrar provedor de linguagem atrás do contrato existente.
- Configurar credenciais por variáveis de ambiente/gerenciador de segredos.
- Definir limites de custo, tempo, contexto e tratamento de falhas.
- Incluir histórico com política clara de retenção.
- Testar qualidade, latência e consumo.

## v0.4 — Pesquisa online e conhecimento externo

- Criar adaptadores independentes para busca e leitura limitada de páginas.
- Responder pesquisas sob demanda com fontes, datas e incertezas explícitas.
- Criar base de conhecimento separada da memória pessoal.
- Salvar sínteses e referências somente após aprovação do usuário.
- Aplicar limites de rede, proteção contra destinos internos e tratamento de conteúdo malicioso.
- Referência: [arquitetura de pesquisa e conhecimento](RESEARCH_ARCHITECTURE.md) (especificação).

## v0.5 — Interface móvel e voz

- Interface web responsiva.
- Síntese e reconhecimento de voz.
- Palavra de ativação local, com indicador claro de microfone.
- Controles para pausar e desativar captura.

## v0.6 — Proatividade supervisionada

- Agendador com limites e horários silenciosos.
- Notificações que expliquem por que foram geradas.
- Preferências de frequência e opção de desligar rotinas.
- Registro de ações e painel de permissões.

## v1.0 — Integrações controladas

- Ferramentas para serviços/dispositivos escolhidos.
- Permissões por ferramenta e tipo de ação.
- Confirmação humana para ações externas, irreversíveis ou sensíveis.
- Testes de segurança e recuperação.

## Linha de hardware

O A30 pode ser avaliado como servidor leve/orquestrador, mas apenas após medir RAM, armazenamento, temperatura, estabilidade do Android e execução em segundo plano. Modelos grandes não são uma meta realista para o primeiro protótipo nesse aparelho.
