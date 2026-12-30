---
name: android-testing
description: Use when writing or editing tests for Android or Kotlin code (any file under test/ or androidTest/), choosing a test strategy, or setting up test infrastructure — enforces test doubles (fakes) instead of mocking frameworks, Turbine for Flow assertions, and screenshot tests.
---

# Android Testing

## Core principles

- **No mocking frameworks.** Do not reach for Mockito or MockK. Write a *fake* — a class that implements the real interface, backed by an in-memory `MutableStateFlow`/`MutableSharedFlow` or a plain `MutableList`. A fake behaves like the real dependency (it holds state, reacts to writes) instead of just recording and replaying stubbed calls.
- **Fakes live in a shared test module, not next to each test.** Fakes belong in a `testing`/`*-test` module so every test that needs a `UserDataRepository` double reuses the same one, rather than each test file hand-rolling its own stub.
- **Test behavior through the public API, never implementation details.** Drive the system under test through its real interface and assert on its observable output (state, emitted values). Never assert that a specific method was called a specific number of times — that couples the test to *how* the code is implemented, not *what* it does.
- **ViewModel tests use a real ViewModel + fake repositories + `MainDispatcherRule`.** Construct the actual `ViewModel` class, inject fakes for every repository/use case dependency, and swap `Dispatchers.Main` for a test dispatcher so `viewModelScope` coroutines run synchronously in the test.
- **Two kinds of test doubles exist in this codebase shape — know which one you're touching.** `core/testing`'s `Test*` repositories are in-memory fakes purpose-built for fast unit tests (no real backing store). `core/data-test`'s `Fake*` repositories are Hilt-injectable doubles that back the demo build flavor and instrumented/Robolectric tests — they typically delegate to a real local data source (e.g. DataStore) preloaded with canned data, not a bare in-memory flow. Don't reuse one where the other is expected: unit tests want `Test*`, demo-flavor/instrumented DI wants `Fake*`.

**Scope:** This skill governs *how* to test; superpowers:test-driven-development governs *when* to write them.

## Red flags

| Thought | Reality |
|---|---|
| "I'll quickly mock this interface" | Write a fake that implements the interface for real; mocking frameworks are not used in this codebase. |
| "I'll verify(repo).getUser() was called" | Interaction/call-count verification tests implementation details, not behavior — assert on the resulting state instead. |
| "Screenshot tests can't run locally, so I'll skip writing them" | They run locally via Robolectric (`./gradlew verifyRoborazziDemoDebug`); only the *baseline images* are CI-generated, never committed from a workstation. |
| "I'll add a `Test*` fake or reuse a `Fake*` interchangeably" | `Test*` (core/testing) is for unit tests; `Fake*` (core/data-test) is for the demo flavor and instrumented tests — they aren't interchangeable. |
| "I'll collect the Flow with `.first()` and hope timing works out" | For anything beyond a single emission, use Turbine's `test { awaitItem() ... }` to assert the full sequence deterministically. |

## Reference map

| File | Covers |
|---|---|
| `references/local-tests.md` | Fakes, `MainDispatcherRule`, ViewModel unit tests, Turbine/Truth — rules TEST-1..TEST-5 |
| `references/ui-tests.md` | Compose UI tests, Roborazzi screenshot tests, Hilt instrumented tests, gradle-managed devices — rules TEST-6..TEST-9 |

Read the reference file matching the kind of test you're writing before writing it. Each rule states the principle, why it matters, a shortened excerpt from the Now in Android (NIA) reference app, and a transfer note for applying it outside NIA's own stack.
