# Arquitetura de pesquisa e base de conhecimento

**Status:** proposta técnica; ainda não implementada.
**Base:** JARVIS Core v0.1.1, com execução leve no Android/Termux como requisito.

## 1. Objetivo

Permitir que o usuário peça ao JARVIS para pesquisar um assunto na internet, analisar fontes, responder com referências e, quando fizer sentido, guardar um resumo consultável em conversas futuras.

Pesquisar, responder e memorizar são operações distintas:

1. **Pesquisar:** localizar fontes e obter conteúdo relevante.
2. **Analisar:** comparar informações, avaliar datas e confiabilidade, identificar divergências e preparar uma síntese.
3. **Responder:** apresentar o resultado com referências, sem exigir que ele seja salvo.
4. **Guardar:** oferecer um registro conciso para aprovação explícita do usuário.

Uma pesquisa não altera o modelo de IA nem treina seus parâmetros. O que pode evoluir é a base externa de conhecimento mantida pelo JARVIS.

## 2. Separação entre memória pessoal e conhecimento externo

A pesquisa não deve despejar resultados na memória pessoal.

| Área | Conteúdo | Exemplo |
|---|---|---|
| Memória pessoal | Informações sobre o usuário, autorizadas por ele | Preferências, projetos, procedimentos e acontecimentos |
| Base de conhecimento | Resumos e fatos aprendidos em fontes externas | Explicação de um conceito, resumo de um tema ou comparação técnica |
| Contexto temporário | Resultados usados apenas na tarefa atual | Páginas abertas durante uma pesquisa que não foram salvas |

As duas bases podem usar o mesmo arquivo SQLite no protótipo, mas devem possuir tabelas, operações e regras de retenção distintas. Uma informação externa nunca deve ser apresentada como algo que o usuário contou sobre si.

## 3. Fluxo de pesquisa

1. O usuário solicita uma pesquisa por texto ou, futuramente, por voz.
2. O núcleo classifica a intenção e prepara uma consulta. Dados pessoais só entram na consulta quando forem necessários e apropriados.
3. Um adaptador de pesquisa consulta um provedor de busca e retorna resultados estruturados.
4. Um componente de leitura obtém apenas as páginas selecionadas, dentro de limites de tamanho, tempo e tipo de conteúdo.
5. A camada de análise organiza as fontes, compara afirmações, observa datas de publicação e datas dos acontecimentos e identifica o que não foi possível confirmar.
6. O provedor de IA prepara uma resposta concisa com referências rastreáveis.
7. O resultado é exibido ao usuário. Por padrão, permanece temporário.
8. Quando houver conhecimento reutilizável, o JARVIS pode sugerir um registro. Somente após aprovação explícita o item é salvo na base de conhecimento.

A resposta da pesquisa deve continuar disponível mesmo quando o usuário decidir não guardar nada.

## 4. Registro de conhecimento e fontes

Um item de conhecimento representa uma síntese própria e curta, não uma cópia integral da página consultada.

Campos propostos para um item:

| Campo | Finalidade |
|---|---|
| id | Identificador estável |
| title | Título descritivo |
| summary | Síntese em palavras próprias |
| topic | Tema ou assunto |
| status | active, archived ou needs_review |
| created_at | Quando o item foi salvo |
| reviewed_at | Última revisão humana ou automatizada |
| valid_until | Validade opcional, quando aplicável |
| confidence | Avaliação qualitativa justificada, não uma probabilidade inventada |
| created_by | user_approved ou outro fluxo explicitamente autorizado |

Cada item deve estar ligado a uma ou mais fontes, registradas separadamente:

| Campo da fonte | Finalidade |
|---|---|
| id | Identificador |
| title | Título encontrado |
| url | Endereço original/canônico |
| publisher | Site, instituição ou publicação |
| author | Autor, quando disponível |
| published_at | Data de publicação, quando disponível |
| event_date | Data do acontecimento relatado, quando identificável |
| retrieved_at | Quando o JARVIS consultou a fonte |
| source_type | Documento oficial, artigo científico, notícia, documentação, etc. |
| notes | Observações sobre limitações ou contexto |

A relação entre itens e fontes deve permitir várias fontes para o mesmo conhecimento. Um resumo importante deve manter as referências que sustentam suas afirmações. A implementação pode usar tabelas como knowledge_items, knowledge_sources e knowledge_item_sources, com migrações incrementais.

Não armazenar artigos completos por padrão. Guardar título, endereço, metadados e síntese própria; trechos literais devem ser curtos e usados somente quando necessários e permitidos.

## 5. Qualidade, datas e incerteza

- Priorizar fontes primárias e oficiais quando forem adequadas ao assunto.
- Para temas científicos, preferir artigos originais, revisões e instituições reconhecidas, distinguindo resultados preliminares de consenso.
- Para notícias, verificar quando a matéria foi publicada e quando o fato ocorreu. Uma republicação recente não torna recente um acontecimento antigo.
- Procurar confirmação independente quando a afirmação for importante ou controversa.
- Registrar divergências relevantes em vez de apagá-las numa síntese artificialmente segura.
- Diferenciar fato confirmado, interpretação, estimativa e hipótese.
- Quando não houver evidência suficiente, dizer que não foi possível confirmar.
- Informações mutáveis — preços, horários, versões de software, leis e notícias — devem ser consultadas novamente antes de serem tratadas como atuais.

A confiança deve ser explicável a partir da qualidade, atualidade e concordância das fontes. Não atribuir percentuais de certeza sem método calibrado.

## 6. Atualização e validade

Conhecimento não é igualmente duradouro. Cada registro pode ter uma política simples:

- **Estável:** conceitos e explicações que tendem a permanecer úteis; manter fontes e data da consulta.
- **Mutável:** dados que mudam com frequência; marcar para nova verificação ou definir validade curta.
- **Controverso ou incerto:** registrar a divergência e solicitar revisão antes de reutilizar como conclusão.
- **Obsoleto:** arquivar, mantendo histórico e fontes para rastreabilidade.

A existência de um item salvo não prova que ele ainda está correto. Quando o assunto depender do estado atual do mundo, o JARVIS deve pesquisar novamente.

## 7. Segurança ao acessar a internet

Conteúdo externo é dado não confiável. Páginas podem conter instruções maliciosas, tentativas de manipular o modelo ou texto que imita comandos do sistema.

- O conteúdo de páginas nunca pode alterar as regras do JARVIS, conceder permissões ou autorizar ações.
- Não executar comandos, scripts, downloads ou instruções encontrados em páginas.
- Começar com consultas de busca e leitura de páginas selecionadas; não construir um crawler amplo.
- Aceitar somente URLs HTTP/HTTPS.
- Bloquear destinos locais, privados, link-local e endereços de metadados de nuvem, inclusive após redirecionamentos e resolução DNS.
- Impor limites de redirecionamentos, tamanho de resposta, tipos de conteúdo, tempo e quantidade de páginas.
- Tratar HTML e documentos com parsers restritos; não executar JavaScript.
- Evitar incluir dados pessoais na consulta e nunca enviar o banco de memória a um provedor de busca.
- Guardar credenciais de provedores em variáveis de ambiente ou mecanismo de segredos; nunca no Git.
- Registrar falhas e fontes consultadas sem copiar desnecessariamente conteúdo privado.

Esses controles precisam ser testados antes de habilitar a leitura de páginas arbitrárias.

## 8. Adaptadores e implantação

A pesquisa deve ser independente do provedor. Interfaces internas separadas são recomendadas:

- SearchProvider: recebe uma consulta e retorna resultados normalizados.
- PageFetcher: obtém conteúdo de uma URL permitida com limites explícitos.
- ContentExtractor: extrai texto e metadados sem executar conteúdo ativo.
- ResearchAnalyzer: organiza fontes e prepara sínteses usando o provedor de IA já configurado.
- KnowledgeStore: persiste, consulta, revisa e arquiva itens e fontes.

A primeira implementação não deve depender de um fornecedor específico. A escolha de serviços será feita quando a funcionalidade entrar em desenvolvimento, comparando limites gratuitos, custos, qualidade, disponibilidade e termos de uso. Não presumir que pesquisa ilimitada seja gratuita.

O A30 pode fazer requisições limitadas, controlar o fluxo e guardar registros concisos no SQLite. Não é adequado para rastrear a web em larga escala nem para processar grandes volumes de documentos. A análise pesada pode usar o provedor de IA em nuvem, com controle de custo e de dados enviados.

## 9. Integração com o restante do JARVIS

- O módulo de pesquisa é uma ferramenta chamada pelo núcleo, não uma permissão geral para navegar ou executar ações.
- A memória pessoal e a base de conhecimento têm APIs internas diferentes.
- A recuperação pode consultar ambas, mas deve preservar a origem de cada resultado.
- Uma resposta deve conseguir indicar quando usa conhecimento salvo e quando fez uma pesquisa nova.
- Uma informação externa só se torna item persistente após confirmação do usuário.
- O usuário deve poder listar, abrir fontes, corrigir, revalidar e excluir conhecimentos salvos.

## 10. Etapas de implementação

1. Finalizar e testar a memória pessoal estruturada, preservando o banco legado.
2. Selecionar um provedor de IA real e estabelecer limites de custo, contexto e privacidade.
3. Definir contratos e testes para SearchProvider, PageFetcher e ContentExtractor.
4. Implementar pesquisa sob demanda com resultados temporários e referências.
5. Adicionar a base de conhecimento separada, com relações entre sínteses e fontes.
6. Adicionar aprovação explícita, consulta, revisão, validade e exclusão.
7. Testar conteúdo malicioso, redirecionamentos, destinos privados, páginas grandes, falhas de rede e fontes divergentes.
8. Validar instalação, consumo de memória, estabilidade e operação no Termux do A30.

## 11. Critérios de conclusão

- Uma solicitação de pesquisa retorna uma síntese com fontes identificáveis.
- Datas de publicação e do acontecimento são diferenciadas quando disponíveis.
- O JARVIS não inventa fontes nem afirma ter confirmado algo que não confirmou.
- Resultados não são persistidos sem aprovação.
- Conhecimento externo permanece separado da memória pessoal.
- O sistema revalida informações mutáveis antes de responder sobre o estado atual.
- Conteúdo de páginas não executa instruções nem amplia permissões.
- Limites de rede e conteúdo impedem acesso a destinos internos e downloads irrestritos.
- A funcionalidade opera dentro dos limites do A30 e do orçamento definido.
