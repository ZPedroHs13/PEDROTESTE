"""Interface de linha de comando para gerenciar os lembretes."""
from __future__ import annotations

import argparse
from datetime import datetime
from textwrap import dedent
from typing import Optional

from .db import FollowUpDatabase


def parse_datetime(value: str, default_time: Optional[str] = None) -> datetime:
    """Converte texto em datetime."""
    try:
        return datetime.fromisoformat(value).replace(microsecond=0)
    except ValueError as exc:
        if default_time:
            try:
                return datetime.fromisoformat(f"{value}T{default_time}").replace(
                    microsecond=0
                )
            except ValueError:
                pass
        raise argparse.ArgumentTypeError(
            "Use o formato AAAA-MM-DD ou AAAA-MM-DDTHH:MM:SS"
        ) from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Organize seus lembretes de follow up com clientes da Rede Fluir.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=dedent(
            """
            Exemplos:
              adicionar um follow up: %(prog)s add --name "Maria" --phone 11999999999 --date 2024-06-01 --time 15:00
              listar pendentes: %(prog)s list
              concluir lembrete: %(prog)s complete 1
            """
        ),
    )
    parser.add_argument(
        "--db",
        default="followups.db",
        help="Caminho para o arquivo do banco de dados (padrão: followups.db)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="Cadastrar novo lembrete")
    add_parser.add_argument("--name", required=True, help="Nome do cliente")
    add_parser.add_argument("--phone", required=True, help="Telefone (apenas números)")
    add_parser.add_argument("--date", required=True, help="Data do lembrete (AAAA-MM-DD)")
    add_parser.add_argument(
        "--time",
        default="09:00",
        help="Hora do lembrete (HH:MM, padrão 09:00)",
    )
    add_parser.add_argument("--notes", help="Anotações adicionais", default=None)

    list_parser = subparsers.add_parser("list", help="Listar lembretes")
    list_parser.add_argument(
        "--status",
        choices=["pending", "completed"],
        help="Filtrar por status",
    )

    due_parser = subparsers.add_parser("due", help="Lembretes até uma data")
    due_parser.add_argument(
        "--until",
        default=datetime.utcnow().strftime("%Y-%m-%d"),
        help="Listar lembretes até essa data (AAAA-MM-DD, padrão hoje)",
    )

    complete_parser = subparsers.add_parser("complete", help="Marcar lembrete como concluído")
    complete_parser.add_argument("id", type=int, help="ID do lembrete")

    reschedule_parser = subparsers.add_parser(
        "reschedule", help="Reagendar um lembrete existente"
    )
    reschedule_parser.add_argument("id", type=int, help="ID do lembrete")
    reschedule_parser.add_argument("--date", required=True, help="Nova data (AAAA-MM-DD)")
    reschedule_parser.add_argument("--time", required=False, help="Nova hora (HH:MM)")

    return parser


def format_followup_row(followup) -> str:
    reminder = followup.reminder_at.strftime("%d/%m/%Y %H:%M")
    created = followup.created_at.strftime("%d/%m/%Y %H:%M")
    notes = followup.notes or "-"
    return (
        f"#{followup.id} | {followup.client_name} | {followup.phone_number} | "
        f"Quando: {reminder} | Status: {followup.status} | Criado: {created} | Anotações: {notes}"
    )


def handle_add(args: argparse.Namespace) -> None:
    reminder_at = parse_datetime(args.date, default_time=args.time)
    db = FollowUpDatabase(args.db)
    followup = db.add_followup(args.name, args.phone, reminder_at, args.notes)
    print("Lembrete criado com sucesso:")
    print(format_followup_row(followup))


def handle_list(args: argparse.Namespace) -> None:
    db = FollowUpDatabase(args.db)
    followups = db.list_followups(status=args.status)
    if not followups:
        print("Nenhum lembrete encontrado.")
        return
    for followup in followups:
        print(format_followup_row(followup))


def handle_due(args: argparse.Namespace) -> None:
    until = parse_datetime(args.until, default_time="23:59")
    db = FollowUpDatabase(args.db)
    followups = db.due_followups(until)
    if not followups:
        print("Nenhum lembrete pendente até essa data.")
        return
    for followup in followups:
        print(format_followup_row(followup))


def handle_complete(args: argparse.Namespace) -> None:
    db = FollowUpDatabase(args.db)
    if db.complete_followup(args.id):
        print("Lembrete marcado como concluído.")
    else:
        print("Não foi possível concluir o lembrete. Verifique se o ID está correto.")


def handle_reschedule(args: argparse.Namespace) -> None:
    new_time = args.time or "09:00"
    new_datetime = parse_datetime(args.date, default_time=new_time)
    db = FollowUpDatabase(args.db)
    if db.reschedule_followup(args.id, new_datetime):
        print("Lembrete reagendado com sucesso.")
    else:
        print("Não foi possível reagendar. Verifique o ID informado.")


def main(argv: Optional[list[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = args.command

    handlers = {
        "add": handle_add,
        "list": handle_list,
        "due": handle_due,
        "complete": handle_complete,
        "reschedule": handle_reschedule,
    }

    handler = handlers.get(command)
    if handler is None:
        parser.error("Comando inválido")
    handler(args)


if __name__ == "__main__":
    main()
