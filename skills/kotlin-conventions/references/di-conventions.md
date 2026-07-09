# Dependency Injection Conventions

Rules for constructor injection, `@Binds` bindings, and qualifiers vs. named strings. Source: Now in Android (NIA) `core/data` module.

### KT-5: Constructor injection only

**Rule:** Every class that needs a dependency declares it as a constructor parameter annotated `@Inject constructor(...)`. Do not use field injection (`@Inject lateinit var`) or a service-locator pattern to reach into a container at call time.

**Why:** Constructor injection makes every dependency visible and required at construction time — the class literally cannot be instantiated without them, which is also what makes it trivial to construct in a test with fakes. Field injection and service locators hide the dependency graph and allow a half-initialized object to exist before injection runs.

```kotlin
class OfflineFirstNewsRepository @Inject constructor(
    private val niaPreferencesDataSource: NiaPreferencesDataSource,
    private val newsResourceDao: NewsResourceDao,
    private val network: NiaNetworkDataSource,
    @Dispatcher(IO) private val ioDispatcher: CoroutineDispatcher,
) : NewsRepository
```

---

### KT-6: Bind interface to implementation with `@Binds` on an abstract module

**Rule:** For every repository/data-source interface that has exactly one production implementation, declare an `abstract class` Hilt module with one `@Binds`-annotated abstract function per interface, taking the concrete implementation type as its parameter and returning the interface type.

**Why:** `@Binds` tells Hilt "when something asks for this interface, hand it this implementation" without writing a manual `@Provides` factory function — Dagger generates the wiring, and the binding is a single line that's easy to audit against the interface list.

**NIA excerpt** (`DataModule.kt`, shortened to two bindings):

```kotlin
@Module
@InstallIn(SingletonComponent::class)
abstract class DataModule {

    @Binds
    internal abstract fun bindsTopicRepository(
        topicsRepository: OfflineFirstTopicsRepository,
    ): TopicsRepository

    @Binds
    internal abstract fun bindsNewsResourceRepository(
        newsRepository: OfflineFirstNewsRepository,
    ): NewsRepository
}
```

Each function name states what it binds (`bindsTopicRepository`), takes the concrete class as its only parameter, and declares the interface as its return type — nothing else in the body, because `@Binds` is a compile-time hint, not code that runs.

---

### KT-7: Disambiguate same-typed dependencies with a qualifier annotation, never a `@Named` string

**Rule:** When two dependencies share the same type (two `CoroutineDispatcher`s, two `CoroutineScope`s), define a dedicated `@Qualifier` annotation to distinguish them at both the provider and the injection site. Do not use Dagger/Hilt's `@Named("io")` string-based qualifier.

**Why:** A qualifier annotation is checked by the compiler — a typo in an annotation name fails to compile, while a typo in a `@Named` string (`"IOO"` vs `"IO"`) compiles fine and fails at runtime with an opaque "missing binding" error. A dedicated annotation like `@Dispatcher(IO)` also self-documents at the call site far better than a bare string.

```kotlin
// Preferred — compiler-checked qualifier
class Example @Inject constructor(
    @Dispatcher(IO) private val ioDispatcher: CoroutineDispatcher,
    @ApplicationScope private val appScope: CoroutineScope,
)

// Avoid — string qualifier, no compile-time safety
class Example @Inject constructor(
    @Named("io") private val ioDispatcher: CoroutineDispatcher,
)
```

**Transfer note:** Koin's equivalent of a compiler-checked qualifier is a `named("io")` qualifier used consistently between `single(named("io")) { ... }` and `get(named("io"))` — Koin's qualifiers are still string-keyed under the hood, so the discipline of defining one constant and reusing it (rather than inlining the literal at every call site) is what preserves the same safety Hilt gets for free from a dedicated annotation.

---

## Sources

- `core/data/src/main/kotlin/.../di/DataModule.kt`
- `core/common/src/main/kotlin/.../network/di/DispatchersModule.kt`
- `core/common/src/main/kotlin/.../network/di/CoroutineScopesModule.kt`
