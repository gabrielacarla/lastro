# Lastro

**English version:** [Read this README in English](README.en.md)

O Lastro é uma ferramenta local para investigar inconsistências entre registros de inventário, CMDB e ferramentas de descoberta e segurança.

A proposta é reunir observações de diferentes fontes, comparar informações sobre ativos e preservar as evidências que permitem entender quando e por que os registros deixaram de corresponder.

## O problema

Informações sobre um mesmo ativo podem aparecer de formas diferentes dependendo da ferramenta, da data da coleta e da origem do registro.

Um endereço IP pode mudar, um hostname pode ser reutilizado e uma máquina pode deixar de aparecer em determinada coleta sem necessariamente ter sido desativada.

O Lastro trata essas situações como questões de investigação, não como conclusões automáticas.

## O que orienta o projeto

- Reconciliação de ativos a partir de múltiplos atributos
- Histórico das observações recebidas de cada fonte
- Preservação dos dados originais e da sua procedência
- Distinção entre correspondências confirmadas, prováveis e conflitantes
- Registro das decisões e justificativas do analista
- Evidências associadas às inconsistências identificadas

Uma observação não representa automaticamente um novo ativo. Da mesma forma, uma divergência entre registros não é suficiente, por si só, para afirmar que existe um problema.

## Desenvolvimento

O projeto está em desenvolvimento. A estrutura do back-end e do banco de dados conta com modelos e migrações para fontes de dados, coletas, observações, decisões de reconciliação, avaliações automáticas, achados e registros de vulnerabilidades.

A API já permite cadastrar fontes de dados e importar arquivos CSV de inventário. O processamento valida os registros, calcula o hash do arquivo, preserva os dados originais, normaliza os campos conhecidos e registra as rejeições.

A camada de reconciliação compara observações por hostname, MAC e IP, classificando correspondências como confirmadas, prováveis ou conflitantes. A comparação registra separadamente os atributos correspondentes, divergentes e indisponíveis. Hostname e MAC são identificadores principais; IP é complementar e sua divergência não determina um conflito isoladamente.

A busca de observações candidatas considera apenas associações humanas confirmadas e ativas. As avaliações automáticas permanecem separadas das decisões do analista. Durante a importação CSV, cada nova observação válida é comparada com as observações candidatas elegíveis. As avaliações que atendem aos critérios de correspondência são geradas e persistidas na mesma transação da importação, registrando também a observação candidata utilizada. Reimportações de arquivos já reconhecidos não geram novas avaliações.

A importação de JSON e o acompanhamento de remediações também permanecem planejados.

## Documentação

- [Português (pt-br)](docs/pt-br/README.md)
- [English (en)](docs/en/README.md)

## Tecnologias

**Back-end:** Python, FastAPI, SQLAlchemy e Pydantic

**Banco de dados:** PostgreSQL

**Migrações:** Alembic

**Infraestrutura local:** Docker e Docker Compose

**Front-end:** React, TypeScript e Vite

**Testes:** Pytest

## Execução local

O ambiente utiliza Docker Compose para iniciar a API e o PostgreSQL.

Crie seu arquivo `.env` a partir do exemplo:

`Copy-Item .env.example .env`

Inicie os serviços:

`docker compose up --build -d`

Aplique as migrações:

`docker compose exec api alembic upgrade head`

Documentação da API: http://localhost:8000/docs

Saúde da API: http://localhost:8000/health

Saúde do banco de dados: http://localhost:8000/health/database

Execute os testes do back-end:

`docker compose exec api python -m pytest -v`

### Front-end

Em outro terminal, acesse o diretório do frontend:

`cd frontend`

Instale as dependências:

`npm install`

Inicie o servidor:

`npm run dev`

A interface estará disponível em http://localhost:5173.

Durante o desenvolvimento, o proxy do Vite encaminha as requisições para `/findings` à API em `http://localhost:8000`.

Verifique o código e a compilação de produção:

`npm run lint`

`npm run build`

## Estrutura

```text
lastro/
├── .github/
├── backend/
│   ├── alembic/
│   │   └── versions/
│   ├── app/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── services/
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   ├── alembic.ini
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── i18n/
│   │   ├── App.tsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── data/
│   └── samples/
├── docs/
│   ├── en/
│   └── pt-br/
├── compose.yaml
├── .env.example
├── LICENSE
├── README.en.md
└── README.md
```

## Dados de demonstração

Os arquivos em `data/samples/` contêm registros fictícios para testes e demonstrações do Lastro.

- [Descrição dos dados e cenários](data/samples/README.md)
- `inventario.csv`: registros de uma fonte de inventário
- `discovery.csv`: registros de uma fonte de descoberta

Os arquivos utilizam endereços IP reservados para documentação e não representam equipamentos ou ambientes reais.

## Licença

Distribuído sob a licença MIT. Consulte o arquivo [LICENSE](LICENSE).