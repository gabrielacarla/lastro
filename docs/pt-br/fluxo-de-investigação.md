# LASTRO
### Fluxo de investigação

`DOCUMENTAÇÃO` | `FLUXO DE INVESTIGAÇÃO` | `VERSÃO 0.5`

---

## 01 | A investigação começa antes da ocorrência

Uma análise confiável depende de saber o que foi recebido, de qual fonte veio e em que contexto. Por isso, o percurso começa na importação dos dados, antes da identificação de divergências.

O fluxo abaixo apresenta o percurso previsto para o Lastro. Ele diferencia as etapas já implementadas daquelas que ainda dependem de integração ou desenvolvimento.

```mermaid
flowchart TD
    A["Selecionar fonte e arquivo"] --> B["Validar estrutura"]
    B --> C{"Arquivo válido?"}
    C -->|Não| D["Registrar falha ou rejeições"]
    C -->|Sim| E["Calcular hash e verificar repetição"]
    E --> F["Registrar importação"]
    F --> G["Preservar observações aceitas"]
    G --> I["Buscar observações candidatas"]
    I --> J["Comparar atributos disponíveis"]
    J --> K["Gerar avaliações automáticas"]
    K --> H["Consultar resultado da importação"]
    K -.-> L["Analisar e decidir associação"]
    L -.-> M["Identificar divergências"]
    M -.-> N["Criar ou atualizar ocorrência"]
    N -.-> O["Abrir investigação"]
    O -.-> P["Examinar evidências"]
    P -.-> Q["Registrar conclusão e histórico"]
```

As etapas contínuas representam o fluxo de importação e geração de avaliações automáticas já implementado. As etapas tracejadas representam atividades que ainda dependem de desenvolvimento ou integração, como a decisão humana sobre as associações e as etapas posteriores da investigação.

## 02 | Recebimento e validação

O analista seleciona uma fonte de dados e envia um arquivo CSV. O Lastro valida o formato e os campos conhecidos, calcula o hash do arquivo e processa os registros.

Registros válidos podem ser armazenados mesmo quando outros registros do mesmo arquivo são rejeitados. As rejeições devem preservar os motivos que impediram o processamento.

O processamento normaliza os campos conhecidos, preserva os dados originais e registra o resultado da importação. O controle de duplicidade utiliza o hash do arquivo.

A importação CSV já está implementada, incluindo validação, normalização, preservação dos dados originais, registro de rejeições e identificação de arquivos repetidos.

A importação de JSON ainda não está implementada.

## 03 | Observações e reconciliação

Cada registro aceito gera uma observação vinculada à fonte e ao lote de importação. A observação preserva os atributos normalizados, os dados originais e o horário informado pela origem.

A busca de observações candidatas considera exclusivamente observações associadas a decisões humanas confirmadas e ativas. Uma decisão é considerada ativa quando possui `status = CONFIRMED` e `superseded_by_id IS NULL`. Avaliações automáticas anteriores não são utilizadas como confirmação de identidade nem como origem de novos candidatos.

A busca utiliza hostname ou MAC para localizar possíveis correspondências. O endereço IP, isoladamente, não é suficiente para identificar um ativo. As observações candidatas são agrupadas por ativo, permitindo consultar registros históricos relacionados.

A comparação entre observações considera hostname e MAC como identificadores principais e IP como atributo complementar. É necessário que exista correspondência em pelo menos um dos identificadores principais para produzir uma avaliação.

As classificações implementadas são:

| Classificação | Critério |
|---|---|
| `CONFIRMED` | Hostname e MAC correspondem, sem divergência entre esses identificadores |
| `PROBABLE` | Existe correspondência em um identificador principal, enquanto o outro identificador principal está indisponível |
| `CONFLICTING` | Existe correspondência em um identificador principal e divergência no outro identificador principal disponível |

A ausência de um atributo não é considerada divergência. Diferenças de IP são registradas como divergências de atributo, mas não determinam sozinhas a classificação `CONFLICTING`. Uma correspondência exclusiva de IP não gera avaliação.

Cada comparação registra três grupos de informações:

- `matching_attributes`: atributos que apresentam correspondência entre as observações
- `divergent_attributes`: atributos disponíveis que apresentam valores diferentes
- `unavailable_attributes`: atributos ausentes em pelo menos uma das observações e indisponíveis para comparação

Cada atributo registrado inclui uma descrição que explica o motivo de sua classificação. Esses dados compõem as razões da avaliação e são armazenados em estrutura JSON.

A comparação não utiliza o sistema operacional ou o horário de observação como critérios de classificação.

O modelo `ReconciliationAssessment` permite armazenar a classificação, as razões da avaliação, a observação analisada, o ativo candidato, a observação candidata específica utilizada na comparação e o horário da avaliação.

Durante a importação CSV, cada nova observação válida é comparada com as observações candidatas vinculadas a decisões humanas confirmadas e ativas. Uma avaliação é gerada para cada par que atende aos critérios de correspondência. A geração e a persistência das avaliações ocorrem na mesma transação da importação. Reimportações de arquivos já reconhecidos não geram novas avaliações.

O modelo `ReconciliationDecision` mantém as decisões humanas separadas das avaliações automáticas. Ele registra o status, a justificativa, a data da decisão e a eventual substituição de uma decisão anterior.

A interface e o fluxo de decisão pelo analista ainda não foram implementados. Quando desenvolvidos, deverão permitir consultar as avaliações automáticas, comparar atributos, consultar os dados originais e preservar o histórico das associações. A classificação automática `CONFIRMED` não cria nem confirma uma decisão humana.

## 04 | Identificação da divergência

Após a reconciliação, o Lastro deverá avaliar se existe uma situação que merece acompanhamento.

Uma mudança isolada de IP não deverá ser tratada automaticamente como problema. Divergências em atributos de identidade precisam ser avaliadas considerando quais informações estão disponíveis e a confiabilidade da correspondência.

A ausência de um ativo só poderá ser avaliada quando o escopo e a cobertura das coletas permitirem uma comparação válida. Da mesma forma, a ausência de uma vulnerabilidade em um relatório posterior não comprova sua correção sem evidências suficientes.

Quando uma divergência já possuir uma ocorrência aberta, novas evidências deverão ser associadas a ela. Se uma situação resolvida voltar a ocorrer, uma nova ocorrência poderá ser criada com referência ao histórico anterior.

Os modelos de achados e suas associações com observações já existem. Entretanto, as regras automáticas de identificação, criação e atualização de ocorrências ainda não estão implementadas.

## 05 | Investigação

A investigação deverá reunir ocorrências relacionadas e permitir que o analista registre o contexto, as análises realizadas e as conclusões.

A interface deverá permitir percorrer as relações entre ocorrências, observações, fontes, importações, execuções de coleta e decisões de reconciliação.

Anotações complementam os registros, mas não substituem as evidências de origem. O encerramento de uma investigação não deverá apagar ocorrências, observações ou decisões anteriores.

As entidades de investigação e o fluxo correspondente ainda não foram implementados.

## 06 | Validação de remediação

Quando uma correção for declarada, o analista deverá poder registrar uma remediação associada ao ativo e à vulnerabilidade.

A remediação deverá preservar o estado declarado, as evidências utilizadas na validação, o resultado e a justificativa do analista.

Uma nova coleta poderá fornecer evidência de correção, desde que sua cobertura seja suficiente para sustentar essa conclusão.

Se a vulnerabilidade aparecer novamente, o Lastro deverá registrar a nova detecção sem apagar o histórico da remediação anterior.

O modelo e o fluxo de remediação ainda estão planejados.

## 07 | O que a interface precisa tornar visível

Durante uma investigação, o analista deverá conseguir responder:

- Qual informação originou a divergência?
- Qual ferramenta produziu o registro?
- Quando a informação foi observada e importada?
- Quais atributos foram comparados?
- Quais valores foram normalizados e quais eram os valores originais?
- A correspondência foi avaliada automaticamente ou decidida pelo analista?
- Qual era o escopo da coleta?
- Quais evidências sustentam a ocorrência?
- O que mudou desde a última análise?
- Existe uma ocorrência anterior relacionada?

Se os dados não permitirem responder a uma dessas perguntas, a interface deverá mostrar essa limitação em vez de sugerir uma conclusão.

---

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | FLUXO DE INVESTIGAÇÃO | 0.5</sub>