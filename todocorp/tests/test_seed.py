from sqlmodel import Session, select

from app.database import IN_MEMORY_URL, init_db, make_engine
from app.models import Task, TaskList
from app.seed import SAMPLE_DATA, seed


def test_seed_fills_an_empty_database_once() -> None:
    engine = make_engine(IN_MEMORY_URL)
    init_db(engine)
    expected = sum(len(tasks) for tasks in SAMPLE_DATA.values())
    with Session(engine) as session:
        assert seed(session) == expected
        assert seed(session) == 0
        assert len(session.exec(select(TaskList)).all()) == len(SAMPLE_DATA)
        assert len(session.exec(select(Task)).all()) == expected
