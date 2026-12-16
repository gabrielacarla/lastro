# LASTRO
### Fluxo de investigação

`DOCUMENTAÇÃO` | `FLUXO DE INVESTIGAÇÃO` | `VERSÃO 0.2`

---

## 01 | A investigação começa antes da ocorrência

Uma análise confiável depende de saber o que foi recebido e em que contexto. Por isso, o percurso começa na importação e não na tela de ocorrências.

O fluxo abaixo representa o percurso previsto para o Lastro. Algumas etapas já possuem implementação no back-end, enquanto outras ainda dependem de integração ou desenvolvimento.

```mermaid
flowchart TD
    A["Selecionar fonte e arquivo"] --> B["Validar estrutura"]
    B --> C{"Arquivo reconhecido?"}
    C -->|Não| D["Registrar falha ou rejeições"]
    C -->|Sim| E["Verificar repetição"]
    E --> F{"Nova coleta ou reimportação?"}
    F -->|Reimportação| G["Evitar duplicação"]
    F -->|Nova coleta| H["Criar observações"]
    G --> I["Consultar resultado"]
    H --> I
    I --> J["Buscar observações candidatas"]
    J --> K["Comparar atributos disponíveis"]
    K --> L["Registrar avaliação automática"]
    L --> M["Analisar e decidir associação"]
    M --> N["Identificar divergências"]
    N --> O["Criar ou atualizar ocorrência"]
    O --> P["Abrir investigação"]
    P --> Q["Examinar evidências"]
    Q --> R["Registrar conclusão e histórico"]
```

## 02 | Recebimento e validação

O analista seleciona a fonte e o arquivo. O Lastro identifica o formato conhecido, valida a estrutura e calcula o hash do conteúdo.

Se o arquivo já tiver sido importado, a aplicação deverá apresentar a importação anterior para comparação. Quando não houver identificador de execução que permita reconhecer a coleta, a decisão entre reimportação e nova coleta será do analista.

Registros inválidos deverão ser acompanhados de motivos específicos. Registros válidos poderão seguir para armazenamento mesmo quando outros forem rejeitados.

A importação CSV de inventário já possui validação, normalização, preservação dos dados originais, registro de rejeições e controle de reimportação.

## 03 | Observações e reconciliação

Cada registro aceito gera uma observação preservada com sua origem e horário de observação.

A busca inicial de candidatas considera observações associadas a decisões humanas confirmadas e ativas. A busca utiliza hostname e MAC quando disponíveis; o endereço IP, isoladamente, não é suficiente para identificar um ativo.

A comparação inicial considera hostname, MAC e IP. As correspondências identificadas são classificadas como confirmadas ou prováveis, conforme os atributos coincidentes. A identificação de correspondências conflitantes ainda não está implementada.

O modelo `ReconciliationAssessment` já permite armazenar a classificação automática, as razões da avaliação e o momento em que ela ocorreu. Entretanto, a geração e a persistência automática dessas avaliações ainda não estão integradas ao fluxo de importação.

A classificação automática não altera sozinha a associação definitiva. A decisão humana deverá permanecer separada, registrando o status, a justificativa e a data. O fluxo de decisão na aplicação ainda está pendente.

A interface deverá permitir comparar os atributos lado a lado e consultar os dados originais da fonte. Uma associação anterior corrigida continuará visível no histórico.

## 04 | Identificação da divergência

Após a reconciliação, o Lastro deverá avaliar se existe uma situação que merece acompanhamento.

Uma mudança isolada de IP ou hostname não deverá ser tratada automaticamente como problema. Uma ausência só poderá ser avaliada quando o escopo das coletas permitir comparação. Uma vulnerabilidade ausente em relatório posterior dependerá da cobertura do ativo e do escopo relevante.

Se já existir uma ocorrência aberta para a mesma divergência, novas evidências deverão ser associadas a ela. Se a ocorrência anterior estiver resolvida e o problema voltar, uma nova ocorrência poderá ser criada com referência à anterior.

As regras automáticas de identificação e atualização de findings ainda estão pendentes.

## 05 | Investigação

A investigação é criada manualmente. O analista escolhe as ocorrências relacionadas e registra o contexto da análise.

A tela de investigação deverá permitir percorrer as relações entre ocorrências, observações, fontes, importações, execuções e decisões. Anotações complementam os registros, mas não substituem as evidências de origem.

O encerramento da investigação não deverá apagar as ocorrências nem suas evidências. O histórico precisa continuar consultável.

As entidades de investigação e sua interface ainda não foram implementadas.

## 06 | Validação de remediação

Quando uma correção for declarada, o analista poderá registrar uma remediação associada ao ativo e à vulnerabilidade.

A remediação começa como declarada e poderá seguir para validação. Uma nova coleta poderá fornecer evidência, desde que sua cobertura seja suficiente. O resultado e a justificativa deverão permanecer no histórico.

Se a vulnerabilidade aparecer novamente, o Lastro registra a nova detecção. A remediação anterior não será apagada nem alterada para esconder a recorrência.

O modelo e o fluxo de remediação ainda estão planejados.

## 07 | O que a interface precisa tornar visível

Durante uma investigação, o analista deverá conseguir responder:

- Qual informação originou a divergência?
- Qual ferramenta produziu o registro?
- Quando a informação foi observada e importada?
- Quais atributos foram comparados?
- O que foi normalizado e qual era o valor original?
- A correspondência foi automática ou decidida pelo analista?
- Qual era o escopo da coleta?
- Quais evidências sustentam a ocorrência?
- O que mudou desde a última análise?
- Existe uma ocorrência anterior relacionada?

Se os dados não permitirem responder a uma dessas perguntas, a interface deverá mostrar essa limitação em vez de sugerir uma conclusão.

---

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | FLUXO DE INVESTIGAÇÃO | 0.2</sub>