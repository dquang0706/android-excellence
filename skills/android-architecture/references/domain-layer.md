# Domain Layer

Rules for use cases — the optional middle layer between UI and data. Source: Now in Android (NIA) `core/domain` module.

### ARCH-13: A use case is a stateless class exposing `operator fun invoke(...): Flow<T>`

**Rule:** When a use case is warranted (see ARCH-14), implement it as a small, stateless class whose single public entry point is `operator fun invoke(...)`, taking its dependencies (repositories) via constructor injection and returning a `Flow<T>` (or `suspend fun invoke` for one-shot actions).

**Why:** `operator fun invoke` lets the use case be called like a function (`getFollowableTopics()`), keeping call sites as terse as a repository call while still being a distinct, independently testable, independently injectable class. Statelessness means the use case can be safely shared/reused without lifecycle concerns of its own — it has no state to get stale.

**NIA excerpt** (`GetFollowableTopicsUseCase.kt`):

```kotlin
class GetFollowableTopicsUseCase @Inject constructor(
    private val topicsRepository: TopicsRepository,
    private val userDataRepository: UserDataRepository,
) {
    operator fun invoke(sortBy: TopicSortField = NONE): Flow<List<FollowableTopic>> = combine(
        userDataRepository.userData,
        topicsRepository.getTopics(),
    ) { userData, topics ->
        val followedTopics = topics.map { topic ->
            FollowableTopic(topic = topic, isFollowed = topic.id in userData.followedTopics)
        }
        when (sortBy) {
            NAME -> followedTopics.sortedBy { it.topic.name }
            else -> followedTopics
        }
    }
}
```

Called from a ViewModel exactly like a repository method: `getFollowableTopics()`.

**Transfer note:** `operator fun invoke` constructor-injected use cases work identically under Koin (`factory { GetFollowableTopicsUseCase(get(), get()) }`) — only the DI wiring syntax changes.

---

### ARCH-14: Create a use case only when combining repositories or reusing logic across ≥2 ViewModels

**Rule:** Add a domain-layer use case only for one of two reasons: (a) it combines data from more than one repository (as `GetFollowableTopicsUseCase` combines `TopicsRepository` and `UserDataRepository`), or (b) the exact same derivation logic is needed by two or more ViewModels and would otherwise be duplicated.

**Why:** The domain layer exists to hold logic that doesn't belong to any single repository and isn't specific to any single screen. If neither condition holds, a use case adds an indirection layer with no behavior of its own to justify it — the ViewModel can call the repository directly.

**NIA excerpt:** `GetFollowableTopicsUseCase` qualifies under reason (a) — its `combine` call joins `userDataRepository.userData` with `topicsRepository.getTopics()`; neither repository alone can produce a `FollowableTopic` (topic + followed-state).

**Transfer note:** This is a design judgment call, not framework-specific — apply the same "combines repos or reused ≥2x" test regardless of DI/networking stack.

---

### ARCH-15: Never write a pass-through use case

**Rule:** Do not create a use case whose `invoke` body does nothing but forward a single repository call unchanged. Inject the repository directly into the ViewModel instead.

**Why:** A pass-through use case adds a class, a constructor, and a DI binding with zero behavioral value — it's pure indirection that makes navigation harder (one more file to jump through) without improving testability or reuse, since the ViewModel could fake the repository just as easily.

**Anti-example (do not write this):**

```kotlin
// Anti-pattern: adds nothing over injecting the repository directly.
class GetUserUseCase(private val repo: UserRepository) {
    operator fun invoke() = repo.user
}
```

Fix: inject `UserRepository` directly into the ViewModel and call `repo.user` there — no use case needed.

**Transfer note:** The "does this add logic, or just forward a call" test applies to any stack; a pass-through wrapper is equally unjustified whether the repository is backed by Room+Retrofit or SQLDelight+Ktor.
