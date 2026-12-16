# LASTRO
### Plano de implementação

`DOCUMENTAÇÃO` | `PLANO DE IMPLEMENTAÇÃO` | `VERSÃO 0.3`

---

## 01 | Ordem de construção

O desenvolvimento seguirá as dependências do domínio. A primeira entrega não precisa cobrir todos os formatos ou integrações, mas precisa preservar corretamente a origem dos dados e as relações históricas desde o início. As marcações indicam o que já foi implementado no back-end; uma etapa só será considerada concluída quando todos os itens previstos estiverem prontos.

## 02 | Etapas

### Etapa 1 | Ambiente e estrutura

- [x] Configuração do Docker Compose
- [x] PostgreSQL local
- [x] Aplicação FastAPI
- [ ] Interface React, TypeScript e Vite
- [x] Configuração de testes
- [x] Variáveis de ambiente e exemplos de configuração
- [x] Health check da API

**Saída esperada:** ambiente local reproduzível e estrutura mínima executável.

**Estado:** parcial. O back-end e o banco estão executáveis localmente. A interface ainda não foi iniciada.

### Etapa 2 | Persistência e fontes

- [x] SQLAlchemy e Alembic
- [x] Modelos de fontes de dados
- [x] Entidades de importação e execução de varredura
- [x] Restrições de integridade iniciais
- [x] Testes dos modelos e das migrações implementadas

**Saída esperada:** base persistente pronta para receber dados com procedência.

**Estado:** estrutura inicial concluída. Os modelos e as migrações dão suporte ao cadastro de fontes e ao registro das importações.

### Etapa 3 | Importação

- [x] Leitura de CSV no formato inicial de inventário
- [x] Validação de estrutura e campos
- [x] Cálculo de SHA-256 no fluxo de importação
- [x] Preservação do conteúdo original durante o processamento
- [x] Normalização dos campos conhecidos
- [x] Registro de rejeições
- [x] Idempotência e distinção entre nova coleta e reimportação
- [ ] Leitura de JSON nos formatos escolhidos
- [ ] Suporte a outros formatos de entrada

**Saída esperada:** importação reproduzível, com resultado consultável e sem duplicação indevida.

**Estado:** parcial. A importação CSV de inventário está implementada, com validação, normalização, preservação dos dados originais, registro de rejeições e controle de reimportação. A leitura de JSON e o suporte a outros formatos ainda estão pendentes.

### Etapa 4 | Ativos e reconciliação

- [x] Modelos de ativos e observações
- [x] Modelo de decisões manuais
- [x] Histórico de decisões
- [x] Proteção contra múltiplas associações confirmadas vigentes
- [x] Modelo de avaliações automáticas
- [x] Comparação inicial entre observações
- [x] Busca de observações candidatas vinculadas a decisões humanas confirmadas e ativas
- [x] Testes de comparação, busca de candidatas e integridade das decisões
- [ ] Geração e persistência automática das avaliações
- [ ] Identificação de correspondências conflitantes
- [ ] Integração da reconciliação ao fluxo de importação
- [ ] Fluxo de substituição de decisão na aplicação

**Saída esperada:** analista consegue examinar associações sugeridas, consultar as evidências e decidir sobre os vínculos sem perder observações ou decisões anteriores.

**Estado:** parcial. A estrutura de dados, a comparação inicial e a busca de observações candidatas estão implementadas e testadas. A comparação distingue correspondências confirmadas e prováveis, mas ainda não identifica conflitos. As avaliações automáticas ainda não são geradas e persistidas durante a importação, e o fluxo de decisão na aplicação está pendente.

### Etapa 5 | Ocorrências

- [x] Modelo de findings
- [x] Chaves estáveis de identificação
- [x] Associação de observações como evidências
- [x] Estados `OPEN`, `RESOLVED` e `DISMISSED`
- [x] Relação com finding anterior em caso de recorrência
- [ ] Regras automáticas de identificação
- [ ] Histórico de transições

**Saída esperada:** divergências podem ser acompanhadas sem gerar duplicatas a cada coleta.

**Estado:** modelo e restrições iniciais concluídos. A identificação automática e a operação dos findings ainda estão pendentes.

### Etapa 6 | Investigações

- [ ] Criação e atualização de investigações
- [ ] Associação de findings
- [ ] Consulta da origem das evidências
- [ ] Histórico e anotações
- [ ] Interface de análise

**Saída esperada:** uma investigação permite percorrer os registros que sustentam uma conclusão.

**Estado:** planejado. Essas entidades ainda não possuem modelos ou migrações no back-end atual.

### Etapa 7 | Vulnerabilidades e remediação

- [x] Modelo de vulnerabilidades
- [x] Identificação única por CVE quando informado
- [x] Validação da pontuação CVSS
- [x] Modelo de ocorrências relacionado a observações e execuções
- [ ] Importação de relatórios de scanners
- [ ] Ciclo de remediação
- [ ] Evidências e histórico de validação
- [ ] Consulta complementar ao NVD, se viável

**Saída esperada:** detecções e correções permanecem rastreáveis ao longo de coletas.

**Estado:** modelos, migração e testes concluídos. A entrada de dados, a remediação e os fluxos de consulta ainda estão pendentes.

### Etapa 8 | Revisão e demonstração

- [ ] Testes integrados
- [ ] Revisão de integridade histórica
- [x] Dados fictícios identificados como demonstração
- [ ] Tratamento de erros
- [ ] Documentação de execução
- [ ] Revisão visual e de acessibilidade básica

**Saída esperada:** versão demonstrável com fluxo completo e limitações conhecidas.

**Estado:** parcial. Os dados fictícios para demonstração já estão disponíveis. A revisão do fluxo completo e os demais itens continuam pendentes.

## 03 | Critérios para avançar

Uma etapa não será considerada concluída apenas porque a tela ou o endpoint existe. O comportamento correspondente deverá ter testes e respeitar as regras de negócio.

Em especial, antes de avançar para funcionalidades que dependem de reconciliação, a aplicação deverá provar que consegue preservar observações, distinguir reimportação de nova coleta e manter decisões históricas.

As avaliações automáticas deverão permanecer separadas das decisões humanas. Uma correspondência sugerida não representa uma associação confirmada, e a busca de candidatas deverá considerar apenas vínculos humanos confirmados e ativos.

## 04 | Dependências que precisam ser resolvidas

| Tema | Dependência |
|---|---|
| Importação | Definir os próximos formatos de entrada e seus respectivos mapeamentos |
| Reconciliação | Validar critérios com amostras representativas |
| Ausência | Definir a representação de escopo das coletas |
| Vulnerabilidades | Escolher formato inicial de relatório |
| NVD | Definir quando e como consultar a fonte externa |

## 05 | Fora da primeira entrega

Autenticação, múltiplos usuários, operação em nuvem, automação de remediação, resposta automática a incidentes, integrações diretas ainda não especificadas e priorização avançada de risco ficam fora do plano inicial.

A ordem poderá ser ajustada quando testes com dados reais revelarem dependências, mas mudanças deverão ser registradas e refletidas na documentação.

---

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | PLANO DE IMPLEMENTAÇÃO | 0.3</sub>