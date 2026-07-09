# android-excellence

A Claude Code plugin that distills Android best practices from [Now in Android](https://github.com/android/nowinandroid) into a set of skills plus a subagent. Every session working on Android code on Ben's machine — greenfield projects and existing codebases alike — automatically applies the right standards for architecture, modularization, Compose, testing, and Kotlin conventions.

## Installation

```
/plugin marketplace add ~/Documents/GitHub/android-excellence
/plugin install android-excellence@android-excellence
```

Push this repo to GitHub when you want to share it with the team (the marketplace add can then point at the GitHub URL instead of the local path).

## Skills + agent

8 skills (5 knowledge skills that trigger automatically based on what you're coding + 3 workflow skills invoked by command) and 1 review subagent.

| Name | Type | When to use |
|---|---|---|
| `android-architecture` | Knowledge | Writing/editing ViewModels, repositories, use cases, data sources, screen state — triggers automatically |
| `android-modularization` | Knowledge | Creating new modules, adding dependencies between modules, editing `build.gradle.kts`/`settings.gradle.kts`/version catalogs — triggers automatically |
| `android-compose` | Knowledge | Writing/editing Compose UI, theming, components — triggers automatically |
| `android-testing` | Knowledge | Writing tests, choosing a test strategy, setting up test infrastructure — triggers automatically |
| `kotlin-conventions` | Knowledge | Writing any Kotlin code in an Android project (including pure JVM modules) — triggers automatically |
| `new-feature` | Workflow | Run `/android-excellence:new-feature` to scaffold a new feature the right way |
| `new-project` | Workflow | Run `/android-excellence:new-project` to bootstrap a greenfield Android project |
| `android-review` | Workflow | Run `/android-review` before merging to review a diff against the Android/Kotlin checklist |
| `android-reviewer` (agent) | Agent | Dispatched automatically by `/android-review` when the diff is large (>~50 lines); reviews independently with clean context and returns findings by `file:line` |

## Daily workflow

### A. New task (feature doesn't exist yet)

1. Open a new session in the project repo. (Projects with graphify: the `post-checkout` hook keeps the graph fresh; if in doubt, compare the commit in `GRAPH_REPORT.md` against `HEAD` — if they differ, run `graphify update .`.)
2. State your requirement. Large or vague requirements — let `brainstorming` run first to produce a spec, then `writing-plans` to produce a plan file, then `executing-plans`.
3. When it's time to create a module/screen: run `/android-excellence:new-feature` to scaffold the skeleton to standard.
4. Code the body: the knowledge skills trigger automatically (no need to invoke them by hand), and TDD sets the rhythm for writing tests.
5. Finish: `verification-before-completion` (build + test + spotless), then `/android-review`, then commit/PR.

### B. Updating an existing feature

1. New session — enter **Plan Mode** (Shift+Tab) to research before editing: use `graphify query "how does flow X work"` / `explain "SomeClass"` (if the project has a graph) instead of grepping wholesale, then Read exactly the files you'll change, and produce a plan.
2. Approve the plan, then execute. If it's a bug — use `systematic-debugging` instead of guess-and-fix.
3. `/android-review` scoped to the branch diff, then verification, then commit.

### C. After coding — do you need to write a log?

**No structural logging needed, but intent logging still matters:**

- **Drop:** hand-written changelogs/docs describing structure (things like "module X now calls Y") — the graph updates itself via the `post-commit` hook (or run `graphify update .` if the hook isn't installed; for doc/image edits, `graphify extract --update` for the semantic pass).
- **Keep:** plan files (for multi-day tasks — the graph doesn't know "how far along you are"), good commit messages (the *why* of a change), and specs for design decisions. The graph only knows what the code *is*, not *why*.

### D. When to clear the session (`/clear`)

- **Clear when:** switching to an unrelated task; you just merged the previous task; context has ballooned from a long exploration where most of it no longer serves the current work.
- **Do NOT clear mid-stream** while executing a plan. If you must stop: the plan file + spec are the state — a new session just needs "continue plan `docs/plans/xxx.md`" and `executing-plans` reloads enough context.
- Rule of thumb: **1 task = 1 session**; a multi-day task = 1 plan file + several sessions.

### E. What the agent needs at the start of a session for immediate context

- **No manual skill invocation needed** — the knowledge skills trigger based on the content of the work; the plugin is installed once and is present in every project.
- Immediate context comes from the **project's CLAUDE.md** (Claude Code loads it automatically): build/test commands per variant, module table, main stack, and a graphify section (if present). `new-project` generates this file for you; for an existing project, use the template at [`skills/new-project/references/claude-md-template.md`](skills/new-project/references/claude-md-template.md) (or run `/init` first, then fill in the rest from the template).
- Continuing a task: the first message of the session should point straight at the in-progress plan/spec file.

## Integration with superpowers, graphify & existing skills

**Role split:** superpowers = *process* (when to do what); android-excellence = *domain* (how to do it to Android standard); graphify = *research* (understanding codebase structure fast, per-project, optional). Process skills always run first; domain skills apply during execution.

| Situation | Skill order | Conflict-avoidance note |
|---|---|---|
| Building a new feature, requirements unclear | `brainstorming` → `writing-plans` → `executing-plans`; android-* triggers while coding | `new-feature` has a gate: it won't scaffold until there's an approved design |
| Researching a codebase before planning | Plan Mode + `graphify query/explain/path` (if a graph exists) → `writing-plans` | Graphify replaces grep in the research phase; when **editing** code, still Read the whole file — the graph doesn't contain code contents |
| Writing code with tests | `test-driven-development` decides *when* to write tests; `android-testing` decides *how* (fakes, Turbine, Truth) | Complementary, not a replacement |
| Fixing a bug | `systematic-debugging` first; android-* supports the patterns while fixing | |
| Reviewing before merge | `/android-review` for Android rules; `requesting-code-review`/coderabbit for general review | Two review layers with different purposes — run both on large PRs |

The full table (including "small feature, requirements already clear", "claiming a task is done", and "edge-to-edge/Navigation 3/AGP 9") is in the design spec at `docs/superpowers/specs/2026-07-08-android-excellence-plugin-design.md` §7.

## CLAUDE.md for an existing project

A project bootstrapped with `/android-excellence:new-project` already has a `CLAUDE.md`. For an **existing** project, copy the template at [`skills/new-project/references/claude-md-template.md`](skills/new-project/references/claude-md-template.md) into the project root, then fill in the build/test/lint commands per variant, the module table, and the main stack — this is exactly the session-start context source (see section E above). You can run `/init` first to let Claude Code detect part of it automatically, then add the missing pieces from the template.

## Later phases (out of current scope)

- A hook that runs `spotlessApply` automatically after editing a Kotlin file.
- A CI/CD skill (Now in Android-style GitHub Actions), plus benchmark/baseline profiles.
- A dedicated skill for Navigation 3 migration (the `navigation-3` skill is already installed on the machine — use it directly).
- Auto-installing graphify in `new-project` (currently only documented in this README — whether to install it is a per-project decision by the user).
