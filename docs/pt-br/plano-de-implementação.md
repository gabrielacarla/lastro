# Lastro
### Plano de implementação

`DOCUMENTAÇÃO` | `PLANO DE IMPLEMENTAÇÃO` | `VERSÃO 0.4`

---

## 01 | Ordem de construção

O desenvolvimento seguirá as dependências do domínio. A primeira entrega não precisa cobrir todos os formatos ou integrações, mas precisa preservar corretamente a origem dos dados e as relações históricas desde o início.

As marcações indicam o estado de implementação no back-end. Uma etapa só será considerada concluída quando todos os itens previstos estiverem prontos e testados.

## 02 | Etapas

### Etapa 1 | Ambiente e estrutura

- [x] Configuração do Docker Compose
- [x] PostgreSQL local
- [x] Aplicação FastAPI
- [ ] Interface React, TypeScript e Vite
- [x] Configuração de testes do back-end
- [x] Variáveis de ambiente e exemplos de configuração
- [x] Health checks da API e do banco de dados

**Saída esperada:** ambiente local reproduzível e estrutura mínima executável.

**Estado:** parcial. O back-end e o banco estão executáveis localmente. A interface ainda não foi iniciada.

### Etapa 2 | Persistência e fontes

- [x] SQLAlchemy e Alembic
- [x] Modelos de fontes de dados
- [x] Entidades de importação e execução de varredura
- [x] Restrições de integridade iniciais
- [x] Testes dos modelos e das migrações implementadas

**Saída esperada:** base persistente pronta para receber dados com procedência.

**Estado:** estrutura inicial concluída. Os modelos e as migrações dão suporte ao cadastro de fontes, às importações e às execuções de varredura.

### Etapa 3 | Importação

- [x] Leitura de CSV no formato inicial de inventário
- [x] Validação de estrutura e campos
- [x] Cálculo de SHA-256 no fluxo de importação
- [x] Preservação do conteúdo original durante o processamento
- [x] Normalização dos campos conhecidos
- [x] Registro de rejeições
- [x] Identificação de arquivos repetidos por hash
- [ ] Definição e implementação completa da distinção entre nova coleta e reimportação
- [ ] Leitura de JSON nos formatos escolhidos
- [ ] Suporte a outros formatos de entrada

**Saída esperada:** importação reproduzível, com resultado consultável e sem duplicação indevida.

**Estado:** parcial. A importação CSV de inventário está implementada, com validação, normalização, preservação dos dados originais, registro de rejeições e identificação de arquivos repetidos por hash. A distinção completa entre nova coleta e reimportação, a leitura de JSON e o suporte a outros formatos ainda dependem de implementação.

### Etapa 4 | Ativos e reconciliação

- [x] Modelos de ativos e observações
- [x] Modelo de decisões manuais
- [x] Histórico de decisões
- [x] Proteção contra múltiplas associações confirmadas vigentes
- [x] Modelo de avaliações automáticas
- [x] Comparação entre observações por hostname, MAC e IP
- [x] Classificação de correspondências confirmadas, prováveis e conflitantes
- [x] Registro de atributos correspondentes, divergentes e indisponíveis
- [x] Busca de observações candidatas vinculadas a decisões humanas confirmadas e ativas
- [x] Testes de comparação, busca de candidatas e integridade das decisões
- [x] Geração e persistência automática das avaliações
- [x] Integração da reconciliação ao fluxo de importação
- [ ] Fluxo de decisão e substituição de decisão na aplicação

**Saída esperada:** o analista consegue examinar associações sugeridas, consultar as evidências e decidir sobre os vínculos sem perder observações ou decisões anteriores.

**Estado:** parcial. Os modelos, a comparação, a classificação, o registro estruturado dos atributos e a busca de candidatas estão implementados e testados. Durante a importação CSV, novas observações válidas são comparadas com observações candidatas vinculadas a decisões humanas confirmadas e ativas. As avaliações resultantes são persistidas na mesma transação da importação e registram a observação candidata utilizada, preservando a procedência da evidência. Hostname e MAC são identificadores principais; IP é complementar e divergências de IP, isoladamente, não determinam conflitos. O fluxo de decisão e substituição de decisões na aplicação permanece pendente.
### Etapa 5 | Ocorrências

- [x] Modelo de findings
- [x] Chaves estáveis de identificação
- [x] Associação de observações como evidências
- [x] Estados `OPEN`, `RESOLVED` e `DISMISSED`
- [x] Relação com finding anterior em caso de recorrência
- [ ] Regras automáticas de identificação
- [ ] Criação e atualização de findings pelo fluxo da aplicação
- [ ] Histórico de transições

**Saída esperada:** divergências podem ser acompanhadas sem gerar duplicatas a cada coleta.

**Estado:** modelos e restrições iniciais implementados. A identificação automática, a operação dos findings e o histórico de transições ainda estão pendentes.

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

**Estado:** modelos, migração e testes implementados. A entrada de dados de scanners, a remediação e os fluxos de consulta ainda estão pendentes. Não existe integração com o NVD nesta etapa.

### Etapa 8 | Revisão e demonstração

- [x] Testes automatizados do back-end
- [ ] Testes integrados do fluxo completo
- [ ] Revisão de integridade histórica
- [x] Dados fictícios identificados como demonstração
- [ ] Tratamento abrangente de erros
- [x] Documentação de execução local
- [ ] Revisão visual e de acessibilidade básica

**Saída esperada:** versão demonstrável com fluxo completo e limitações conhecidas.

**Estado:** parcial. Os testes automatizados do back-end e os dados fictícios para demonstração já existem. A integração do fluxo completo, a revisão de integridade histórica e os demais itens continuam pendentes.

## 03 | Critérios para avançar

Uma etapa não será considerada concluída apenas porque a tela, o modelo ou o endpoint existe. O comportamento correspondente deverá ter testes e respeitar as regras de negócio.

Em especial, antes de avançar para funcionalidades que dependem de reconciliação, a aplicação deverá provar que consegue preservar observações, distinguir reimportação de nova coleta e manter decisões históricas.

As avaliações automáticas deverão permanecer separadas das decisões humanas. Uma correspondência sugerida não representa uma associação confirmada, e a busca de candidatas deverá considerar apenas vínculos humanos confirmados e ativos.

## 04 | Dependências que precisam ser resolvidas

| Tema | Dependência |
|---|---|
| Importação | Definir os próximos formatos de entrada e seus respectivos mapeamentos |
| Reimportação | Definir como distinguir nova coleta de reimportação, além da identificação de arquivos idênticos |
| Reconciliação | Implementar e validar os critérios completos de classificação com amostras representativas |
| Ausência | Definir a representação do escopo e da cobertura das coletas |
| Vulnerabilidades | Escolher o formato inicial dos relatórios de scanners |
| NVD | Definir se, quando e como consultar a fonte externa |

## 05 | Fora da primeira entrega

Autenticação, múltiplos usuários, operação em nuvem, automação de remediação, resposta automática a incidentes, integrações diretas ainda não especificadas e priorização avançada de risco ficam fora do plano inicial.

A ordem poderá ser ajustada quando testes com dados reais revelarem dependências, mas mudanças deverão ser registradas e refletidas na documentação.

---

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | PLANO DE IMPLEMENTAÇÃO | 0.4</sub>