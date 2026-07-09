# Android Review Checklist

Every finding MUST cite one rule ID below + `file:line`. Do not raise a finding that cannot be tied to an entry here.

## Module boundaries

- [Blocker] MOD-2 — a `feature:X:impl` module imports another feature's `impl` module (must go through that feature's `api` module, or `Navigator`, instead).
- [Blocker] MOD-1 — a `core` module imports a `feature:*` or `app` module (dependency direction inverted).
- [Blocker] MOD-3 — a `feature:X:api` module contains anything beyond navigation key types (a screen, a ViewModel, business logic).
- [Blocker] MOD-1 — a class used by two or more features is left inside a single feature module instead of moving to a shared `core` module.

## Architecture

- [Blocker] ARCH-5 — ViewModel exposes mutable state to the UI: a public `MutableStateFlow`, or a `var` the UI can write directly, instead of plain functions for events.
- [Should fix] ARCH-9 — network treated as the source of truth: UI renders a fetch result directly, skipping the local store. (Only acceptable, and then only as [Nit] with justification, when the app is explicitly online-only.)
- [Blocker] ARCH-3 — Android framework type (`Context`, `Activity`, `Fragment`, `View`, etc.) referenced in a ViewModel, beyond the sanctioned `SavedStateHandle`.
- [Should fix] ARCH-12 — `try/catch` wrapped around a data stream inside the ViewModel instead of surfacing errors inside the stream itself (`catch` / `Result`).
- [Should fix] ARCH-15 — pass-through use case: `invoke` body does nothing but forward a single repository call unchanged (over-engineering — inject the repository directly instead).
- [Nit] ARCH-14 — a use case created without justification: it neither combines multiple repositories nor is reused across ≥2 ViewModels (over-engineering — ARCH-14 says add a use case only when one of those holds).
- [Nit] ARCH-15 — an interface with a single implementation and no test-double/build-flavor/strategy reason to exist (closest available rule; ARCH-15 targets pass-through use cases specifically, but shares the anti-over-engineering intent — no dedicated single-impl-interface rule exists).

## Compose

- [Blocker] UI-7 — a composable below route level (i.e. not the top-level screen composable that wires the ViewModel) takes a `ViewModel` parameter directly.
- [Should fix] UI-2 — hardcoded color or dimension literal used instead of a `MaterialTheme`/design-system token.
- [Should fix] UI-7 — `collectAsState()` used instead of `collectAsStateWithLifecycle()` to collect ViewModel state.
- [Should fix] UI-5 — a `LazyColumn`/`LazyVerticalGrid`/`LazyVerticalStaggeredGrid` `items(...)` call is missing a stable `key` derived from the data (or `contentType` when the scope mixes item shapes).
- [Should fix] UI-2 — a public composable is missing a `modifier: Modifier = Modifier` parameter in the expected position.
- [Nit] UI-4 — a new screen-level composable has no `@Preview` (or equivalent catalog/visual-check entry) to allow visual verification without running the full app (closest available rule; UI-4 is catalog-level, not a literal `@Preview` rule).

## Coroutines / Kotlin

- [Blocker] KT-1 — hardcoded `Dispatchers.IO`/`Dispatchers.Default`/`Dispatchers.Main` reference inside a ViewModel or repository instead of an injected, qualified `CoroutineDispatcher`.
- [Blocker] KT-2 — `GlobalScope` used anywhere instead of an injected `@ApplicationScope`.
- [Should fix] KT-11 — `!!` used instead of `?:` with a fallback, or `checkNotNull` with a message.
- [Nit] KT-10 — `var` or a mutable collection type used where a `val`/immutable collection type would work.
- [Nit] KT-8 — implementation class named with a generic `Impl` suffix instead of a strategy-stating prefix (e.g. `OfflineFirst*`, `Retrofit*`, `Fake*`).

## Testing

- [Should fix] TEST-1 / TEST-3 — new logic (ViewModel, repository, or use case) added with no accompanying test.
- [Blocker] TEST-1 — a mocking framework (Mockito, MockK, etc.) introduced instead of a fake that implements the real interface.
- [Should fix] TEST-3 — interaction-verify assertions (`verify(x).y()`) used instead of asserting on observable state/output.
- [Blocker] TEST-7 — screenshot baseline PNGs generated on a workstation are committed, instead of letting CI generate and commit them.

## Severity legend + escalation

- **Blocker** — must be fixed before merge; breaks an architectural boundary, testability guarantee, or correctness contract.
- **Should fix** — a real defect against the checklist; fix in this PR unless there's a documented, time-boxed reason not to.
- **Nit** — polish; the author may accept or defer at their discretion.
- The reviewer may raise or lower any entry's default severity, but only with a one-line justification tied to the specific change (e.g. "downgraded to Nit — this `!!` is on a value already null-checked three lines above" or "raised to Blocker — this pass-through use case is on the hot path of five call sites").
