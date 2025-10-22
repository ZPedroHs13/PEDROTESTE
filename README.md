# Sistema de Follow Up para a Rede Fluir

Aplicação simples para ajudar o consultor Pedro a acompanhar os clientes da Rede Fluir.
Permite registrar clientes, telefones e definir lembretes de follow up.

## Requisitos

- Python 3.11+
- Nenhuma dependência externa é necessária.

## Instalação

Crie um ambiente virtual (opcional) e instale o projeto em modo editável:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Uso rápido

Os exemplos abaixo utilizam o módulo como script:

```bash
python -m followup add --name "Maria" --phone 11999999999 --date 2024-06-01 --time 15:00 --notes "Retornar após aula experimental"
python -m followup list
python -m followup due --until 2024-06-02
python -m followup complete 1
python -m followup reschedule 1 --date 2024-06-05 --time 10:30
```

O banco de dados é criado automaticamente no arquivo `followups.db`.
Use `--db caminho/para/arquivo.db` para apontar para outro local.

## Executando os testes

```bash
pytest
```
