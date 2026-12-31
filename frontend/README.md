# Lastro | Frontend

Interface web do Lastro, sistema de investigação e reconciliação de ativos. O frontend apresenta as ocorrências identificadas durante a análise de inconsistências entre registros de ativos e fontes de dados.

## Tecnologias

- React
- TypeScript
- Vite

## Estrutura

- src/components/: componentes reutilizáveis da interface.
- src/i18n/: traduções em português brasileiro e inglês.
- src/App.tsx: estrutura principal e integração com a API.
- src/App.css e src/index.css: estilos da interface.

## Requisitos

- Node.js
- npm
- API do Lastro disponível em http://localhost:8000.

## Desenvolvimento

Instale as dependências com
`npm install`.

Inicie o servidor com
`npm run dev`.

Por padrão, o Vite disponibiliza a interface em http://localhost:5173.

## Integração com a API

O frontend consome a API FastAPI por meio do endpoint GET /findings.

Durante o desenvolvimento, o proxy configurado no Vite encaminha as requisições para http://localhost:8000.

A interface apresenta os estados de carregamento, erro, ausência de ocorrências e listagem dos resultados retornados pela API.

## Verificação

Execute
`npm run lint` para verificar o código.

Execute
`npm run build` para gerar a versão de produção.