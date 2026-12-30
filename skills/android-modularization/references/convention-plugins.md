# Convention Plugins

How NIA centralizes build configuration in an included build (`build-logic`) instead of copy-pasting `build.gradle.kts` blocks or using `subprojects { }`. Source: Now in Android (NIA) `build-logic/convention/`.

### MOD-5: Shared build config lives in one included build, not in `subprojects { }` or copy-paste

**Rule:** Put any build configuration shared by more than one module into a convention plugin inside `build-logic/convention`, written in typed Kotlin, and apply it by ID from each module's `build.gradle.kts`. Do not reach for root-project `subprojects { }`/`allprojects { }` blocks, and do not copy an `android { ... }` block from one module's build file into another's.

**Why:** `subprojects { }` applies configuration blindly to every module regardless of whether it's relevant, is hard to override per-module, and isn't type-checked against the module's actual plugin/extension types. A convention plugin is an ordinary Kotlin class applying ordinary Gradle APIs — it gets IDE autocomplete and compile-time checking, and each module opts in explicitly by declaring the plugin, which also documents in the `plugins { }` block exactly what behavior that module has.

**Transfer note:** The included-build pattern (a `build-logic` Gradle project whose plugins are applied to the main build) is a general Gradle technique — it works the same whether the app uses Hilt or Koin, Retrofit or Ktor, since it configures the build system, not application code.

---

### MOD-6: A convention plugin is a `Plugin<Project>` that applies plugins and configures extensions/dependencies

**Rule:** Write each convention plugin as a class implementing `Plugin<Project>`, whose `apply()` applies the underlying Gradle/AGP plugins it wraps, configures the relevant AGP extension (e.g. `LibraryExtension`), and adds the dependencies every module of that type needs.

**Why:** This is the full recipe a module needs to be "a NIA Android library module" (or feature module, etc.) captured in one reusable, testable unit — new modules of that type get consistent `compileSdk`/`minSdk`, lint config, resource-prefix convention, and baseline dependencies automatically, with no chance of one module's copy-pasted block drifting out of sync with another's.

**NIA excerpt** (`AndroidLibraryConventionPlugin.kt`, shortened):

```kotlin
abstract class AndroidLibraryConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) {
        with(target) {
            apply(plugin = "com.android.library")
            apply(plugin = "nowinandroid.android.lint")

            extensions.configure<LibraryExtension> {
                configureKotlinAndroid(this)
                testOptions.targetSdk = 36
                lint.targetSdk = 36
                defaultConfig.testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
                testOptions.animationsDisabled = true
                configureFlavors(this)
                configureGradleManagedDevices(this)
                // Resource prefix derived from the module path, e.g. "core_module1_"
                resourcePrefix =
                    path.split("""\W""".toRegex()).drop(1).distinct()
                        .joinToString(separator = "_").lowercase() + "_"
            }
            dependencies {
                "androidTestImplementation"(libs.findLibrary("kotlin.test").get())
                "testImplementation"(libs.findLibrary("kotlin.test").get())
                "testImplementation"(libs.findLibrary("junit").get())
                "implementation"(libs.findLibrary("androidx.tracing.ktx").get())
            }
        }
    }
}
```

**Built-in Kotlin:** since AGP 9, the Android plugins compile Kotlin themselves. Do not apply `org.jetbrains.kotlin.android`; AGP 9 fails with "no longer required for Kotlin support". Pure JVM modules still apply `org.jetbrains.kotlin.jvm`. For upgrading an older project, use the `agp-9-upgrade` skill if installed.

**Transfer note:** The AGP `LibraryExtension` configuration is Android-Gradle-specific and applies unchanged regardless of DI/networking choices; only the dependency list at the bottom would change if you swap libraries (e.g. add Koin's Gradle-side dependency instead of Hilt's).

---

### MOD-7: Register each convention plugin under a stable ID, then apply it by that ID

**Rule:** In `build-logic/convention/build.gradle.kts`, register every convention plugin class in the `gradlePlugin { plugins { register(...) } }` block, giving it a `nowinandroid.*`-style plugin ID (resolved from the version catalog) and pointing `implementationClass` at the plugin class. Consuming modules then apply it via `alias(libs.plugins.<catalog-entry>)`, never by referencing the class directly.

**Why:** Registering under an ID (rather than applying the class directly) lets every consuming module use the terse, IDE-autocompleted `alias(libs.plugins.nowinandroid.android.library)` syntax from the version catalog, and keeps the plugin ID namespace (`nowinandroid.*`) explicit and greppable across the whole repo.

**NIA excerpt** (`build-logic/convention/build.gradle.kts`):

```kotlin
gradlePlugin {
    plugins {
        register("androidLibrary") {
            id = libs.plugins.nowinandroid.android.library.asProvider().get().pluginId
            implementationClass = "AndroidLibraryConventionPlugin"
        }
        register("hilt") {
            id = libs.plugins.nowinandroid.hilt.get().pluginId
            implementationClass = "HiltConventionPlugin"
        }
        // ...one register(...) block per convention plugin
    }
}
```

**Usage in a module** (`core/database/build.gradle.kts`):

```kotlin
plugins {
    alias(libs.plugins.nowinandroid.android.library)
    alias(libs.plugins.nowinandroid.android.library.jacoco)
    alias(libs.plugins.nowinandroid.android.room)
    alias(libs.plugins.nowinandroid.hilt)
}

android {
    namespace = "com.google.samples.apps.nowinandroid.core.database"
}
```

**Rename note:** `nowinandroid.*` is NIA's own plugin-ID namespace (matching `group = "com.google.samples.apps.nowinandroid.buildlogic"` in `build-logic/convention/build.gradle.kts`). Adopting this pattern in your own project, rename the namespace to your own package/organization (e.g. `myapp.android.library`) — don't ship modules that alias `nowinandroid.*` plugin IDs from your own app.

---

### MOD-8: The NIA convention-plugin menu

**Rule:** Reach for the plugin matching what the module *is*, and stack multiple plugins on one module when it needs more than one capability (as `core/database` does above with library + jacoco + room + hilt).

**Why:** Each plugin is scoped to one concern, so modules compose exactly the capabilities they need instead of inheriting a monolithic "one config fits all" setup.

NIA's plugin menu (`build-logic/convention/src/main/kotlin/`):

| Plugin | Purpose |
|---|---|
| `android-application` | Base config for the `app`/application module |
| `android-application-compose` | Adds Compose support to an application module |
| `android-library` | Base config for an Android library module (`com.android.library` + lint + test deps) |
| `android-library-compose` | Adds Compose support to a library module |
| `android-feature-api` | Applies `android-library` + Kotlin serialization for a feature's `api` module |
| `android-feature-impl` | Applies `android-library` + Hilt, plus feature-standard UI/lifecycle dependencies (`core:ui`, `core:designsystem`, Navigation3 runtime, etc.) |
| `hilt` | Applies KSP + Hilt compiler/runtime, for both JVM and Android modules |
| `android-room` | Applies Room's Gradle plugin/KSP for a module using local persistence |
| `jacoco` (`android-application-jacoco` / `android-library-jacoco`) | Code-coverage reporting |
| `android-lint` | Shared lint configuration |

**Transfer note:** The set of concerns (application vs. library vs. feature-api vs. feature-impl, plus opt-in DI/persistence/coverage plugins) generalizes to any modularized Android app; only the specific plugin implementations (Hilt vs. Koin setup, Room vs. SQLDelight setup) would differ.

---

### MOD-9: Version catalog structure — `[versions]`, `[libraries]`, `[plugins]`

**Rule:** Declare every dependency version once under `[versions]`, reference it from entries under `[libraries]` (for regular dependencies) and `[plugins]` (for Gradle plugins, including the project's own convention plugins), and consume both only through the generated `libs.` accessor — never with hardcoded version strings scattered across build files.

**Why:** A single source of truth for versions means bumping a library or plugin version is a one-line change in `gradle/libs.versions.toml`, and the generated type-safe `libs.` accessors catch typos in dependency coordinates at build-configuration time instead of failing a sync with an opaque "could not resolve" error.

**NIA excerpt** (`gradle/libs.versions.toml`, structure only):

```toml
[versions]
androidGradlePlugin = "9.3.2"
hilt = "2.59"

[libraries]
androidx-tracing-ktx = { group = "androidx.tracing", name = "tracing-ktx", version.ref = "androidxTracing" }

[plugins]
android-library = { id = "com.android.library", version.ref = "androidGradlePlugin" }
nowinandroid-android-library = { id = "nowinandroid.android.library" }
```

Note the project's own convention plugins (`nowinandroid-android-library`, etc.) are listed under `[plugins]` with no `version.ref` — they're resolved from the included `build-logic` build, not an external repository.

**Transfer note:** The three-section TOML structure is a standard Gradle version-catalog feature, independent of any Android-specific stack choice; only the actual library/plugin coordinates would change for a different DI/networking stack.

---

### MOD-10: Gradle problems fail the build when they are introduced

**Rule:** Turn on the configuration cache and make its problems errors, in `gradle.properties`:

```properties
org.gradle.parallel=true
org.gradle.caching=true
org.gradle.configuration-cache=true
org.gradle.configuration-cache.problems=fail
```

**Why:** The configuration cache skips configuring every module on each build, which matters more as modules are added. As a warning, incompatible build logic accumulates unnoticed until the cache is useless. As an error, it is fixed by whoever adds it.

**Transfer note:** On an existing project, start with `problems=warn`, fix what is reported, then switch to `fail`. NIA also sets `org.gradle.isolated-projects=true`; enable that only once every plugin the project uses supports it.

---

### MOD-12: Upgrade AGP, Kotlin, KSP and Hilt together, and prove it with a build

**Rule:** Treat these four as one unit, together with `compileSdk`. After changing any of them, build debug **and** release and run the unit tests before committing.

**Why:** "Latest of everything" often does not work. For example, Hilt 2.61 rejects classes compiled with Kotlin 2.5, although both were the newest releases in December 2026. Recent Compose versions also require a newer `compileSdk`. These failures appear at build time only, and R8 problems only in release builds.

---

## Sources

- `build-logic/convention/src/main/kotlin/AndroidLibraryConventionPlugin.kt`
- `build-logic/convention/src/main/kotlin/AndroidFeatureApiConventionPlugin.kt`
- `build-logic/convention/src/main/kotlin/AndroidFeatureImplConventionPlugin.kt`
- `build-logic/convention/src/main/kotlin/HiltConventionPlugin.kt`
- `build-logic/convention/build.gradle.kts`
- `core/database/build.gradle.kts`
- `gradle/libs.versions.toml`
