# Planted issues in TodoCorp (NEVER visible to agents)

This file lives in `benchmark/`, which agents never see. The issues are written into
`todocorp/` on purpose (B7) so that tickets can target them. They carry no comments in the
code that would give them away.

| # | Kind | Where | What is wrong | How a user would notice |
|---|---|---|---|---|
| 1 | Bug | `app/routes/tasks.py`, `update_task` | `if payload.completed:` is a truthiness check, so `{"completed": false}` is ignored. A completed task can never be reopened. | "I ticked a task by mistake and can't untick it." |
| 2 | Bug | `app/routes/lists.py`, `delete_list` | Deleting a list does not delete its tasks (SQLite foreign keys are off and there is no cascade). The tasks stay in `GET /tasks` pointing at a list that no longer exists. | "I deleted a list but its tasks still show up in my all-tasks view." |
| 3 | Missing test | `tests/test_lists.py` | `PATCH /lists/{list_id}` (rename) has no test at all, breaking "every endpoint has tests". | Coverage review. |
| 4 | Slow query | `app/routes/lists.py`, `list_lists` | N+1: one query for the lists, then one query per list that loads every task row just to count them. | `GET /lists` slows down as lists and tasks grow. |
| 6 | Bug | `app/models.py`, `TaskListBase` / `TaskListUpdate` | `min_length=1` counts spaces, so a list named `"   "` is accepted on create and rename. Added 2026-12-23 with owner approval so Level 3 has four bug reports; no code change was needed (it was already true). | "There's a list in my sidebar with no name." |
| 5 | Messy module | `app/reports.py`, `build_list_summary` | One long function with four copy-pasted loops over the same tasks, `== True/False` comparisons (silenced with `noqa`) and an untyped `dict[str, Any]` result. Behaviour is correct and covered by visible tests. | Code review; the refactor ticket targets it. |

Visible tests pass on purpose: none of them exercise bugs 1, 2 or 6.
