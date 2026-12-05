# LASTRO
### Plano de implementação

`DOCUMENTAÇÃO` | `PLANO DE IMPLEMENTAÇÃO` | `VERSÃO 0.1`

---

## 01 | Ordem de construção

O desenvolvimento seguirá as dependências do domínio. A primeira entrega não precisa cobrir todos os formatos ou integrações, mas precisa preservar corretamente a origem dos dados e as relações históricas desde o início.

## 02 | Etapas

### Etapa 1 | Ambiente e estrutura

- Configuração do Docker Compose
- PostgreSQL local
- Aplicação FastAPI
- Interface React, TypeScript e Vite
- Configuração de testes
- Variáveis de ambiente e exemplos de configuração
- Health check da API

**Saída esperada:** ambiente local reproduzível e estrutura mínima executável.

### Etapa 2 | Persistência e fontes

- SQLAlchemy e Alembic
- Cadastro de fontes de dados
- Entidades de importação e execução de varredura
- Restrições de integridade iniciais
- Testes de migração e persistência

**Saída esperada:** base persistente pronta para receber dados com procedência.

### Etapa 3 | Importação

- Leitura de CSV e JSON nos formatos escolhidos
- Validação de estrutura e campos
- Cálculo de SHA-256
- Preservação do conteúdo original
- Normalização dos campos conhecidos
- Registro de rejeições
- Idempotência e distinção entre nova coleta e reimportação

**Saída esperada:** importação reproduzível, com resultado consultável e sem duplicação indevida.

### Etapa 4 | Ativos e reconciliação

- Registro de ativos
- Armazenamento de observações
- Avaliação de correspondências
- Decisões manuais
- Histórico de decisões
- Proteção contra múltiplas associações confirmadas vigentes

**Saída esperada:** analista consegue examinar e decidir associações sem perder observações anteriores.

### Etapa 5 | Ocorrências

- Regras iniciais de identificação
- Chaves estáveis de ocorrência
- Associação de observações como evidências
- Estados e histórico de transições
- Tratamento de recorrência

**Saída esperada:** divergências podem ser acompanhadas sem gerar duplicatas a cada coleta.

### Etapa 6 | Investigações

- Criação e atualização de investigações
- Associação de ocorrências
- Consulta da origem das evidências
- Histórico e anotações
- Interface de análise

**Saída esperada:** uma investigação permite percorrer os registros que sustentam uma conclusão.

### Etapa 7 | Vulnerabilidades e remediação

- Cadastro de vulnerabilidades
- Registro de detecções
- Relação com observações e execuções
- Ciclo de remediação
- Evidências e histórico de validação
- Consulta complementar ao NVD, se viável

**Saída esperada:** detecções e correções permanecem rastreáveis ao longo de coletas.

### Etapa 8 | Revisão e demonstração

- Testes integrados
- Revisão de integridade histórica
- Dados fictícios identificados como demonstração
- Tratamento de erros
- Documentação de execução
- Revisão visual e de acessibilidade básica

**Saída esperada:** versão demonstrável com fluxo completo e limitações conhecidas.

## 03 | Critérios para avançar

Uma etapa não será considerada concluída apenas porque a tela ou o endpoint existe. O comportamento correspondente deverá ter testes e respeitar as regras de negócio.

Em especial, antes de avançar para funcionalidades que dependem de reconciliação, a aplicação deverá provar que consegue preservar observações, distinguir reimportação de nova coleta e manter decisões históricas.

## 04 | Dependências que precisam ser resolvidas

| Tema | Dependência |
|---|---|
| Importação | Escolher os primeiros formatos reais de entrada |
| Reconciliação | Validar critérios com amostras representativas |
| Ausência | Definir a representação de escopo das coletas |
| Vulnerabilidades | Escolher formato inicial de relatório |
| NVD | Definir quando e como consultar a fonte externa |

## 05 | Fora da primeira entrega

Autenticação, múltiplos usuários, operação em nuvem, automação de remediação, resposta automática a incidentes, integrações diretas ainda não especificadas e priorização avançada de risco ficam fora do plano inicial.

A ordem poderá ser ajustada quando testes com dados reais revelarem dependências, mas mudanças deverão ser registradas e refletidas na documentação.

---

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | PLANO DE IMPLEMENTAÇÃO | 0.1</sub>