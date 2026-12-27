# LASTRO
### Regras de negócio

`DOCUMENTAÇÃO` | `REGRAS DE NEGÓCIO` | `VERSÃO 0.8`

---

As regras deste documento definem o comportamento esperado do Lastro. Quando uma regra ainda não estiver implementada, isso será indicado explicitamente para evitar confundir uma decisão de projeto com uma funcionalidade existente.

## 01 | A informação tem origem

Todo registro recebido deverá manter a referência à fonte e à importação que o originaram. Quando houver uma execução de varredura associada, essa relação também deverá ser preservada.

O conteúdo original não será substituído pelos valores normalizados. A aplicação poderá normalizar campos para comparação, mas deverá manter os dados recebidos disponíveis para consulta.

`observed_at` e `created_at` representam momentos diferentes. O primeiro indica quando a fonte observou a informação; o segundo, quando o Lastro a armazenou.

## 02 | Importar novamente não pode duplicar

O nome do arquivo não é identificador confiável. O hash do conteúdo permite identificar arquivos idênticos, mas não determina, por si só, se dois arquivos representam a mesma coleta.

Quando a fonte fornecer um identificador de execução, ele deverá ser utilizado para contextualizar a coleta. Sem esse identificador, o analista deverá escolher entre registrar uma nova coleta e reimportar dados já recebidos.

Uma reimportação não poderá duplicar observações aceitas. Uma nova coleta deverá criar novas observações, mesmo que o conteúdo seja idêntico.

Registros duplicados dentro do mesmo arquivo deverão ser identificados por ID da fonte ou fingerprint de conteúdo e contexto. O identificador de um registro da fonte deverá ser interpretado dentro do contexto da própria fonte, não como identificador global.

IP ou hostname iguais não são motivo suficiente para descartar registros.

Uma importação parcialmente válida poderá armazenar os registros aceitos e registrar separadamente os rejeitados. Uma nova tentativa não poderá duplicar os registros já processados.

## 03 | Correspondência não é decisão

O Lastro deverá avaliar atributos em conjunto. IP, hostname ou MAC isolados não determinam identidade.

A busca por candidatos deverá considerar exclusivamente observações associadas a decisões humanas confirmadas e ativas. Uma decisão será considerada ativa quando possuir `status = CONFIRMED` e `superseded_by_id IS NULL`. Avaliações automáticas anteriores não deverão ser utilizadas como confirmação de identidade nem como origem de novos candidatos.

A comparação de identidade deverá considerar hostname e MAC como identificadores principais. O IP poderá contribuir como evidência complementar, mas não deverá determinar identidade isoladamente.

A avaliação automática deverá distinguir:

| Classificação | Significado |
|---|---|
| `CONFIRMED` | Hostname e MAC correspondem, sem divergência entre esses identificadores |
| `PROBABLE` | Existe correspondência de hostname ou MAC, sem divergência no outro identificador principal disponível |
| `CONFLICTING` | Existe correspondência em um identificador principal e divergência em outro identificador principal disponível |

As regras de classificação deverão observar os seguintes critérios:

- Hostname e MAC correspondentes resultam em `CONFIRMED`, desde que não exista divergência entre esses identificadores
- Correspondência de apenas um identificador principal, sem divergência no outro, resulta em `PROBABLE`
- Correspondência de hostname com MAC divergente, ou correspondência de MAC com hostname divergente, resulta em `CONFLICTING`
- A ausência de um atributo não deverá ser interpretada como divergência
- Diferenças de IP deverão ser registradas como divergências de atributo, mas não determinarão sozinhas a classificação `CONFLICTING`
- Correspondência exclusiva de IP não será suficiente para gerar uma avaliação de identidade

Cada avaliação deverá registrar os atributos correspondentes, divergentes e indisponíveis para comparação, além dos motivos que sustentam sua classificação. Também deverá preservar a referência à observação candidata específica utilizada na comparação, além do ativo candidato.

Durante a importação CSV, cada nova observação válida deverá ser comparada com as observações candidatas vinculadas a decisões humanas confirmadas e ativas. Uma avaliação deverá ser gerada para cada par que atender aos critérios de correspondência. A geração e a persistência deverão ocorrer na mesma transação da importação. Reimportações de arquivos já reconhecidos não deverão gerar novas avaliações.

A classificação automática não equivale à decisão do analista. Uma avaliação deverá manter seus critérios e justificativas separados da decisão humana. A classificação `CONFIRMED` representa somente o resultado da comparação automática e não cria nem confirma uma decisão humana.

A decisão humana poderá ser `PENDING`, `CONFIRMED` ou `REJECTED`, sempre vinculada à observação e ao ativo candidato. uma classificação de avaliação não criará nem finalizará uma decisão humana.

O fluxo de decisões será disponibilizado pela API de reconciliação:

| Método | Endpoint | Responsabilidade |
|---|---|---|
| `GET` | `/reconciliation/observations/{observation_id}/assessments` | Consultar as avaliações automáticas de uma observação |
| `GET` | `/reconciliation/observations/{observation_id}/decisions` | Consultar as decisões e seu histórico |
| `POST` | `/reconciliation/decisions` | Registrar uma nova decisão |
| `PATCH` | `/reconciliation/decisions/{decision_id}` | Finalizar uma decisão pendente |

A criação de uma decisão deverá informar `observation_id` e `asset_id`. A justificativa será opcional nesse momento. Toda decisão recém-criada deverá começar com `status = PENDING`.

Uma decisão `PENDING` poderá permanecer sem justificativa. Para finalizá-la como `CONFIRMED` ou `REJECTED`, será obrigatória uma justificativa não vazia, com limite de 2.000 caracteres. Espaços em branco isolados não serão aceitos. Uma decisão finalizada não poderá ser alterada novamente.

Ao substituir uma associação confirmada, a finalização deverá utilizar `supersedes_decision_id` para identificar a decisão anterior. A substituição somente será aceita quando a nova decisão estiver sendo confirmada e a decisão anterior existir, pertencer à mesma observação, estiver confirmada e ainda não tiver sido substituída.

A justificativa e os demais dados da decisão anterior deverão permanecer preservados no histórico, sem serem sobrescritos. A substituição e a confirmação da nova decisão deverão ocorrer na mesma transação. Se a operação falhar, suas alterações deverão ser revertidas.

Uma observação poderá permanecer sem associação confirmada. Não deverá ser forçada a um ativo apenas para completar o cadastro.

Uma observação não poderá possuir duas associações confirmadas e vigentes. A correção de uma associação deverá preservar a decisão anterior e ocorrer em uma única transação.

## 04 | Ausência depende de cobertura

Não encontrar um ativo em uma coleta não comprova sua desativação. Não encontrar uma vulnerabilidade em um relatório não comprova sua correção.

Antes de registrar uma ausência como divergência, o Lastro deverá verificar se o escopo da coleta permite a comparação. Na primeira versão, somente escopos equivalentes e com cobertura suficiente poderão sustentar esse tipo de conclusão.

Coletas parciais ou falhas não poderão sustentar conclusões sobre áreas que não foram examinadas.

## 05 | Mudança não é necessariamente problema

Alterações de IP, hostname ou sistema operacional não deverão gerar ocorrência automaticamente. A aplicação deverá considerar o contexto e as observações anteriores.

Os tipos iniciais de ocorrência são:

- `ASSET_NOT_IN_INVENTORY`
- `ASSET_IDENTITY_CONFLICT`
- `ASSET_ATTRIBUTE_CHANGED`
- `ASSET_NOT_OBSERVED`
- `POSSIBLE_DUPLICATE_ASSET`
- `VULNERABILITY_STILL_PRESENT`
- `VULNERABILITY_NOT_OBSERVED`

Uma ocorrência deverá ter uma chave estável baseada no tipo e nos elementos envolvidos. A descrição textual não será usada como identificador.

Enquanto uma ocorrência permanecer aberta, novas evidências do mesmo problema deverão ser anexadas à ocorrência existente. Se o problema reaparecer após resolução, uma nova ocorrência poderá ser criada e relacionada à anterior.

Confiança e estado são conceitos separados. A confiança expressa a força dos indícios; o estado expressa o andamento da análise.

## 06 | Evidência precisa ser consultável

Toda evidência utilizada para sustentar uma ocorrência, decisão ou remediação deverá apontar para o registro de origem sempre que esse registro existir no Lastro.

A aplicação deverá permitir identificar a fonte, a importação, a execução relacionada, a observação e o conteúdo original.

Uma descrição digitada pelo analista poderá complementar a evidência, mas não deverá substituir a referência ao registro original.

## 07 | Remediação precisa de validação

Uma correção declarada não será considerada validada automaticamente.

O ciclo de remediação utilizará os estados:

| Estado | Significado |
|---|---|
| `DECLARED` | Correção informada |
| `IN_VALIDATION` | Evidências em análise |
| `VALIDATED` | Correção sustentada por evidências |
| `REJECTED` | Correção não confirmada |

Cada mudança de estado deverá preservar o estado anterior, o novo estado, a justificativa e a data.

A validação por nova varredura dependerá de cobertura suficiente do ativo e do escopo relevante. A ausência da vulnerabilidade em coleta parcial não comprova correção.

Se a vulnerabilidade voltar a aparecer depois da validação, a nova detecção deverá ser preservada e relacionada ao histórico anterior, sem reescrever a remediação já concluída.

## 08 | O histórico não é descartável

Decisões, observações, ocorrências, investigações, evidências e transições de estado deverão permanecer disponíveis enquanto forem necessárias para explicar uma conclusão.

Uma correção de informação deverá gerar novo registro ou transição. Não deverá apagar silenciosamente o estado anterior.

As exclusões deverão ser restritas quando puderem quebrar relações históricas ou eliminar evidências de uma investigação.

## 09 | Operação inicial

A primeira versão será local e destinada a um único analista. Não haverá autenticação, contas ou permissões por perfil.

A aplicação não executará remediações, não administrará agentes e não realizará varreduras indiscriminadas. Integrações de varredura serão limitadas a ambientes autorizados.

## 10 | Estado atual da implementação

As regras anteriores definem o comportamento esperado. O estado atual do código deve ser considerado separadamente:

| Área | Situação |
|---|---|
| Importação CSV | Implementada, com validação, normalização, preservação dos dados originais e registro de rejeições |
| Identificação de arquivo repetido | Implementada por hash do arquivo |
| Observações | Modelo e persistência implementados |
| Busca de candidatas | Implementada com base em decisões humanas confirmadas e ativas, utilizando hostname ou MAC |
| Comparação de observações | Implementada com hostname, MAC e IP |
| Classificações automáticas | `CONFIRMED`, `PROBABLE` e `CONFLICTING` implementadas na comparação |
| Identificação de conflitos | Implementada na comparação entre identificadores principais |
| Registro de atributos | Implementado para atributos correspondentes, divergentes e indisponíveis, com justificativas |
| Persistência de avaliações | Geração e persistência automáticas integradas à importação CSV, com registro da observação candidata utilizada |
| Decisões humanas | Modelo, estados, preservação de histórico e API de consulta, criação e finalização implementados e testados; interface ainda pendente |
| Identificação automática de ocorrências | Ainda não implementada |
| Investigações | Planejadas |
| Remediações | Planejadas |

A evolução da implementação deverá respeitar as regras deste documento. Uma funcionalidade somente deverá ser apresentada como concluída quando seu comportamento estiver efetivamente implementado e testado.

---

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | REGRAS DE NEGÓCIO | 0.8</sub>