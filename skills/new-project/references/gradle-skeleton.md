# Gradle Skeleton Templates

Copy-paste source for the `new-project` skill. Every file below is a complete, minimal
template — fill in `{{PACKAGE}}`, `{{APP_NAME}}`, `{{MIN_SDK}}` (and `{{VARIANT}}` only if
flavors were requested) and write it to the matching path in the new project. Shortened from
Now in Android (NIA); see `android-modularization`'s `references/convention-plugins.md` for
the full explanation of *why* this shape exists — this file is only the template.

Version numbers below are copied from NIA's current `gradle/libs.versions.toml` at the time
this skill was written. If they've drifted, prefer whatever is actually current, but keep
versions coherent with each other (AGP/Kotlin/Compose BOM/Hilt/KSP move together).

`{{PACKAGE}}` is a full dotted package (e.g. `com.example.myapp`). When it appears inside a
Kotlin `package`/`import` statement, substitute it as-is. When it appears in a directory
path (e.g. the convention-plugin source directory), convert dots to `/` first — don't nest
it under an extra `com/` segment, it already starts with one.

---

## `settings.gradle.kts`

```kotlin
pluginManagement {
    includeBuild("build-logic")
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode = RepositoriesMode.FAIL_ON_PROJECT_REPOS
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "{{APP_NAME}}"

include(":app")
include(":core:model")
include(":core:designsystem")
include(":feature:sample")

// Uncomment if the project answered "yes" to needs-network / needs-database:
// include(":core:data")
// include(":core:network")
// include(":core:database")
```

---

## `gradle/libs.versions.toml`

Real current versions, copied from NIA. Trim libraries this skeleton doesn't use (e.g. Room,
Retrofit) if the project answered "no" to database/network in step 1.

```toml
[versions]
agp = "9.0.0"
kotlin = "2.3.0"
ksp = "2.3.4"
hilt = "2.59"
coreKtx = "1.15.0"
lifecycle = "2.10.0"
activityCompose = "1.9.3"
composeBom = "2025.09.01"
coroutines = "1.10.1"
espresso = "3.6.1"
junit4 = "4.13.2"
truth = "1.4.4"
turbine = "1.2.0"
# Only needed if the project answered "yes" to needs-network:
retrofit = "2.11.0"
okhttp = "4.12.0"
kotlinxSerializationJson = "1.8.0"
# Only needed if the project answered "yes" to needs-database:
room = "2.8.3"

[libraries]
androidx-core-ktx = { group = "androidx.core", name = "core-ktx", version.ref = "coreKtx" }
androidx-lifecycle-runtimeKtx = { group = "androidx.lifecycle", name = "lifecycle-runtime-ktx", version.ref = "lifecycle" }
androidx-lifecycle-viewModelCompose = { group = "androidx.lifecycle", name = "lifecycle-viewmodel-compose", version.ref = "lifecycle" }
androidx-activity-compose = { group = "androidx.activity", name = "activity-compose", version.ref = "activityCompose" }
androidx-compose-bom = { group = "androidx.compose", name = "compose-bom", version.ref = "composeBom" }
androidx-compose-ui = { group = "androidx.compose.ui", name = "ui" }
androidx-compose-ui-tooling = { group = "androidx.compose.ui", name = "ui-tooling" }
androidx-compose-ui-tooling-preview = { group = "androidx.compose.ui", name = "ui-tooling-preview" }
androidx-compose-material3 = { group = "androidx.compose.material3", name = "material3" }
kotlinx-coroutines-core = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-core", version.ref = "coroutines" }
kotlinx-coroutines-android = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-android", version.ref = "coroutines" }
hilt-android = { group = "com.google.dagger", name = "hilt-android", version.ref = "hilt" }
hilt-compiler = { group = "com.google.dagger", name = "hilt-compiler", version.ref = "hilt" }
junit = { module = "junit:junit", version.ref = "junit4" }
androidx-test-espresso-core = { group = "androidx.test.espresso", name = "espresso-core", version.ref = "espresso" }
truth = { group = "com.google.truth", name = "truth", version.ref = "truth" }
turbine = { group = "app.cash.turbine", name = "turbine", version.ref = "turbine" }
kotlinx-coroutines-test = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-test", version.ref = "coroutines" }

# Only if needs-network:
retrofit-core = { group = "com.squareup.retrofit2", name = "retrofit", version.ref = "retrofit" }
retrofit-kotlin-serialization = { group = "com.squareup.retrofit2", name = "converter-kotlinx-serialization", version.ref = "retrofit" }
okhttp-logging = { group = "com.squareup.okhttp3", name = "logging-interceptor", version.ref = "okhttp" }
kotlinx-serialization-json = { group = "org.jetbrains.kotlinx", name = "kotlinx-serialization-json", version.ref = "kotlinxSerializationJson" }

# Only if needs-database:
room-runtime = { group = "androidx.room", name = "room-runtime", version.ref = "room" }
room-ktx = { group = "androidx.room", name = "room-ktx", version.ref = "room" }
room-compiler = { group = "androidx.room", name = "room-compiler", version.ref = "room" }

# Dependencies of the included build-logic
android-gradlePlugin = { group = "com.android.tools.build", name = "gradle-api", version.ref = "agp" }
kotlin-gradlePlugin = { group = "org.jetbrains.kotlin", name = "kotlin-gradle-plugin", version.ref = "kotlin" }
compose-gradlePlugin = { module = "org.jetbrains.kotlin:compose-compiler-gradle-plugin", version.ref = "kotlin" }
ksp-gradlePlugin = { group = "com.google.devtools.ksp", name = "com.google.devtools.ksp.gradle.plugin", version.ref = "ksp" }

[plugins]
android-application = { id = "com.android.application", version.ref = "agp" }
android-library = { id = "com.android.library", version.ref = "agp" }
kotlin-android = { id = "org.jetbrains.kotlin.android", version.ref = "kotlin" }
compose-compiler = { id = "org.jetbrains.kotlin.plugin.compose", version.ref = "kotlin" }
ksp = { id = "com.google.devtools.ksp", version.ref = "ksp" }
hilt = { id = "com.google.dagger.hilt.android", version.ref = "hilt" }
kotlin-serialization = { id = "org.jetbrains.kotlin.plugin.serialization", version.ref = "kotlin" }

# Plugins defined by this project's build-logic
{{PACKAGE}}-android-application = { id = "{{PACKAGE}}.android.application" }
{{PACKAGE}}-android-library = { id = "{{PACKAGE}}.android.library" }
{{PACKAGE}}-android-feature = { id = "{{PACKAGE}}.android.feature" }
{{PACKAGE}}-hilt = { id = "{{PACKAGE}}.hilt" }
```

---

## `build-logic/settings.gradle.kts`

```kotlin
pluginManagement {
    repositories {
        gradlePluginPortal()
        google()
        mavenCentral()
    }
}

dependencyResolutionManagement {
    repositories {
        google()
        mavenCentral()
    }
    versionCatalogs {
        create("libs") {
            from(files("../gradle/libs.versions.toml"))
        }
    }
}

rootProject.name = "build-logic"
include(":convention")
```

---

## `build-logic/convention/build.gradle.kts`

Registers the 4 convention plugins this skeleton needs — nothing more (no jacoco, no
flavors, no firebase, no lint plugin).

```kotlin
plugins {
    `kotlin-dsl`
}

group = "{{PACKAGE}}.buildlogic"

java {
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
}

dependencies {
    compileOnly(libs.android.gradlePlugin)
    compileOnly(libs.kotlin.gradlePlugin)
    compileOnly(libs.compose.gradlePlugin)
    compileOnly(libs.ksp.gradlePlugin)
}

gradlePlugin {
    plugins {
        register("androidApplication") {
            id = libs.plugins.{{PACKAGE}}.android.application.get().pluginId
            implementationClass = "AndroidApplicationConventionPlugin"
        }
        register("androidLibrary") {
            id = libs.plugins.{{PACKAGE}}.android.library.get().pluginId
            implementationClass = "AndroidLibraryConventionPlugin"
        }
        register("androidFeature") {
            id = libs.plugins.{{PACKAGE}}.android.feature.get().pluginId
            implementationClass = "AndroidFeatureConventionPlugin"
        }
        register("hilt") {
            id = libs.plugins.{{PACKAGE}}.hilt.get().pluginId
            implementationClass = "HiltConventionPlugin"
        }
    }
}
```

---

## Convention plugins (`build-logic/convention/src/main/kotlin/`)

### `buildlogic/ProjectExtensions.kt` (under `{{PACKAGE}}` as a directory path, dots → `/`) — shared `libs` accessor

Every convention plugin below calls `libs.findLibrary(...)` to resolve dependencies from the
version catalog by name. This is the one shared extension property that makes that work —
write it once, import it from each plugin file.

```kotlin
package {{PACKAGE}}.buildlogic

import org.gradle.api.Project
import org.gradle.api.artifacts.VersionCatalog
import org.gradle.api.artifacts.VersionCatalogsExtension
import org.gradle.kotlin.dsl.getByType

val Project.libs
    get(): VersionCatalog = extensions.getByType<VersionCatalogsExtension>().named("libs")
```

### `buildlogic/KotlinAndroid.kt` (same directory as above) — shared configure fn

Shared by every Android convention plugin below. This is the one place `compileSdk`/`minSdk`
live, so bumping them is a one-line change.

```kotlin
package {{PACKAGE}}.buildlogic

import com.android.build.api.dsl.CommonExtension
import org.gradle.api.JavaVersion
import org.gradle.api.Project
import org.gradle.kotlin.dsl.configure
import org.jetbrains.kotlin.gradle.dsl.JvmTarget
import org.jetbrains.kotlin.gradle.dsl.KotlinAndroidProjectExtension

internal fun Project.configureKotlinAndroid(
    commonExtension: CommonExtension,
) {
    commonExtension.apply {
        compileSdk = 36

        defaultConfig {
            minSdk = {{MIN_SDK}}
        }

        compileOptions {
            sourceCompatibility = JavaVersion.VERSION_17
            targetCompatibility = JavaVersion.VERSION_17
        }
    }

    configure<KotlinAndroidProjectExtension> {
        compilerOptions {
            jvmTarget = JvmTarget.JVM_17
        }
    }
}
```

### `AndroidApplicationConventionPlugin.kt`

```kotlin
import com.android.build.api.dsl.ApplicationExtension
import {{PACKAGE}}.buildlogic.configureKotlinAndroid
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.kotlin.dsl.apply
import org.gradle.kotlin.dsl.configure

abstract class AndroidApplicationConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) {
        with(target) {
            apply(plugin = "com.android.application")
            apply(plugin = "org.jetbrains.kotlin.android")
            apply(plugin = "org.jetbrains.kotlin.plugin.compose")

            extensions.configure<ApplicationExtension> {
                configureKotlinAndroid(this)
                defaultConfig.targetSdk = 36
                buildFeatures.compose = true
            }
        }
    }
}
```

### `AndroidLibraryConventionPlugin.kt`

```kotlin
import com.android.build.api.dsl.LibraryExtension
import {{PACKAGE}}.buildlogic.configureKotlinAndroid
import {{PACKAGE}}.buildlogic.libs
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.kotlin.dsl.apply
import org.gradle.kotlin.dsl.configure
import org.gradle.kotlin.dsl.dependencies

abstract class AndroidLibraryConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) {
        with(target) {
            apply(plugin = "com.android.library")
            apply(plugin = "org.jetbrains.kotlin.android")

            extensions.configure<LibraryExtension> {
                configureKotlinAndroid(this)
                testOptions.targetSdk = 36
                defaultConfig.testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
            }

            dependencies {
                "testImplementation"(libs.findLibrary("junit").get())
                "testImplementation"(libs.findLibrary("truth").get())
                "testImplementation"(libs.findLibrary("kotlinx.coroutines.test").get())
            }
        }
    }
}
```

### `AndroidFeatureConventionPlugin.kt`

One feature plugin, not NIA's `api`/`impl` split — this skeleton has a single sample feature
module and no cross-feature navigation to isolate yet.

```kotlin
import com.android.build.api.dsl.LibraryExtension
import {{PACKAGE}}.buildlogic.libs
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.kotlin.dsl.apply
import org.gradle.kotlin.dsl.configure
import org.gradle.kotlin.dsl.dependencies

class AndroidFeatureConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) {
        with(target) {
            apply(plugin = "{{PACKAGE}}.android.library")
            apply(plugin = "{{PACKAGE}}.hilt")
            apply(plugin = "org.jetbrains.kotlin.plugin.compose")

            extensions.configure<LibraryExtension> {
                buildFeatures.compose = true
            }

            dependencies {
                "implementation"(project(":core:designsystem"))
                "implementation"(project(":core:model"))
                "implementation"(libs.findLibrary("androidx.lifecycle.viewModelCompose").get())
                "implementation"(libs.findLibrary("androidx.activity.compose").get())
            }
        }
    }
}
```

### `HiltConventionPlugin.kt`

```kotlin
import com.android.build.gradle.api.AndroidBasePlugin
import {{PACKAGE}}.buildlogic.libs
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.kotlin.dsl.apply
import org.gradle.kotlin.dsl.dependencies

class HiltConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) {
        with(target) {
            apply(plugin = "com.google.devtools.ksp")

            dependencies {
                "ksp"(libs.findLibrary("hilt.compiler").get())
            }

            pluginManager.withPlugin("com.android.base") {
                apply(plugin = "dagger.hilt.android.plugin")
                dependencies {
                    "implementation"(libs.findLibrary("hilt.android").get())
                }
            }
        }
    }
}
```

---

## Root `build.gradle.kts`

```kotlin
plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.android.library) apply false
    alias(libs.plugins.kotlin.android) apply false
    alias(libs.plugins.compose.compiler) apply false
    alias(libs.plugins.ksp) apply false
    alias(libs.plugins.hilt) apply false
}
```

---

## Module `build.gradle.kts` — one per type

### `app/build.gradle.kts`

```kotlin
plugins {
    alias(libs.plugins.{{PACKAGE}}.android.application)
    alias(libs.plugins.{{PACKAGE}}.hilt)
}

android {
    namespace = "{{PACKAGE}}"

    defaultConfig {
        applicationId = "{{PACKAGE}}"
        versionCode = 1
        versionName = "1.0"
        // If flavors were requested, add here:
        // testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }
}

dependencies {
    implementation(project(":core:model"))
    implementation(project(":core:designsystem"))
    implementation(project(":feature:sample"))

    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.lifecycle.runtimeKtx)
    implementation(libs.androidx.activity.compose)
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.material3)

    testImplementation(libs.junit)
    androidTestImplementation(libs.androidx.test.espresso.core)
}
```

### `core/designsystem/build.gradle.kts` (core library, Compose-enabled)

```kotlin
plugins {
    alias(libs.plugins.{{PACKAGE}}.android.library)
}

android {
    namespace = "{{PACKAGE}}.core.designsystem"

    buildFeatures.compose = true
}

dependencies {
    implementation(platform(libs.androidx.compose.bom))
    api(libs.androidx.compose.material3)
    api(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.ui.tooling.preview)
    debugImplementation(libs.androidx.compose.ui.tooling)
}
```

### `core/model/build.gradle.kts` (plain core library, no Compose)

```kotlin
plugins {
    alias(libs.plugins.{{PACKAGE}}.android.library)
}

android {
    namespace = "{{PACKAGE}}.core.model"
}
```

### `feature/sample/build.gradle.kts`

```kotlin
plugins {
    alias(libs.plugins.{{PACKAGE}}.android.feature)
}

android {
    namespace = "{{PACKAGE}}.feature.sample"
}

dependencies {
    // Only if the project answered "yes" to needs-network/needs-database:
    // implementation(project(":core:data"))
}
```

---

## `app/src/main/AndroidManifest.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <application
        android:allowBackup="true"
        android:icon="@mipmap/ic_launcher"
        android:label="{{APP_NAME}}"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:supportsRtl="true"
        android:theme="@style/Theme.App">

        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

    </application>

</manifest>
```

---

## `app/src/main/kotlin/{{PACKAGE}}/MainActivity.kt`

```kotlin
package {{PACKAGE}}

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import {{PACKAGE}}.core.designsystem.theme.AppTheme
import dagger.hilt.android.AndroidEntryPoint

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            AppTheme {
                // Wire the sample feature's entry composable here.
            }
        }
    }
}
```

---

## `core/designsystem/src/main/kotlin/{{PACKAGE}}/core/designsystem/theme/Theme.kt` — theme stub

```kotlin
package {{PACKAGE}}.core.designsystem.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable

private val LightColors = lightColorScheme()
private val DarkColors = darkColorScheme()

@Composable
fun AppTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit,
) {
    val colorScheme = if (darkTheme) DarkColors else LightColors
    MaterialTheme(
        colorScheme = colorScheme,
        content = content,
    )
}
```

Also add a matching `res/values/themes.xml` with a minimal `Theme.App` parent
(`Theme.Material3.DayNight.NoActionBar` or similar) for the splash/launch theme referenced
by the manifest above.

---

## Spotless (optional block)

Only add if the project wants formatting enforced from day one — skip otherwise, it's not
required for the build to be green.

In root `build.gradle.kts`:

```kotlin
plugins {
    alias(libs.plugins.spotless) apply true
}

spotless {
    kotlin {
        target("**/*.kt")
        targetExclude("**/build/**/*.kt")
        ktlint()
    }
    kotlinGradle {
        target("**/*.kts")
        ktlint()
    }
}
```

Add to `gradle/libs.versions.toml`:

```toml
spotless = "8.3.0"
```

```toml
spotless = { id = "com.diffplug.spotless", version.ref = "spotless" }
```

Run with `./gradlew spotlessApply`.
