# ADR 001 | Monólito modular

`DECISÃO ARQUITETURAL` | `ACEITA` | `VERSÃO 0.1`

## Contexto

O Lastro será executado localmente e terá um único usuário na primeira versão. Seu domínio possui módulos distintos, mas não existe necessidade atual de distribuir o processamento entre serviços independentes.

## Decisão

Adotar um monólito modular com API FastAPI. Os módulos compartilharão o processo e a persistência, mantendo responsabilidades explícitas e pontos de integração internos.

## Consequências

- Menor complexidade de execução e manutenção
- Transações locais para operações que envolvem várias entidades
- Implantação e depuração mais simples
- Necessidade de preservar limites entre módulos para evitar dependências circulares
- Extração de serviços independentes não faz parte do desenho inicial

A modularidade será aplicada ao código, não à infraestrutura.

<sub>LASTRO | DOCUMENTAÇÃO TÉCNICA | DECISÕES ARQUITETURAIS | 0.1</sub>