# LASTRO
### Arquitetura da aplicação

`DOCUMENTAÇÃO` | `ARQUITETURA` | `VERSÃO 0.3`

---

## 01 | Direção arquitetural

O Lastro adota a arquitetura de monólito modular. A aplicação compartilha um único back-end, um banco PostgreSQL e, futuramente, uma interface web. Os módulos mantêm responsabilidades e limites explícitos, sem exigir processos ou serviços independentes.

Essa abordagem atende ao escopo atual do projeto, que prioriza a operação local por um único analista. Não há necessidade de distribuir prematuramente a aplicação, introduzir filas distribuídas ou depender de infraestrutura de hospedagem.

A arquitetura distingue os componentes já implementados daqueles previstos para etapas posteriores.

```mermaid
flowchart TB
    UI["Interface web planejada"] --> API["API FastAPI"]
    FILES["Arquivos CSV"] --> API
    API --> MOD["Módulos do back-end"]
    MOD --> DB["PostgreSQL"]
    JSON["Importação JSON planejada"] -.-> API
```

## 02 | Componentes

| Componente | Situação | Responsabilidade |
|---|---|---|
| API | Implementado | Contrato HTTP, validação de entrada e acesso aos casos de uso |
| Módulos do back-end | Em desenvolvimento | Regras de domínio e operações específicas |
| Persistência | Implementado | Armazenamento relacional e integridade dos registros |
| Importação CSV | Implementado | Recebimento, validação e processamento de arquivos |
| Interface web | Planejada | Importações, consulta de ativos, achados e investigações |
| Importação JSON | Planejada | Recebimento e processamento de arquivos JSON |
| Integrações externas | Não implementadas | Consulta opcional a fontes externas, se houver necessidade |

A interface não deverá acessar o banco diretamente. As operações persistentes deverão passar pela API REST.

## 03 | Organização do back-end

O back-end utiliza Python, FastAPI, SQLAlchemy, Pydantic e Alembic.

A organização interna acompanha as responsabilidades do domínio, sem criar camadas ou abstrações que não tenham utilidade concreta.

As principais áreas do domínio são:

- fontes e importações
- ativos e observações
- reconciliação
- achados e evidências
- vulnerabilidades e ocorrências
- investigações e remediações, previstas para etapas posteriores

As estruturas de fontes, importações, ativos, observações, reconciliação, achados e vulnerabilidades já possuem modelos e migrações no banco de dados. A implementação dos fluxos correspondentes evolui de forma incremental.

Investigações e remediações ainda não possuem seus modelos e migrações implementados.

Cada módulo deverá ser responsável por suas operações e poderá expor serviços internos para os demais. O acesso cruzado a tabelas não deverá substituir as regras do módulo responsável pelo comportamento.

Na reconciliação, a comparação entre observações deverá permanecer separada da busca de candidatos e das decisões humanas. As avaliações automáticas deverão ser armazenadas independentemente das decisões do analista.

A busca de candidatos deverá utilizar somente observações associadas a decisões humanas confirmadas e vigentes. Avaliações automáticas anteriores não deverão ser tratadas como confirmação de identidade.

A estrutura final de diretórios deverá preservar a modularidade sem antecipar uma hierarquia excessiva.

## 04 | API e interface

A API utiliza FastAPI e disponibiliza o contrato OpenAPI gerado pelo framework. Os esquemas Pydantic são utilizados para validar dados recebidos e estruturar respostas.

A API já oferece operações para cadastro de fontes de dados e importação de arquivos CSV, além dos endpoints de saúde da aplicação e da conexão com o banco de dados.

A interface web ainda não foi implementada. Quando desenvolvida, utilizará React, TypeScript e Vite, com comunicação com o back-end por HTTP local.

A interface deverá ser organizada em torno das tarefas de análise. Estados de carregamento, erros de validação e resultados parciais de importação deverão ser apresentados explicitamente.

A consulta de evidências e do histórico deverá ter prioridade sobre painéis genéricos de indicadores.

## 05 | Persistência

O PostgreSQL é a fonte persistente dos dados do Lastro. SQLAlchemy é utilizado no mapeamento das entidades, e Alembic controla as migrações do banco.

As estruturas implementadas incluem fontes de dados, execuções de coleta, importações, ativos, observações, avaliações e decisões de reconciliação, vulnerabilidades, ocorrências e achados.

As relações são protegidas por chaves estrangeiras e restrições específicas. Exclusões que possam comprometer a rastreabilidade são restringidas pelo banco de dados.

As avaliações automáticas de reconciliação mantêm a observação analisada, o ativo candidato, a classificação, as justificativas e a data da avaliação. Elas não substituem nem alteram decisões humanas.

O conteúdo original recebido é preservado em campo JSONB, separado dos valores normalizados utilizados nas comparações.

A persistência deverá continuar preservando a procedência das informações e o histórico das decisões e observações.

## 06 | Arquivos e integrações

A importação CSV é o formato de entrada implementado atualmente.

O fluxo de importação valida o arquivo, identifica a fonte, calcula o hash, normaliza os campos conhecidos e registra os resultados do processamento, incluindo os registros rejeitados.

A importação de arquivos JSON permanece planejada e não faz parte do fluxo implementado.

Não há integração externa de vulnerabilidades implementada atualmente. Uma eventual consulta a fontes como o NVD deverá ser tratada como funcionalidade adicional, sem tornar os registros locais dependentes de serviços externos.

A arquitetura inicial não depende de Redis, Celery, armazenamento S3 ou serviços em nuvem. Essas tecnologias só deverão ser consideradas se uma necessidade concreta justificar sua adoção.

## 07 | Execução local

Docker e Docker Compose são utilizados para executar a API e o PostgreSQL no ambiente local.

A configuração mantém os dados no ambiente da máquina e permite iniciar os serviços sem depender de infraestrutura de hospedagem.

A aplicação deverá manter compatibilidade com Windows e Linux. Os detalhes de portas, variáveis de ambiente, volumes e comandos são definidos nos arquivos de configuração do projeto.

A interface web, quando implementada, poderá utilizar o servidor de desenvolvimento do Vite durante o desenvolvimento.

## 08 | Testes

O back-end utiliza Pytest. Os testes cobrem regras de domínio, importações, reconciliação, integridade histórica e endpoints relevantes.

As regras críticas de integridade também deverão ser verificadas com PostgreSQL, especialmente as restrições que dependem de recursos específicos do banco.

O front-end ainda não possui implementação nem suíte de testes. Quando desenvolvido, deverá utilizar Vitest para testar componentes e comportamentos com lógica própria.

Os testes da interface deverão contemplar estados de carregamento, validação, erros e navegação entre evidências.

## 09 | Limites e evolução

A arquitetura inicial prioriza a operação local e não inclui autenticação, múltiplos usuários, implantação em nuvem, execução distribuída ou processamento assíncrono.

A importação JSON, a interface web, as investigações e o acompanhamento de remediações permanecem planejados.

O Lastro não executa remediações nem realiza varreduras de ambientes. Seu papel é reunir, comparar e preservar evidências para apoiar a investigação do analista.

A modularidade deverá permitir evolução sem transformar cada módulo em um serviço separado. Uma mudança arquitetural só será considerada quando houver uma necessidade operacional que justifique sua adoção.

---

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | ARQUITETURA | 0.3</sub>