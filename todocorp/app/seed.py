"""Load hand-written sample data into an empty database: `uv run python -m app.seed`.

All data is made up (B2 Legal 6: no real personal data).
"""

from sqlmodel import Session, select

from app.config import get_settings
from app.database import init_db, make_engine
from app.models import Task, TaskList

SAMPLE_DATA: dict[str, list[tuple[str, str, bool]]] = {
    "Home": [
        ("Water the plants", "Kitchen and balcony", False),
        ("Fix the squeaky door", "", False),
        ("Sort the recycling", "Paper, glass, plastic", True),
    ],
    "Work": [
        ("Prepare the sprint demo", "Show the new list summary", False),
        ("Review the onboarding guide", "", True),
        ("Book the team retro room", "Thursday afternoon", False),
        ("Update the release notes", "Version 1.4.0", True),
    ],
    "Errands": [
        ("Pick up the dry cleaning", "", False),
        ("Buy printer paper", "A4, two packs", False),
    ],
}


def seed(session: Session) -> int:
    """Insert the sample data if the database has no lists. Returns the number of tasks added."""
    if session.exec(select(TaskList)).first() is not None:
        return 0
    added = 0
    for list_name, tasks in SAMPLE_DATA.items():
        task_list = TaskList(name=list_name)
        session.add(task_list)
        session.flush()
        assert task_list.id is not None
        for title, description, completed in tasks:
            session.add(
                Task(
                    title=title, description=description, completed=completed, list_id=task_list.id
                )
            )
            added += 1
    session.commit()
    return added


def main() -> None:
    engine = make_engine(get_settings().database_url)
    init_db(engine)
    with Session(engine) as session:
        added = seed(session)
    print(f"Seeded {added} tasks." if added else "Database already has data; nothing added.")


if __name__ == "__main__":
    main()
