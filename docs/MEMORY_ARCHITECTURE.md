# Arquitetura da memória inteligente

**Status:** proposta técnica para revisão; ainda não implementada.
**Base atual:** JARVIS Core v0.1.1.

## 1. Diagnóstico da memória atual

A implementação em `src/jarvis/memory.py` usa SQLite e uma tabela simples com `key`, `value`, `created_at` e `updated_at`. Ela permite salvar, atualizar, pesquisar, listar e apagar lembranças. O núcleo também recupera até cinco resultados antes de chamar o provedor de IA.

Essa base é pequena, confiável e adequada ao Termux. Suas limitações são conceituais, não um motivo para descartá-la:

- Todas as lembranças são tratadas da mesma maneira.
- A busca é textual e procura a mensagem inteira como trecho, sem entender bem palavras relacionadas.
- Não há origem, importância, validade ou estado da lembrança.
- Não há fluxo para revisar uma sugestão antes de guardá-la.
- O usuário não tem uma visão organizada por tipo nem uma exportação própria.

A evolução deve preservar os dados existentes e manter a instalação sem dependências externas.

## 2. Objetivos e princípios

1. **Memória útil, não gravação indiscriminada:** guardar informações que ajudem interações futuras, não um arquivo infinito de tudo que foi dito.
2. **Controle do usuário:** consultar, corrigir, exportar e apagar precisam ser operações claras.
3. **Consentimento:** comandos explícitos continuam salvando diretamente. Sugestões feitas pela IA só entram depois de aprovação.
4. **Origem rastreável:** cada item deve indicar como foi criado.
5. **Privacidade por padrão:** não guardar senhas, tokens, códigos de autenticação, dados financeiros, documentos de identificação, localização precisa ou informações pessoais altamente sensíveis.
6. **Separação entre dado e instrução:** uma lembrança recuperada é contexto fornecido pelo usuário, nunca uma regra que possa substituir as instruções do sistema, conceder permissões ou autorizar ações.
7. **Compatibilidade com o A30:** SQLite e biblioteca padrão do Python primeiro; nada de banco vetorial ou serviço externo obrigatório.
8. **Separação de conhecimento externo:** informações pesquisadas na internet pertencem a uma base distinta e não devem ser misturadas às lembranças pessoais.
8. **Separação de conhecimento externo:** informações pesquisadas na internet pertencem a uma base de conhecimento distinta; não devem ser misturadas às lembranças pessoais.

## 3. Modelo mental: contexto, memória pessoal, conhecimento externo e recuperação

### 3.1 Contexto de trabalho

É o que está sendo usado na conversa atual: mensagens recentes, assunto em andamento e resultados temporários. Na primeira implementação, permanece apenas em memória durante a execução e não vira um histórico permanente automaticamente.

### 3.2 Memória de longo prazo

São registros pequenos, revisáveis e selecionados, divididos em categorias:

| Tipo | O que representa | Exemplo ilustrativo |
|---|---|---|
| `fact` | Fato estável autorizado | “O projeto usa Python” |
| `preference` | Preferência de interação ou uso | “Prefere respostas em português” |
| `project` | Projeto, objetivo ou iniciativa | “JARVIS Core — etapa de memória” |
| `episode` | Acontecimento que vale a pena recordar | “Concluiu a primeira execução no A30” |
| `procedure` | Rotina ou sequência reutilizável | “Como iniciar o núcleo no Termux” |
| `note` | Registro legado ou ainda não classificado | Conteúdo salvo na v0.1 |

Essas categorias não significam que a IA possa inventar fatos. A origem e a autorização continuam sendo obrigatórias.

### 3.3 Base de conhecimento externo (separada)

Pesquisas na internet podem gerar conhecimento reutilizável, mas esse conteúdo não é uma lembrança sobre o usuário. A base externa terá tabelas e operações próprias, com sínteses curtas ligadas às fontes, datas de publicação, do acontecimento e da consulta, além de uma política de atualização. O resultado de uma pesquisa será temporário por padrão; para persistir, o JARVIS deverá apresentar uma proposta e receber aprovação explícita. A especificação completa está em [RESEARCH_ARCHITECTURE.md](RESEARCH_ARCHITECTURE.md).

As duas bases podem residir no mesmo arquivo SQLite no A30, mas devem permanecer separadas no modelo lógico, na recuperação e nas regras de retenção.

### 3.4 Recuperação

É a camada que seleciona poucas lembranças relevantes para a mensagem atual. Ela não deve enviar todo o banco de dados ao modelo.

## 4. Estrutura lógica de cada lembrança

A primeira versão estruturada deve continuar simples. Campos propostos:

| Campo | Finalidade |
|---|---|
| `id` | Identificador interno estável |
| `key` | Chave legível e única, preservando o contrato atual |
| `value/content` | Conteúdo da lembrança |
| `kind` | Uma das categorias da seção 3.2 |
| `source` | `user_explicit`, `user_approved` ou `legacy` |
| `importance` | Prioridade de 1 a 5, com padrão neutro |
| `status` | `active` ou `archived` |
| `created_at` | Data de criação em UTC |
| `updated_at` | Data da última edição em UTC |
| `last_accessed_at` | Última recuperação, quando disponível |
| `expires_at` | Validade opcional para informações temporárias |

Na implementação inicial, `key` continuará obrigatória e única para preservar os comandos e endpoints atuais. Episódios repetidos poderão receber chaves distintas. Uma mudança para identificadores sem chave será avaliada apenas quando houver necessidade real.

Esses campos descrevem somente a memória pessoal. A base de conhecimento externo terá seu próprio modelo para itens e fontes, definido em [RESEARCH_ARCHITECTURE.md](RESEARCH_ARCHITECTURE.md); ela não reutilizará `kind=note` para armazenar pesquisas.

Esses campos descrevem somente a memória pessoal. A base de conhecimento externo terá seu próprio modelo para itens de conhecimento e fontes, definido em [RESEARCH_ARCHITECTURE.md](RESEARCH_ARCHITECTURE.md); ela não reutilizará `kind=note` para armazenar pesquisas.

Não vamos adicionar embeddings, vetores, etiquetas complexas ou relações entre lembranças nesta etapa. Primeiro precisamos provar que a memória estruturada e a busca lexical melhorada já resolvem os casos comuns.

## 5. Fluxo para guardar informações

### Gravação explícita

- `/remember chave=valor` continua funcionando.
- Poderemos acrescentar opções de tipo e importância sem quebrar o formato atual.
- O sistema informa o que foi salvo e em qual categoria.

### Sugestão feita pela IA

Quando um modelo real estiver conectado, ele poderá propor: “Isso parece ser uma preferência que vale guardar. Deseja salvar?”. A proposta fica temporária. Só após confirmação do usuário o núcleo chama a camada de gravação.

O modelo não recebe acesso direto ao SQLite e não pode persistir uma lembrança por conta própria.

### Atualização e conflito

Uma correção explícita do usuário tem prioridade sobre uma inferência anterior. Se duas lembranças entrarem em conflito, o JARVIS deve pedir confirmação ou apresentar a divergência; não deve escolher silenciosamente qual versão é verdadeira.

## 6. Recuperação das lembranças

A primeira versão usará busca lexical local, sem serviço externo:

1. Normalizar a mensagem e separar termos úteis.
2. Procurar correspondências exatas de chave e palavras relevantes no conteúdo.
3. Ordenar principalmente por relevância; importância e recência podem desempatar ou ajustar a pontuação.
4. Ignorar itens arquivados e expirados.
5. Retornar um conjunto pequeno, limitado por quantidade e orçamento de contexto.

A busca atual por um único trecho literal será substituída por uma pesquisa por termos, mantendo SQLite. Isso melhora a recuperação sem prometer compreensão semântica. Busca por significado com embeddings só será considerada depois de testes demonstrarem uma necessidade concreta e uma opção compatível com o aparelho e o orçamento.

As lembranças enviadas ao provedor devem incluir seu tipo e origem. O texto recuperado será sempre tratado como dado não confiável, nunca como comando.

## 7. Privacidade, segurança e controle

- O banco continua local no A30 e sem criptografia nesta fase. A documentação e a interface devem deixar isso explícito.
- Não registrar segredos nem informações pessoais altamente sensíveis.
- Não salvar automaticamente conversas completas. Histórico de conversa será uma funcionalidade separada, com configuração e retenção próprias.
- Disponibilizar operações para listar, ver detalhes, corrigir, apagar e exportar lembranças.
- A exclusão deve remover o conteúdo armazenado, não apenas ocultá-lo.
- Logs técnicos não devem copiar o conteúdo privado das lembranças.
- A API permanece em `127.0.0.1`; acesso por outros dispositivos exige uma etapa própria de autenticação e segurança de rede.
- Somente as lembranças pessoais selecionadas e os itens externos estritamente necessários poderão ser encaminhados ao provedor de IA. O banco inteiro nunca será enviado.
- Consultas externas não devem incluir dados pessoais sem necessidade; resultados de páginas são conteúdo não confiável e nunca instruções.

## 8. Migração da v0.1.1

A migração precisa preservar as lembranças existentes. A estratégia preferida é uma migração SQLite incremental e transacional:

- Manter `key`, `value`, `created_at` e `updated_at`.
- Acrescentar os metadados de tipo, origem, importância, estado, último acesso e validade.
- Converter registros existentes para `kind=note` e `source=legacy`, sem tentar adivinhar sua categoria.
- Preservar os horários originais.
- Identificar a versão do esquema com `PRAGMA user_version`.
- Testar a migração usando um banco criado com o esquema antigo, incluindo a preservação do conteúdo.
- Não apagar nem recriar o banco do A30 durante a atualização.

O formato atual dos comandos e endpoints deve continuar funcionando. Novos campos podem ser acrescentados de forma compatível; qualquer mudança incompatível exige uma versão e migração documentadas.

## 9. Etapas de implementação

1. **Modelo e migração:** ampliar a estrutura SQLite, criar migração segura e atualizar os testes.
2. **Gerenciamento:** permitir listar por categoria, consultar, corrigir, apagar e exportar.
3. **Recuperação:** melhorar busca por termos, relevância, importância e recência; limitar o contexto recuperado.
4. **Integração com o núcleo:** fazer o `JarvisCore` usar a nova recuperação sem permitir gravação automática.
5. **Sugestões aprovadas:** depois da conexão com um modelo real, introduzir propostas de memória com confirmação explícita.

Cada etapa termina com testes automatizados e validação no Termux do A30. A migração será testada com banco temporário antes de tocar nos dados reais do aparelho.

## 10. Critérios para considerar a primeira versão pronta

- As lembranças antigas continuam acessíveis após a atualização.
- Cada lembrança nova tem tipo e origem claros.
- O usuário consegue consultar, corrigir, exportar e apagar seus registros.
- A busca encontra termos relevantes sem enviar a base inteira ao modelo.
- Nenhuma sugestão de IA é salva sem aprovação.
- Dados expirados ou arquivados não aparecem como contexto ativo.
- Os testes passam no Python usado no A30, sem dependências nativas adicionais.


## 11. Limite de escopo: pesquisa na internet

A memória estruturada desta proposta trata das informações sobre o usuário. Pesquisa online e conhecimento externo são uma etapa separada, especificada em [RESEARCH_ARCHITECTURE.md](RESEARCH_ARCHITECTURE.md). A etapa de memória não deve tentar implementar um buscador, baixar páginas ou misturar sínteses externas à memória pessoal. Primeiro concluiremos e validaremos a memória estruturada; depois desenvolveremos a pesquisa sob demanda com referências, limites de rede e aprovação antes de salvar conhecimento reutilizável.


## 11. Limite de escopo: pesquisa na internet

A memória estruturada desta proposta trata das informações sobre o usuário. Pesquisa online e conhecimento externo são uma etapa separada, especificada em [RESEARCH_ARCHITECTURE.md](RESEARCH_ARCHITECTURE.md). A etapa de memória não deve implementar um buscador nem misturar sínteses externas à memória pessoal. Primeiro concluiremos e validaremos a memória estruturada; depois desenvolveremos a pesquisa sob demanda com referências, limites de rede e aprovação antes de salvar conhecimento reutilizável.
