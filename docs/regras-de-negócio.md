# LASTRO
### Regras de negócio

`DOCUMENTAÇÃO` | `REGRAS DE NEGÓCIO` | `VERSÃO 0.2`

---

## 01 | A informação tem origem

Todo registro recebido deverá manter a referência à fonte e à importação que o originaram. Quando houver uma execução de varredura associada, essa relação também deverá ser preservada.

O conteúdo original não será substituído pelos valores normalizados. A aplicação poderá normalizar campos para comparação, mas deverá manter os dados recebidos disponíveis para consulta.

`observed_at` e `created_at` representam momentos diferentes. O primeiro indica quando a fonte observou a informação; o segundo, quando o Lastro a armazenou.

## 02 | Importar novamente não pode duplicar

O nome do arquivo não é identificador confiável. O hash SHA-256 identifica o conteúdo, mas não determina se dois arquivos representam a mesma coleta.

Quando a fonte fornecer um identificador de execução, ele deverá ser utilizado para contextualizar a coleta. Sem esse identificador, o analista deverá escolher entre registrar uma nova coleta e reimportar dados já recebidos.

Uma reimportação não poderá duplicar observações aceitas. Uma nova coleta deverá criar novas observações, mesmo que o conteúdo seja idêntico.

Registros duplicados dentro do mesmo arquivo deverão ser identificados por ID da fonte ou fingerprint de conteúdo e contexto. O identificador de um registro da fonte deverá ser interpretado dentro do contexto da própria fonte, não como identificador global.

IP ou hostname iguais não são motivo suficiente para descartar registros.

Uma importação parcialmente válida poderá armazenar os registros aceitos e registrar separadamente os rejeitados. Uma nova tentativa não poderá duplicar os registros já processados.

## 03 | Correspondência não é decisão

O Lastro deverá avaliar atributos em conjunto. IP, hostname ou MAC isolados não determinam identidade.

A busca por candidatos deverá considerar observações associadas a decisões humanas confirmadas e vigentes. Avaliações automáticas anteriores não deverão ser utilizadas como confirmação de identidade nem como origem de novos candidatos.

A avaliação automática deverá distinguir:

| Classificação | Significado |
|---|---|
| `CONFIRMED` | Evidências suficientes para sustentar correspondência |
| `PROBABLE` | Indícios favoráveis, ainda insuficientes |
| `CONFLICTING` | Atributos incompatíveis ou conflitantes |

A classificação automática não equivale à decisão do analista. Uma avaliação deverá manter seus critérios e justificativas separados da decisão humana.

A decisão humana poderá ser `PENDING`, `CONFIRMED` ou `REJECTED`, sempre vinculada à observação e ao ativo candidato.

Uma observação poderá permanecer sem associação confirmada. Não deverá ser forçada a um ativo apenas para completar o cadastro.

Uma observação não poderá possuir duas associações confirmadas e vigentes. A correção de uma associação deverá preservar a decisão anterior e ocorrer em uma única transação.

Na implementação atual, a comparação inicial utiliza hostname, MAC e IP como evidências. A busca de candidatos considera hostname e MAC, sem utilizar IP isoladamente. As classificações `CONFIRMED` e `PROBABLE` estão implementadas; a identificação de conflitos ainda precisa ser desenvolvida.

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

---

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | REGRAS DE NEGÓCIO | 0.2</sub>