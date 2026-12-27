# Roadmap

O roadmap descreve intenções, não funcionalidades já disponíveis. Cada etapa deve terminar com testes e documentação.

## v0.1 — Fundação

- [x] Projeto Python modular.
- [x] Memória explícita com SQLite.
- [x] Interface de terminal.
- [x] API HTTP local.
- [x] Interface independente para provedores.
- [x] Testes automatizados básicos.

## v0.2 — Memória estruturada

- Ampliar o modelo SQLite com tipos, origem, importância e validade.
- Migrar os registros existentes sem perda de dados.
- Permitir consulta, correção, exportação e exclusão.
- Melhorar a recuperação lexical sem adicionar dependências pesadas.
- Manter gravação explícita; sugestões futuras exigirão aprovação.
- Referência: [arquitetura da memória](MEMORY_ARCHITECTURE.md) (proposta). A memória pessoal permanece separada do futuro conhecimento pesquisado.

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
- Referência: [arquitetura de pesquisa e conhecimento](RESEARCH_ARCHITECTURE.md) (proposta).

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
