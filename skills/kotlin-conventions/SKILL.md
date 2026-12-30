---
name: kotlin-conventions
description: Use when editing any .kt file in a project that uses the Android Gradle plugin (com.android.*), including small fixes and its pure JVM modules; not for Kotlin projects without Android — cross-cutting rules for coroutines and Flow, dispatcher injection, Result-based error handling, naming, dependency injection, and immutability.
---

# Kotlin Conventions

## Core principles

- **Coroutines/Flow.** Never hardcode `Dispatchers.IO`/`Dispatchers.Default` in a class body — inject the dispatcher through a qualifier annotation. Never launch on `GlobalScope` — inject a qualified `@ApplicationScope` `CoroutineScope` for work that must outlive a single caller. `flowOn` belongs in the data layer (it moves upstream work off the caller's dispatcher, not the other way around). Repositories expose cold `Flow`s; only a state holder (ViewModel) converts a stream to hot state with `stateIn`.
- **Errors.** Model fallible/loading async work as a sealed `Result<T>` produced by `Flow<T>.asResult()`. Exceptions ride inside the stream as a `Result.Error` emission, not as a `try/catch` wrapped around collection.
- **Naming.** An interface is a clean noun (`NewsRepository`, `NiaNetworkDataSource`). The implementation's name prefix states its *strategy*, never `Impl`: `OfflineFirst*` (local-store-backed), `Default*` (the one obvious implementation), `Retrofit*`/`Room*` (backing technology), `Demo*` (canned data for the demo build flavor), `Fake*` (in-memory Hilt-injectable test double), `Test*` (in-memory unit-test double).
- **DI.** Constructor injection only — no field injection, no service locators. Bind interface to implementation with `@Binds` on an abstract module function. Distinguish same-typed dependencies (two `CoroutineDispatcher`s, a scope) with a qualifier annotation, never a `@Named("io")` string.
- **Idioms.** Default to `val` and immutable collection types (`List`, not `MutableList`) unless mutation is a proven, local requirement. Model a closed set of states/variants as a `sealed interface`, not an enum with boolean flags. `!!` is forbidden — prefer `?:` with a fallback or `checkNotNull(x) { "message" }` that fails with context. Data models are plain `data class`es living in a pure JVM module (no Android framework dependency).

## Red flags

| Thought | Reality |
|---|---|
| "Dispatchers.IO is fine inline here" | Inject the dispatcher via `@Dispatcher(IO)` — hardcoding it makes the class impossible to run on a test dispatcher. |
| "GlobalScope.launch for fire-and-forget" | Inject a qualified `@ApplicationScope` `CoroutineScope` — `GlobalScope` is untestable and outlives app-level cancellation. |
| "NewsRepositoryImpl is a fine name" | Name the strategy instead: `OfflineFirstNewsRepository`, `RetrofitNiaNetwork`, `DemoNiaNetworkDataSource` — `Impl` says nothing about behavior. |
| "!! because I know it's not null" | Use `?:` with a real fallback, or `checkNotNull(x) { "why this should never be null" }` — `!!` throws with zero context when the assumption breaks. |
| "I'll catch exceptions around the collect{} call" | Exceptions travel inside the stream via `Flow.asResult()` / `catch {}`, not around collection with `try/catch`. |

## Reference map

| File | Covers |
|---|---|
| `references/coroutines-flow.md` | `NiaDispatchers` qualifier, `DispatchersModule`, `@ApplicationScope`, `flowOn`/cold-hot rules — rules KT-1..KT-4 |
| `references/di-conventions.md` | `@Binds` bindings, constructor injection, qualifier vs. `@Named` — rules KT-5..KT-7 |
| `references/naming-idioms.md` | Interface/impl naming table, `Result<T>`/`asResult()`, immutability and `!!`-avoidance idioms — rules KT-8..KT-12 |

Read the reference file matching the code you're touching before writing or reviewing it. Each rule states the principle, why it matters, a shortened excerpt from the Now in Android (NIA) reference app, and a transfer note for applying it outside NIA's own stack (e.g. with Koin/Ktor instead of Hilt/Retrofit).
