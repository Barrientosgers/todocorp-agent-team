"""File access for agents, limited to one workspace."""

from pathlib import Path

WRITABLE_DIRS = ("app", "tests")
WRITABLE_FILES = ("README.md",)
MAX_FILE_CHARS = 60_000


class WorkspaceError(Exception):
    pass


class Workspace:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def _resolve(self, relative: str) -> Path:
        if Path(relative).is_absolute():
            raise WorkspaceError(f"use a path relative to the project, not {relative}")
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root):
            raise WorkspaceError(f"{relative} is outside the workspace")
        # macOS ignores case in file names, so compare lowercased.
        if ".git" in (part.lower() for part in path.relative_to(self.root).parts):
            raise WorkspaceError("git internals are off limits")
        return path

    def read(self, relative: str) -> str:
        return self._resolve(relative).read_text()

    def write(self, relative: str, content: str) -> None:
        path = self._resolve(relative)
        parts = path.relative_to(self.root).parts
        # pyproject.toml and friends stay read-only: an agent must not loosen its own checks.
        if not (parts and (parts[0] in WRITABLE_DIRS or "/".join(parts) in WRITABLE_FILES)):
            raise WorkspaceError(f"{relative} is not writable (only app/, tests/, README.md)")
        if len(content) > MAX_FILE_CHARS:
            raise WorkspaceError(f"{relative} would be too large")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def edit(self, relative: str, search: str, replace: str) -> None:
        """Replace the single occurrence of `search`; an empty `search` appends (or creates)."""
        path = self._resolve(relative)
        current = path.read_text() if path.is_file() else ""
        if not search:
            joined = f"{current.rstrip()}\n\n\n{replace}" if current.strip() else replace
            self.write(relative, joined.rstrip("\n") + "\n")
            return
        found = current.count(search)
        # Small models often write "\n" as two characters. Convert only when the text matches
        # nothing as sent and exactly once with real line breaks, so correct code is never touched.
        if found == 0 and "\n" not in search and "\\n" in search:
            unescaped = search.replace("\\n", "\n")
            if current.count(unescaped) == 1:
                search, found = unescaped, 1
                if "\n" not in replace:
                    replace = replace.replace("\\n", "\n")
        if found != 1:
            raise WorkspaceError(
                f"{relative}: the search text was found {found} times, it must appear exactly once"
            )
        self.write(relative, current.replace(search, replace))

    def source_files(self) -> list[str]:
        """What the Developer is shown: conventions, application code and tests."""
        files = [self.root / "CONVENTIONS.md"]
        for folder in WRITABLE_DIRS:
            files += sorted((self.root / folder).rglob("*.py"))
        return [str(f.relative_to(self.root)) for f in files if f.is_file() and f.stat().st_size]
