# LASTRO
### Fluxo de investigação

`DOCUMENTAÇÃO` | `FLUXO DE INVESTIGAÇÃO` | `VERSÃO 0.1`

---

## 01 | A investigação começa antes da ocorrência

Uma análise confiável depende de saber o que foi recebido e em que contexto. Por isso, o percurso começa na importação e não na tela de ocorrências.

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
    I --> J["Avaliar correspondências"]
    J --> K["Registrar decisão"]
    K --> L["Identificar divergências"]
    L --> M["Criar ou atualizar ocorrência"]
    M --> N["Abrir investigação"]
    N --> O["Examinar evidências"]
    O --> P["Registrar conclusão e histórico"]
```

## 02 | Recebimento e validação

O analista seleciona a fonte e o arquivo. O Lastro identifica o formato conhecido, valida a estrutura e calcula o hash do conteúdo.

Se o arquivo já tiver sido importado, a aplicação deverá apresentar a importação anterior para comparação. Quando não houver identificador de execução que permita reconhecer a coleta, a decisão entre reimportação e nova coleta será do analista.

Registros inválidos deverão ser acompanhados de motivos específicos. Registros válidos poderão seguir para armazenamento mesmo quando outros forem rejeitados.

## 03 | Observações e reconciliação

Cada registro aceito gera uma observação preservada com sua origem e horário de observação.

O Lastro compara os atributos disponíveis com ativos conhecidos. A avaliação pode resultar em correspondência confirmada, provável ou conflitante. Essa classificação não altera sozinha a associação definitiva.

Quando a avaliação depender de análise humana, o analista poderá confirmar, rejeitar ou manter pendente a associação. A decisão deverá registrar justificativa e data.

A interface deverá permitir comparar os atributos lado a lado e consultar os dados originais da fonte. Uma associação anterior corrigida continuará visível no histórico.

## 04 | Identificação da divergência

Após a reconciliação, o Lastro avalia se existe uma situação que merece acompanhamento.

Uma mudança isolada de IP ou hostname não deverá ser tratada automaticamente como problema. Uma ausência só poderá ser avaliada quando o escopo das coletas permitir comparação. Uma vulnerabilidade ausente em relatório posterior dependerá da cobertura do ativo e do escopo relevante.

Se já existir uma ocorrência aberta para a mesma divergência, novas evidências deverão ser associadas a ela. Se a ocorrência anterior estiver resolvida e o problema voltar, uma nova ocorrência poderá ser criada com referência à anterior.

## 05 | Investigação

A investigação é criada manualmente. O analista escolhe as ocorrências relacionadas e registra o contexto da análise.

A tela de investigação deverá permitir percorrer as relações entre ocorrências, observações, fontes, importações, execuções e decisões. Anotações complementam os registros, mas não substituem as evidências de origem.

O encerramento da investigação não deverá apagar as ocorrências nem suas evidências. O histórico precisa continuar consultável.

## 06 | Validação de remediação

Quando uma correção for declarada, o analista poderá registrar uma remediação associada ao ativo e à vulnerabilidade.

A remediação começa como declarada e poderá seguir para validação. Uma nova coleta poderá fornecer evidência, desde que sua cobertura seja suficiente. O resultado e a justificativa deverão permanecer no histórico.

Se a vulnerabilidade aparecer novamente, o Lastro registra a nova detecção. A remediação anterior não será apagada nem alterada para esconder a recorrência.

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

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | FLUXO DE INVESTIGAÇÃO | 0.1</sub>