from datetime import datetime, timedelta

from followup.db import FollowUpDatabase


def create_db(tmp_path):
    db_path = tmp_path / "test.db"
    return FollowUpDatabase(db_path)


def test_add_and_list(tmp_path):
    db = create_db(tmp_path)
    reminder = datetime.utcnow() + timedelta(days=1)
    db.add_followup("João", "11999999999", reminder, "Ligar após aula experimental")

    followups = db.list_followups()
    assert len(followups) == 1
    assert followups[0].client_name == "João"
    assert followups[0].status == "pending"


def test_due_followups(tmp_path):
    db = create_db(tmp_path)
    past = datetime.utcnow() - timedelta(hours=1)
    future = datetime.utcnow() + timedelta(days=2)
    db.add_followup("Maria", "11888888888", past)
    db.add_followup("Bruno", "11777777777", future)

    due = db.due_followups(datetime.utcnow())
    assert len(due) == 1
    assert due[0].client_name == "Maria"


def test_complete_followup(tmp_path):
    db = create_db(tmp_path)
    reminder = datetime.utcnow() + timedelta(days=1)
    followup = db.add_followup("Ana", "11666666666", reminder)

    assert db.complete_followup(followup.id) is True
    followups = db.list_followups(status="completed")
    assert len(followups) == 1
    assert followups[0].status == "completed"
    assert db.complete_followup(followup.id) is False


def test_reschedule_followup(tmp_path):
    db = create_db(tmp_path)
    reminder = datetime.utcnow() + timedelta(days=1)
    followup = db.add_followup("Pedro", "11555555555", reminder)

    new_date = (reminder + timedelta(days=2)).replace(microsecond=0)
    assert db.reschedule_followup(followup.id, new_date) is True
    updated = db.list_followups()[0]
    assert updated.reminder_at == new_date
