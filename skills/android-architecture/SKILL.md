---
name: android-architecture
description: Use when writing or modifying Android ViewModels, repositories, use cases, data sources, or screen state, including any file named *ViewModel, *Repository, *UseCase, *DataSource, or *Dao — enforces official Android architecture, three layers, unidirectional data flow, Kotlin Flow streams, and offline-first data.
---

# Android Architecture

## Core principles

- **Three layers, not Clean Architecture.** UI layer (screens/ViewModels), an *optional* domain layer (use cases), and a data layer (repositories/data sources). This follows the official Android architecture guidance — nothing too experimental, no strict Clean Architecture ceremony.
- **Unidirectional data flow (UDF).** Events flow down from UI to ViewModel to data layer; data flows up as state. All reads are cold `Flow` streams sourced from the data layer, collected up through the domain layer (if present) into the ViewModel, and exposed to the UI as a single observable state holder.
- **Offline-first by default.** The local database is the source of truth for every screen. The network layer only exists to sync the local store — the UI never reads network responses directly.
- **Domain layer is optional.** Add a use case only when business logic combines multiple repositories, or when the same logic is reused by two or more ViewModels. A use case that just forwards one repository call is over-engineering — inject the repository directly instead.

## Red flags

| Thought | Reality |
|---|---|
| "I'll fetch from network and show it directly" | Local store is the source of truth; network syncs the store, UI reads the store. |
| "This screen needs a quick mutable var in the ViewModel" | Expose one `StateFlow<UiState>`; mutation goes through events, not shared vars. |
| "Every repository call needs a UseCase" | Domain layer is optional — a pass-through use case is over-engineering. |
| "I'll catch exceptions in the ViewModel with try/catch" | Errors travel inside the stream (`Result`/`catch`), not around it. |
| "Compose state can live in the composable for this data" | Business/screen state lives in the ViewModel; composables hold only UI-local state. |

## Reference map

| File | Covers |
|---|---|
| `references/ui-layer.md` | ViewModel, `UiState`, `stateIn` — rules ARCH-1..ARCH-6 |
| `references/data-layer.md` | Repositories, offline-first, sync, DataStore — rules ARCH-7..ARCH-12 |
| `references/domain-layer.md` | Use cases: when to add one, when not to — rules ARCH-13..ARCH-15 |

Read the reference file matching the layer you're touching before writing or reviewing code in that layer. Each rule states the principle, why it matters, a shortened excerpt from the Now in Android (NIA) reference app, and a transfer note for applying it outside NIA's own stack (e.g. with Koin/Ktor instead of Hilt/Retrofit).
