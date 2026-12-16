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

O projeto está em desenvolvimento. A estrutura do back-end e do banco de dados conta com modelos e migrações para fontes de dados, coletas, observações, decisões de reconciliação, avaliações automáticas, achados e registros de vulnerabilidades.

A API já permite cadastrar fontes de dados e importar arquivos CSV de inventário. O processamento valida os registros, calcula o hash do arquivo, preserva os dados originais, normaliza os campos conhecidos e registra as rejeições.

A camada de reconciliação já possui uma comparação inicial entre observações, com classificações de correspondência confirmada ou provável, além da busca de observações candidatas associadas a decisões humanas confirmadas e ativas. As avaliações automáticas são mantidas separadas das decisões do analista.

A integração da reconciliação ao fluxo de importação, a geração e persistência automática das avaliações e a identificação de inconsistências ainda serão implementadas.

A importação de JSON e o acompanhamento de remediações também permanecem planejados.

## Documentação

- [Arquitetura](docs/arquitetura.md)
- [Regras de negócio](docs/regras-de-negócio.md)
- [Modelo de dados](docs/modelo-de-dados.md)
- [Fluxo de investigação](docs/fluxo-de-investigação.md)
- [Requisitos](docs/requisitos.md)
- [Plano de implementação](docs/plano-de-implementação.md)

As decisões arquiteturais estão registradas em [docs/decisões](docs/decisões/).

O código-fonte utiliza nomes em inglês, enquanto a documentação do projeto é mantida em português.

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

Aplique as migrações do banco de dados:

```powershell
docker compose exec api alembic upgrade head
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
│   │   └── versions/
│   ├── app/
│   │   ├── models/
│   │   ├── routers/
│   │   └── services/
│   └── tests/
├── data/
│   └── samples/
└── docs/
    └── decisões/
```

## Dados de demonstração

Os arquivos em `data/samples/` contêm registros fictícios para testes e demonstrações do Lastro.

- [Descrição dos dados e cenários](data/samples/README.md)
- `inventario.csv`: registros de uma fonte de inventário
- `discovery.csv`: registros de uma fonte de descoberta

Os arquivos utilizam endereços IP reservados para documentação e não representam equipamentos ou ambientes reais.

## Licença

Distribuído sob a licença Apache 2.0. Consulte o arquivo [LICENSE](LICENSE).