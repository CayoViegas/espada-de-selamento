# Skill: Python Style

- Follow surrounding repository conventions over external style guides; use PEP 8 where no local convention exists.
- Use Python 3.10+ built-in generic type hints (`str | None`, `set[str]`, `dict[str, list[int]]`, `tuple[int, int]`).
- Prefer simple functions, dataclasses/plain classes, and explicit control flow.
- Keep pure gameplay state and math testable without rendering; avoid clever metaprogramming or unapproved third-party packages.
