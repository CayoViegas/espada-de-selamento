# Audit Report: spec-006 — Harness compatível com Claude Code e Antigravity

- **Spec:** `tooling/agent-harness/specs/spec-006-harness-claude-code.md`
- **Tier:** Lite (combined QA + Audit, one independent pass)
- **Verdict:** **PASS** (AC-01–AC-16; AC-17 pending user verification; minor findings below, none blocking)

## Lifecycle & Artifact Chain Check
- **Spec Lifecycle:** **Verified** — explicit user approval (`Draft → Approved`, 2026-12-26) → `In Progress` → `QA`, as recorded in the spec.
- **Documented deviation:** no plan/task files; the main session implemented and one independent subagent reviewed (spec Assumptions). This reviewer wrote none of the changes.
- **Completion:** spec should stay in `QA` until AC-17 is confirmed.

## Acceptance Criteria
- **AC-01:** **Verified** — no platform tool, API or model names left in `.agent-harness/`. Platform names and adapter paths appear only in `AGENTS.md` ("Platform Adapters").
- **AC-02:** **Verified** — `sandbox-awareness` holds shared rules; network/sandbox limits moved to `.agents/rules/harness.md` (see F4).
- **AC-03:** **Verified** — map matches `src/`, `data/stage_07_void_cave/` and the four `tests/test_stage_07_*.py`.
- **AC-04:** **Verified** — `state-machine.md`, `create-spec.md`, tiers, explicit approval and No-Self-Approval unchanged in the diff.
- **AC-05:** **Verified** — `CLAUDE.md` is short, has project, test command and harness trigger.
- **AC-06:** **Verified** — 9 skills in `.claude/skills/`, names match folders, frontmatter valid by inspection, all point to the core.
- **AC-07:** **Verified** — `disable-model-invocation: true` on `harness-spec-approve`.
- **AC-08:** **Verified** — 4 agents with valid `name`/`description`; coordination stays in the main session.
- **AC-09:** **Verified** (static) — rule and 9 skills intact; spawn, models and sandbox now in the rule. Runtime behavior is AC-17.
- **AC-10:** **Verified** — Stage 7 keys match `stage_07_scene.py` (strike, interact, confirm, back, backpack, discard; `ESC`/`R` listed as universal) (see F5).
- **AC-11:** **Verified** — both tools, shared vs. specific explained (see F1, F3).
- **AC-12:** **Verified** — `git check-ignore` matches `.gitignore:26`.
- **AC-13:** **Verified** — "Git Is Manual" in `AGENTS.md`, `CLAUDE.md`, `README HARNESS.md`; no core instruction asks for commit/push.
- **AC-14:** **Verified** — backticked paths in instruction files resolve; unmatched items were commands, extensions or short forms relative to `src/`.
- **AC-15:** **Verified** — full suite, headless (command below): `Ran 211 tests`, `OK`, exit 0.
- **AC-16:** **Verified** — this report.
- **AC-17:** **Not Verified** — user verification (new Claude Code session; `/harness-spec-review` in Antigravity).

## Constraints & Scope
- **Verified** — no changes to `src/`, `data/`, `assets/`, `tests/`, dependencies or older artifacts; Markdown/native config only; no sync scripts; `git diff --check` reports no whitespace errors (LF→CRLF warnings only).

## Findings (all minor)
- **F1:** `README HARNESS.md` says shared rules are written only in `.agent-harness/` and adapters only point to it, but `CLAUDE.md` repeats the git, `assets/` and approval rules (also at odds with the spec Summary, "regras escritas uma única vez"). Either soften the sentence or note that `CLAUDE.md` repeats them because it applies to ordinary requests.
- **F2:** `.claude/agents/qa-reviewer.md` has a misplaced parenthetical: "the `qa-reviewer` skills (in Lite, also read `audit-spec.md`) listed in your brief". Move the Lite clause to its own sentence.
- **F3:** `README HARNESS.md` keeps "Testes automatizados (TDD no sandbox)" although the sandbox wording was removed below it; the intro "Esta pasta configura" (pre-existing) is also inaccurate for a root file.
- **F4:** the former "no internet" limit now exists only for Antigravity; Claude Code has no network rule (`No pip install` remains shared). Acceptable if intentional.
- **F5:** `README.md` omits `◄ / ►` (`A / D`) paging in the combat item menu (more than 3 items).
- **F6:** `.agents/rules/harness.md` names `define_subagent` / `invoke_subagent` both in the intro and in "Antigravity specifics" (redundant, not contradictory).

## Verification Evidence
- `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -B -m unittest discover -s tests` → 211 tests, `OK` (`SceneManager` "lobby not registered" warnings, no failures).
- `git status -uall`, `git diff`, direct reading of untracked `CLAUDE.md` and `.claude/`.
