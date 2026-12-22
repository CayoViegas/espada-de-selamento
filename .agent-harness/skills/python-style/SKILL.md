# Skill: Python Style

## Definition

Write idiomatic Python 3.10+ consistent with **A Espada de Selamento**.

## Rules

- Prefer repository conventions over external style guides.
- Use Python 3.10+ built-in generic type hints (`str | None`, `set[str]`, `dict[str, list[int]]`, `tuple[int, int]`) consistent with `core/` and `stages/`.
- Prefer PEP 8 naming and formatting when no local convention exists.
- Prefer simple functions, dataclasses/plain classes, and explicit control flow.
- Keep pure gameplay state and math easy to test independently of rendering.
- Do not introduce clever metaprogramming or third-party dependencies beyond `pygame-ce` unless approved by the spec.
