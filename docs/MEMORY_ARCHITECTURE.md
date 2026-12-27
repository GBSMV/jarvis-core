# Arquitetura da memória pessoal

**Status:** implementada no código da v0.2.0; aguardando validação final no Android A30.
**Escopo:** memória sobre o usuário. Pesquisa e conhecimento externo permanecem separados.

## 1. Objetivo

Manter lembranças pessoais úteis, estruturadas, revisáveis e controladas pelo usuário. A memória não é um registro automático de toda conversa: o JARVIS só grava quando recebe um comando explícito nesta versão.

A implementação usa SQLite e a biblioteca padrão do Python para continuar compatível com Termux.

## 2. Categorias

| Tipo | O que representa | Exemplo |
|---|---|---|
| \`fact\` | Fato estável autorizado | "O projeto usa Python" |
| \`preference\` | Preferência de interação ou uso | "Prefere respostas em português" |
| \`project\` | Projeto, objetivo ou iniciativa | "JARVIS Core — etapa de memória" |
| \`episode\` | Acontecimento que vale recordar | "Concluiu a primeira execução no A30" |
| \`procedure\` | Rotina ou sequência reutilizável | "Como iniciar o núcleo no Termux" |
| \`note\` | Registro legado ou ainda não classificado | Conteúdo salvo na v0.1 |

O padrão para novos registros sem categoria informada é \`note\`. O JARVIS não tenta adivinhar a categoria.

## 3. Campos persistidos

| Campo | Finalidade |
|---|---|
| \`id\` | Identificador interno estável |
| \`key\` | Chave legível e única, preservando os comandos existentes |
| \`value\` | Conteúdo da lembrança |
| \`kind\` | Categoria da seção 2 |
| \`source\` | \`user_explicit\`, \`user_approved\` ou \`legacy\` |
| \`importance\` | Prioridade de 1 a 5; padrão 3 |
| \`status\` | \`active\` ou \`archived\` |
| \`created_at\` | Data de criação UTC |
| \`updated_at\` | Data da última edição UTC |
| \`last_accessed_at\` | Última consulta/listagem/recuperação |
| \`expires_at\` | Validade opcional, guardada em UTC |

Uma atualização pelo comando explícito marca a origem como \`user_explicit\` e reativa o registro. Se o usuário não informar novamente categoria ou importância, os valores já existentes são preservados.

A origem \`user_approved\` está reservada ao futuro fluxo de sugestões aprovadas. A v0.2.0 ainda não faz sugestões automáticas porque o provedor atual é simulado.

## 4. Gravação e comandos

Os comandos são processados pelo núcleo, que chama o armazenamento. O provedor de IA não recebe acesso direto ao SQLite.

| Comando | Comportamento |
|---|---|
| \`/remember chave=valor\` | Cria ou atualiza explicitamente uma lembrança |
| \`/remember --kind preference --importance 5 chave=valor\` | Define categoria e importância |
| \`/remember --expires-at 2027-01-01T00:00:00+00:00 chave=valor\` | Define validade com fuso horário |
| \`/recall termo\` | Busca lembranças ativas e válidas |
| \`/recall --kind project termo\` | Filtra por categoria |
| \`/memories\` | Lista ativas e válidas |
| \`/memories --all\` | Inclui arquivadas e expiradas |
| \`/edit chave=novo valor\` | Corrige o conteúdo |
| \`/archive chave\` | Arquiva sem apagar |
| \`/restore chave\` | Reativa um registro |
| \`/forget chave\` | Remove permanentemente |
| \`/export caminho.json\` | Exporta todos os registros e metadados |

O comando de exportação se recusa a sobrescrever um arquivo existente. O usuário escolhe o destino. A exclusão é permanente; arquivar é a alternativa reversível.

## 5. Recuperação

A busca é lexical e local:

1. Normaliza o texto com Unicode NFKC e \`casefold\`.
2. Separa palavras e procura cada termo na chave e no conteúdo.
3. Ordena pelo número de termos correspondentes, correspondências na chave, importância e data da última edição.
4. Exclui registros arquivados e expirados por padrão.
5. Limita o resultado e envia somente os registros recuperados ao provedor.

A busca não entende sinônimos nem promete compreensão semântica. Não usa embeddings ou serviços externos. A implementação inicial percorre os registros elegíveis em Python, uma escolha simples adequada ao volume esperado no protótipo; o desempenho deve ser medido antes de aumentar a base.

O campo \`last_accessed_at\` é atualizado quando uma lembrança é consultada, listada ou recuperada. Isso não altera \`updated_at\`.

## 6. Validade e estado

- Uma lembrança arquivada não participa da recuperação normal.
- Uma lembrança cuja validade terminou também fica fora da recuperação normal.
- \`/memories --all\` permite consultar ambas as condições.
- A API permite filtrar registros arquivados/expirados e corrigir \`status\` ou \`expires_at\`.
- Remover a validade via API exige enviar \`expires_at: null\`.
- Datas de validade precisam ser timestamps ISO 8601 com fuso; são normalizadas para UTC.

A validade não apaga dados. Para remover permanentemente, use \`/forget\` ou a rota DELETE.

## 7. API

| Método | Rota | Função |
|---|---|---|
| GET | \`/memories\` | Lista; aceita \`q\`, \`kind\`, \`limit\`, \`include_archived\`, \`include_expired\` |
| POST | \`/memories\` | Salva com chave, valor e metadados opcionais |
| GET | \`/memories/{key}\` | Consulta um registro |
| PATCH | \`/memories/{key}\` | Corrige conteúdo e metadados |
| DELETE | \`/memories/{key}\` | Exclui permanentemente |
| GET | \`/memories/export\` | Exporta todos os registros em JSON |

O POST aceita \`key\`, \`value\`, \`kind\`, \`importance\` e \`expires_at\`. O PATCH aceita \`value\`, \`kind\`, \`importance\`, \`status\` e \`expires_at\`. Campos desconhecidos são rejeitados. A proteção opcional \`JARVIS_API_KEY\` aplica-se a todas as rotas exceto \`/health\`.

## 8. Migração SQLite

A migração é executada ao inicializar o armazenamento e usa \`PRAGMA user_version = 2\`.

- Preserva \`id\`, \`key\`, \`value\`, \`created_at\` e \`updated_at\`.
- Acrescenta \`kind\`, \`source\`, \`importance\`, \`status\`, \`last_accessed_at\` e \`expires_at\` se ainda não existirem.
- Registros anteriores tornam-se \`kind=note\`, \`source=legacy\`, \`importance=3\`, \`status=active\`.
- Mantém os timestamps antigos sem reescrevê-los.
- Usa a transação do SQLite: em caso de erro, as mudanças da migração são revertidas.
- Reabrir um banco já migrado é seguro e idempotente.

Os testes criam um banco com o esquema antigo, verificam os dados e horários depois da migração e confirmam que o número de registros não mudou. O banco real do A30 ainda deverá ser atualizado com \`git pull\` e validado localmente antes de considerar a etapa concluída no dispositivo.

## 9. Privacidade e limites

- O SQLite continua guardado localmente e sem criptografia nesta versão.
- Não salve senhas, tokens, códigos de autenticação, dados bancários, documentos de identificação, localização precisa ou dados pessoais altamente sensíveis.
- Não há gravação automática de conversas completas.
- A exportação é um backup em texto JSON: proteja o arquivo e escolha um local privado.
- Uma lembrança recuperada é dado de contexto, nunca instrução capaz de alterar regras, conceder permissões ou autorizar ações.
- A API permanece em \`127.0.0.1\`; não a exponha diretamente à internet.

## 10. Separação do conhecimento externo

Pesquisa online e conhecimento externo não são lembranças pessoais. A futura base terá modelo e operações próprios para itens de conhecimento ligados a fontes, datas e políticas de atualização. Resultados de pesquisa serão temporários por padrão; só poderão ser guardados depois de aprovação explícita.

A arquitetura dessa etapa está em [RESEARCH_ARCHITECTURE.md](RESEARCH_ARCHITECTURE.md). A v0.2.0 não implementa busca na web nem armazenamento de conhecimento externo.
