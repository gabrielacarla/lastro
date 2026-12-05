# LASTRO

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

O projeto está em desenvolvimento. A estrutura inicial do back-end e do banco de dados já foi criada.

As próximas etapas incluem a implementação da reconciliação de ativos, investigações, achados, ocorrências de vulnerabilidades e acompanhamento de remediações.

## Tecnologias

**Back-end:** Python, FastAPI, SQLAlchemy e Pydantic

**Banco de dados:** PostgreSQL

**Migrações:** Alembic

**Infraestrutura local:** Docker e Docker Compose

**Front-end planejado:** React, TypeScript e Vite

**Testes:** Pytest e Vitest

## Execução local

O ambiente utiliza Docker Compose para iniciar a API e o PostgreSQL.

Crie seu arquivo `.env` a partir do exemplo:

```powershell
Copy-Item .env.example .env
```

Inicie os serviços:

```powershell
docker compose up --build -d
```

A documentação interativa da API estará disponível em:

http://localhost:8000/docs

Verifique a saúde da API:

http://localhost:8000/health

Verifique a conexão com o banco:

http://localhost:8000/health/database

Execute os testes:

```powershell
docker compose exec api python -m pytest -v
```

## Estrutura

```text
lastro/
├── backend/
│   ├── alembic/
│   ├── app/
│   └── tests/
├── data/
│   └── samples/
├── docs/
│   └── decisões/
├── frontend/
│   ├── src/
│   └── tests/
├── .dockerignore
├── .env.example
├── compose.yaml
└── README.md
```

## Dados de demonstração

Os dados utilizados para demonstração serão fictícios e identificados como simulação. Nenhuma informação de infraestrutura real deve ser apresentada como dado demonstrativo.

## Licença

Distribuído sob a licença Apache 2.0. Consulte o arquivo [LICENSE](LICENSE).