# LASTRO
### Requisitos e comportamento da aplicação

> O registro mostra o que foi encontrado. O histórico ajuda a entender o que aconteceu.

`DOCUMENTAÇÃO` | `REQUISITOS` | `VERSÃO 0.4`

---

## 01 | Ponto de partida

Inventários, ferramentas de descoberta e scanners descrevem partes de uma infraestrutura. Cada um registra o que conseguiu observar, a partir de seus próprios critérios e em determinado momento.

O problema começa quando essas informações não coincidem.

Um equipamento aparece em uma ferramenta, mas não no inventário. Um endereço IP passa a identificar outro dispositivo. Uma vulnerabilidade continua presente depois de uma correção declarada. Um ativo desaparece de uma coleta, embora ninguém tenha confirmado sua desativação.

O **Lastro** reúne esses registros para investigar diferenças, acompanhar mudanças e preservar as evidências que sustentam cada conclusão.

Não pretende substituir as ferramentas que produzem os dados. Seu papel começa depois da coleta: entender de onde veio uma informação, compará-la com outras e mostrar o que pode ou não ser concluído a partir delas.

## 02 | O caminho de um registro

O funcionamento parte de uma sequência: receber informações, preservar sua origem, comparar observações e permitir que o analista examine os resultados.

```mermaid
flowchart TD
    A["Fontes de dados"] --> B["Importação"]
    B --> C["Observações"]
    C --> D["Reconciliação"]
    D --> E["Ocorrências"]
    E --> F["Investigação"]
    F --> G["Conclusão e histórico"]
```

Cada etapa precisa manter sua relação com a anterior. Uma ocorrência não pode perder a referência à observação que a originou, assim como uma decisão de reconciliação não pode existir sem indicar quais registros foram comparados.

### 2.1 | Receber sem perder a origem

A primeira versão aceitará arquivos CSV e JSON provenientes de fontes cadastradas. A interpretação dependerá de estruturas conhecidas e previamente definidas para cada tipo de dado. A aplicação não deverá presumir que qualquer arquivo CSV ou JSON possui um formato reconhecível.

Cada importação deverá registrar a fonte, o nome do arquivo, seu hash SHA-256, o horário de processamento, o estado, as quantidades de registros recebidos, processados e rejeitados e os detalhes dos erros.

Os estados de processamento serão:

| Estado | Significado |
|---|---|
| `PENDING` | Aguardando processamento |
| `PROCESSING` | Em processamento |
| `COMPLETED` | Concluído sem erros |
| `COMPLETED_WITH_ERRORS` | Concluído com registros rejeitados |
| `FAILED` | Processamento não concluído |

A validação não deverá impedir o aproveitamento dos registros válidos quando apenas parte do arquivo apresentar problemas. Os registros rejeitados deverão manter o motivo da rejeição. Uma nova tentativa de processamento não poderá duplicar observações já aceitas.

**Uma importação repetida não é necessariamente uma nova coleta.**

O hash identifica o conteúdo, mas não determina quando os dados foram coletados. Se a mesma ferramenta produzir arquivos idênticos em dias diferentes, eles ainda poderão representar observações distintas.

Quando a fonte fornecer um identificador de execução, ele deverá ser preservado. Na ausência desse identificador, o analista deverá decidir se o arquivo representa uma nova coleta ou uma reimportação. O Lastro deverá apresentar possíveis repetições para comparação, sem tomar essa decisão sozinho.

A reimportação deverá ser idempotente. Uma nova coleta deverá gerar novas observações, mesmo quando os dados forem iguais aos anteriores.

### 2.2 | A observação não é o ativo

Um registro recebido representa o que uma fonte informou. Ele não representa, automaticamente, um equipamento já conhecido.

O Lastro deverá comparar os atributos disponíveis para avaliar possíveis correspondências. Entre eles estão hostname, endereço IP, endereço MAC, sistema operacional, identificadores específicos da fonte e histórico de observações.

Nenhum atributo isolado deverá ser utilizado como identificação definitiva. A avaliação deverá considerar a combinação dos identificadores disponíveis e preservar as informações que sustentam o resultado.

As classificações obedecerão aos seguintes critérios:

| Classificação | Critério |
|---|---|
| `CONFIRMED` | Hostname e MAC correspondem, sem divergência nesses identificadores principais |
| `PROBABLE` | Hostname ou MAC corresponde e não há divergência no outro identificador principal disponível |
| `CONFLICTING` | Há correspondência em um identificador principal e divergência no outro, quando ambos estão disponíveis |

A divergência de endereço IP deverá ser registrada como divergência de atributo, mas não determinará sozinha uma classificação `CONFLICTING`. Endereços IP podem mudar ou ser reutilizados.

Atributos ausentes deverão ser tratados como indisponíveis, não como divergências. A ausência de informação não constitui evidência de incompatibilidade.

As justificativas de cada avaliação deverão permitir identificar:

- Atributos correspondentes
- Atributos divergentes
- Atributos indisponíveis
- Explicação dos critérios que sustentaram a classificação

Essa classificação representa a avaliação dos dados, não uma decisão humana. Uma correspondência provável poderá ser confirmada, rejeitada ou mantida pendente pelo analista. Cada decisão deverá registrar resultado, justificativa e data.

A busca por candidatos deverá considerar observações associadas a decisões humanas confirmadas e vigentes. Avaliações automáticas anteriores não deverão ser utilizadas como confirmação de identidade nem como origem de novos candidatos.

O modelo `ReconciliationAssessment` deverá manter a observação analisada, o ativo candidato, a classificação, as justificativas e a data da avaliação, de forma independente das decisões humanas.

Na implementação atual, a comparação inicial utiliza hostname, MAC e IP e retorna as classificações `CONFIRMED` e `PROBABLE`. A busca de candidatos considera hostname e MAC, sem utilizar IP isoladamente. A classificação `CONFLICTING`, o registro estruturado dos atributos correspondentes, divergentes e indisponíveis e a integração da geração e persistência automática das avaliações ao fluxo de importação ainda não estão implementados.

> **Não encontrar uma correspondência não significa encontrar um ativo novo.** Uma observação poderá permanecer sem associação confirmada até que existam elementos suficientes.

Se uma associação confirmada precisar ser corrigida, a decisão anterior deverá permanecer no histórico. A nova decisão deverá apontar para a anterior, sem apagar ou sobrescrever o que já aconteceu.

Uma observação não poderá possuir mais de uma associação confirmada e vigente ao mesmo tempo.

### 2.3 | O que muda entre uma coleta e outra

As observações precisam ser comparáveis sem perder seus valores originais.

O Lastro manterá o conteúdo recebido e os valores normalizados em campos separados. Hostnames poderão ser convertidos para um padrão de comparação, endereços IP deverão ser validados e representados de forma canônica, e endereços MAC deverão seguir uma representação consistente.

A normalização não poderá modificar a evidência original.

Também serão mantidos dois momentos distintos:

- `observed_at`: quando a fonte observou a informação
- `created_at`: quando o registro foi armazenado no Lastro

Essa diferença permite reconstruir a sequência dos acontecimentos sem confundir o tempo da coleta com o tempo de processamento.

## 03 | Quando uma diferença vira ocorrência

Nem toda alteração representa um problema. Um endereço IP pode mudar legitimamente, um hostname pode ser atualizado e uma ferramenta pode deixar de encontrar um equipamento por limitações da própria coleta.

O Lastro deverá identificar divergências relevantes sem transformar qualquer mudança em alerta.

| Tipo | Situação identificada |
|---|---|
| `ASSET_NOT_IN_INVENTORY` | Ativo descoberto sem correspondência confirmada no inventário |
| `ASSET_IDENTITY_CONFLICT` | Conflito entre atributos de identificação |
| `ASSET_ATTRIBUTE_CHANGED` | Alteração relevante entre observações |
| `ASSET_NOT_OBSERVED` | Ativo não encontrado em coleta comparável |
| `POSSIBLE_DUPLICATE_ASSET` | Registros possivelmente referentes ao mesmo ativo |
| `VULNERABILITY_STILL_PRESENT` | Vulnerabilidade encontrada após correção declarada |
| `VULNERABILITY_NOT_OBSERVED` | Vulnerabilidade não encontrada em coleta com cobertura adequada |

Um finding deverá manter seu tipo, descrição, chave de identificação e datas de detecção e resolução. A avaliação dos indícios deverá considerar o grau de confiança, sem tratá-lo como um campo já existente no modelo atual.

Os estados implementados para findings são `OPEN`, `RESOLVED` e `DISMISSED`. O modelo atual não possui estados intermediários de investigação ou confirmação.

| Estado | Uso |
|---|---|
| `OPEN` | Aguardando análise |
| `RESOLVED` | Problema resolvido |
| `DISMISSED` | Identificação descartada |

A mesma divergência não deverá gerar uma ocorrência duplicada a cada nova importação. Enquanto permanecer em aberto, novas evidências deverão ser associadas ao registro existente.

Se o problema reaparecer depois de resolvido ou descartado, um novo finding poderá ser criado e relacionado ao anterior por meio de `recurrence_of_id`.

### 3.1 | A ausência precisa de contexto

Uma coleta representa apenas aquilo que a ferramenta conseguiu examinar.

Por isso, cada execução de varredura deverá registrar sua fonte, início, término, situação e escopo. Uma execução poderá ser concluída, parcial ou falha.

A comparação entre execuções dependerá da compatibilidade dos escopos. Na primeira versão, a ausência só poderá sustentar uma conclusão quando os escopos forem equivalentes e houver cobertura suficiente para a análise.

> Um equipamento não encontrado em uma coleta parcial não pode ser tratado como desativado. Uma vulnerabilidade ausente em um relatório não pode ser considerada corrigida sem evidência de que o ativo e o escopo relevante foram examinados.

O Lastro deverá indicar quando os dados disponíveis não permitem concluir se houve mudança, ausência ou resolução.

## 04 | Investigar é conseguir voltar à origem

Uma ocorrência identifica algo que merece atenção. A investigação reúne os registros necessários para compreender o que aconteceu.

As investigações serão criadas manualmente pelo analista. Cada uma poderá reunir várias ocorrências, e uma ocorrência poderá participar de mais de uma investigação.

Cada investigação deverá conter título, estado, anotações e datas de criação e atualização.

A interface deverá permitir navegar entre a ocorrência e suas evidências, consultar os registros originais e acompanhar as decisões tomadas durante a análise.

O caminho de consulta deverá preservar, quando aplicável, a fonte de dados, a importação de origem, a execução de varredura, a observação original, os valores normalizados, as avaliações de correspondência, as decisões do analista, as ocorrências relacionadas e o histórico de alterações.

As evidências deverão manter referências aos registros que as originaram. Não será suficiente armazenar apenas uma descrição textual sem permitir identificar sua procedência.

A interface deverá priorizar a leitura dessas relações. Gráficos, indicadores e resumos poderão existir quando ajudarem a investigação, mas não serão o centro da aplicação.

## 05 | Vulnerabilidades não terminam na declaração de correção

Uma vulnerabilidade poderá ser identificada em diferentes execuções de varredura. Cada detecção deverá permanecer registrada, sem substituir as anteriores.

O cadastro da vulnerabilidade contém CVE, descrição, versão CVSS, pontuação, severidade, fonte e data de atualização. A fonte é obrigatória, e a pontuação CVSS, quando informada, deve estar entre 0 e 10. Quando disponível, o Lastro poderá complementar esses dados por meio do NVD, preservando a origem das informações.

A pontuação CVSS não será tratada como prioridade definitiva. A avaliação depende também do ativo afetado, da exposição e do contexto da ocorrência.

### 5.1 | O ciclo de remediação

| Estado | Significado |
|---|---|
| `DECLARED` | Correção informada, ainda não validada |
| `IN_VALIDATION` | Evidências em análise |
| `VALIDATED` | Correção sustentada por evidências |
| `REJECTED` | Correção não confirmada |

Uma remediação deverá relacionar o ativo, a vulnerabilidade, a descrição da correção, seu estado e as datas relevantes.

As mudanças de estado deverão manter histórico, incluindo estado anterior, novo estado, justificativa e data. As evidências utilizadas na validação deverão apontar para os registros de origem.

Uma nova varredura poderá sustentar a validação desde que tenha examinado o ativo e o escopo relevante. A simples ausência da vulnerabilidade em um relatório não será suficiente.

Se a vulnerabilidade reaparecer após uma correção validada, o Lastro deverá registrar uma nova detecção e preservar o histórico da remediação anterior.

## 06 | O passado não será sobrescrito

O estado atual de um ativo ou de uma ocorrência não conta toda a história.

Observações, decisões de associação, ocorrências, investigações e remediações deverão preservar as relações necessárias para reconstruir o que aconteceu ao longo do tempo.

Uma decisão corrigida deverá gerar uma nova decisão. Uma mudança de estado deverá gerar um registro histórico. Uma nova detecção deverá permanecer separada das anteriores.

A integridade dessas informações será protegida por chaves estrangeiras, restrições de unicidade e regras de exclusão compatíveis com a preservação das evidências.

Registros não poderão ser removidos quando isso comprometer decisões, investigações ou a rastreabilidade de uma conclusão.

## 07 | Ambiente de execução

O Lastro será uma aplicação local, executada em Windows ou Linux, sem dependência de hospedagem paga ou infraestrutura em nuvem para suas funções principais.

| Camada | Tecnologia |
|---|---|
| Interface | React, TypeScript e Vite |
| API | Python e FastAPI |
| Persistência | PostgreSQL |
| ORM e validação | SQLAlchemy e Pydantic |
| Migrações | Alembic |
| Ambiente | Docker e Docker Compose |
| Testes da API | Pytest |
| Testes da interface | Vitest |
| Contrato da API | OpenAPI |

A interface consumirá uma API REST local. Os dados deverão permanecer disponíveis após reinicializações, e erros de importação ou validação deverão ser apresentados de maneira compreensível.

Integrações com fontes externas, como o NVD, não poderão comprometer os registros já armazenados quando estiverem indisponíveis.

A primeira versão será utilizada por um único analista. Não haverá autenticação, cadastro de contas, gestão de usuários ou permissões por perfil nessa etapa.

## 08 | Limites desta versão

O Lastro receberá e analisará informações produzidas por ferramentas autorizadas. Não será responsável por administrar agentes, executar correções nos equipamentos ou substituir ferramentas de descoberta e varredura.

Uma eventual integração com Nmap ficará restrita a ambientes de laboratório e alvos autorizados.

Também não fazem parte desta definição inicial: operação em nuvem, gestão de usuários e permissões, remediação automatizada, resposta automática a incidentes, priorização avançada de risco ou integrações diretas com ferramentas ainda não definidas.

A possibilidade de integração futura não significa que ela já esteja implementada. Cada nova fonte deverá ter seu formato e comportamento definidos antes de ser incorporada.

## 09 | Decisões que dependem da implementação

Alguns detalhes precisam ser validados com arquivos reais e testes de comportamento.

| Decisão | O que falta definir |
|---|---|
| Fontes iniciais | Ferramentas e formatos suportados na primeira versão |
| Escopo das varreduras | Representação de IPs, CIDRs e listas de alvos |
| Reconciliação | Critérios mínimos para cada classificação e identificação de conflitos |
| NVD | Política de consulta e atualização dos dados |
| Importação | Tratamento específico de erros por formato |

Até que essas decisões sejam concluídas, o comportamento deverá ser conservador. O Lastro deverá preservar o que recebeu, indicar o que não conseguiu determinar e evitar conclusões que as evidências não sustentem.

---

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | REQUISITOS | 0.4</sub>

<sub>Documento em consolidação. Os comportamentos descritos representam decisões de projeto, não funcionalidades já implementadas ou testadas.</sub>