# LASTRO
### Arquitetura da aplicação

`DOCUMENTAÇÃO` | `ARQUITETURA` | `VERSÃO 0.2`

---

## 01 | Direção arquitetural

O Lastro será implementado como um monólito modular. A aplicação terá uma API, uma interface web e um banco PostgreSQL, executados localmente. Os módulos compartilharão o mesmo processo de aplicação e a mesma persistência, mas manterão responsabilidades e limites explícitos.

A escolha evita distribuir prematuramente um projeto que, nesta etapa, será utilizado por um único analista em uma máquina local. Não há necessidade atual de serviços independentes, filas distribuídas ou infraestrutura de hospedagem.

```mermaid
flowchart TB
    UI["Interface React"] --> API["API FastAPI"]
    API --> MOD["Módulos da aplicação"]
    MOD --> DB["PostgreSQL"]
    MOD --> EXT["Fontes externas opcionais"]
    FILES["Arquivos CSV e JSON"] --> API
```

## 02 | Componentes

| Componente | Responsabilidade |
|---|---|
| Interface | Importações, consulta de ativos, ocorrências e investigações |
| API | Contrato HTTP, validação de entrada e composição dos casos de uso |
| Módulos | Regras de domínio e operações específicas |
| Persistência | Armazenamento relacional e integridade dos registros |
| Integrações | Leitura de arquivos e consultas externas opcionais |

A interface não deverá acessar o banco diretamente. Toda operação persistente passará pela API REST.

## 03 | Organização do back-end

O back-end utilizará Python, FastAPI, SQLAlchemy, Pydantic e Alembic.

A organização interna deverá acompanhar as responsabilidades do domínio, sem criar camadas ou abstrações que não tenham utilidade concreta. A separação inicial prevista é:

- fontes e importações
- ativos e observações
- reconciliação
- ocorrências e investigações
- vulnerabilidades e remediações
- evidências e histórico

Cada módulo será responsável por suas operações e poderá expor serviços internos para os demais. Acesso cruzado a tabelas não deverá substituir as regras do módulo responsável pelo comportamento.

Na reconciliação, a comparação entre observações deverá permanecer separada da busca de candidatos e das decisões humanas. As avaliações automáticas deverão ser armazenadas independentemente das decisões do analista.

A busca de candidatos deverá utilizar associações humanas confirmadas e vigentes como referência. Avaliações automáticas anteriores não deverão ser tratadas como confirmação de identidade.

A estrutura final de diretórios será definida durante a implementação, preservando a modularidade sem antecipar uma hierarquia excessiva.

## 04 | API e interface

A API será REST e disponibilizará o contrato OpenAPI gerado pelo FastAPI. Os esquemas Pydantic serão utilizados para validar dados recebidos e estruturar respostas.

A interface utilizará React, TypeScript e Vite. A comunicação com o back-end ocorrerá por HTTP local. Estados de carregamento, erros de validação e resultados parciais de importação deverão ser apresentados de forma explícita.

A interface será organizada em torno das tarefas de análise. A consulta de evidências e do histórico terá prioridade sobre painéis genéricos de indicadores.

## 05 | Persistência

O PostgreSQL será a fonte persistente dos dados do Lastro. SQLAlchemy será utilizado no mapeamento das entidades, e Alembic controlará as migrações.

As relações entre observações, ativos, decisões, avaliações automáticas, ocorrências, investigações e remediações deverão ser protegidas por chaves estrangeiras e restrições específicas. Registros históricos não deverão ser removidos quando sua exclusão comprometer a rastreabilidade.

As avaliações automáticas de reconciliação deverão manter a observação analisada, o ativo candidato, a classificação, as justificativas e a data da avaliação. Elas não deverão substituir nem alterar decisões humanas.

O conteúdo original recebido será preservado em campo JSONB quando apropriado, separado dos valores normalizados usados nas comparações.

## 06 | Arquivos e integrações

Os arquivos CSV e JSON serão processados localmente. O fluxo de importação deverá validar o formato, identificar a fonte, calcular o hash do arquivo, normalizar os campos conhecidos e registrar os resultados.

A consulta ao NVD poderá complementar informações de vulnerabilidades. A indisponibilidade dessa fonte não poderá impedir a consulta dos registros locais.

Não há dependência de Redis, Celery, armazenamento S3 ou serviços em nuvem na arquitetura inicial. Essas tecnologias só deverão ser consideradas se uma necessidade concreta justificar sua adoção.

## 07 | Execução local

Docker e Docker Compose serão utilizados para padronizar a execução da API e do PostgreSQL. A interface poderá ser executada pelo servidor de desenvolvimento do Vite durante o desenvolvimento.

A aplicação deverá funcionar em Windows e Linux, mantendo os dados no ambiente local. Os detalhes de portas, variáveis de ambiente, volumes e comandos serão definidos nos arquivos de configuração da implementação.

## 08 | Testes

O back-end utilizará Pytest. Os testes deverão cobrir regras de domínio, importações, reconciliação, integridade histórica e endpoints relevantes.

O front-end utilizará Vitest para testar componentes e comportamentos que tenham lógica própria. Os testes de interface deverão verificar estados de carregamento, validação, erros e navegação entre evidências.

Regras críticas de integridade deverão ser testadas também com PostgreSQL, especialmente restrições que dependam de recursos específicos do banco.

## 09 | Limites e evolução

A arquitetura inicial não inclui autenticação, múltiplos usuários, implantação em nuvem, execução distribuída ou processamento assíncrono. A aplicação não executará remediações e não realizará varreduras fora de ambientes autorizados.

A modularidade deverá permitir evolução sem transformar cada módulo em um serviço separado. Uma mudança arquitetural só será considerada quando houver uma necessidade operacional que a justifique.

---

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | ARQUITETURA | 0.2</sub>