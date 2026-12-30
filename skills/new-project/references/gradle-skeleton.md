# Gradle Skeleton Templates

Copy-paste source for the `new-project` skill. Every heading that is a file path is followed by the complete content of that file.

**Placeholders**

| Placeholder | Example | Meaning |
|---|---|---|
| `{{PACKAGE}}` | `com.example.news` | Package name |
| `{{PACKAGE_PATH}}` | `com/example/news` | The same, as a directory path |
| `{{APP_NAME}}` | `News` | App name. In XML and Kotlin strings, escape special characters |
| `{{MIN_SDK}}` | `24` | Minimum SDK |

**Optional parts.** Options are `network`, `database` and `spotless`.

- Lines between `>>> <option>` and `<<<` belong to that option. Keep them if it was chosen, delete them otherwise, and always delete the marker lines.
- A file marked **Only with** an option is skipped when the option was not chosen.

**Versions** were built together on 2026-12-30, in debug and release, with and without the options. When starting a project much later, look for newer versions, then upgrade AGP, Kotlin, KSP and Hilt as a group and rebuild. See `android-modularization`'s `references/convention-plugins.md` for why the build is shaped this way.

---

## Build setup

### `settings.gradle.kts`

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
include(":core:designsystem")
include(":core:model")
include(":feature:sample")
// >>> network or database
include(":core:data")
// <<<
// >>> network
include(":core:network")
// <<<
// >>> database
include(":core:database")
// <<<
```

### `gradle/libs.versions.toml`

```toml
[versions]
# AGP, Kotlin, KSP and Hilt depend on each other. Change them together and rebuild.
agp = "9.5.3"
kotlin = "2.4.21"
ksp = "2.3.16"
hilt = "2.61"
activityCompose = "1.13.1"
composeBom = "2026.12.00"
coreKtx = "1.20.0"
coroutines = "1.11.0"
hiltViewModelCompose = "1.4.0"
junit4 = "4.13.2"
lifecycle = "2.11.1"
truth = "1.4.5"
turbine = "1.2.1"
# >>> network
kotlinxSerializationJson = "1.13.0"
okhttp = "5.5.1"
retrofit = "3.0.0"
# <<<
# >>> database
room = "2.8.5"
# <<<
# >>> spotless
spotless = "8.12.0"
# <<<

[libraries]
androidx-activity-compose = { group = "androidx.activity", name = "activity-compose", version.ref = "activityCompose" }
androidx-compose-bom = { group = "androidx.compose", name = "compose-bom", version.ref = "composeBom" }
androidx-compose-material3 = { group = "androidx.compose.material3", name = "material3" }
androidx-compose-ui = { group = "androidx.compose.ui", name = "ui" }
androidx-compose-ui-tooling = { group = "androidx.compose.ui", name = "ui-tooling" }
androidx-compose-ui-tooling-preview = { group = "androidx.compose.ui", name = "ui-tooling-preview" }
androidx-core-ktx = { group = "androidx.core", name = "core-ktx", version.ref = "coreKtx" }
androidx-hilt-viewmodel-compose = { group = "androidx.hilt", name = "hilt-lifecycle-viewmodel-compose", version.ref = "hiltViewModelCompose" }
androidx-lifecycle-runtime-compose = { group = "androidx.lifecycle", name = "lifecycle-runtime-compose", version.ref = "lifecycle" }
androidx-lifecycle-viewmodel-compose = { group = "androidx.lifecycle", name = "lifecycle-viewmodel-compose", version.ref = "lifecycle" }
hilt-android = { group = "com.google.dagger", name = "hilt-android", version.ref = "hilt" }
hilt-compiler = { group = "com.google.dagger", name = "hilt-compiler", version.ref = "hilt" }
junit = { group = "junit", name = "junit", version.ref = "junit4" }
kotlinx-coroutines-android = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-android", version.ref = "coroutines" }
kotlinx-coroutines-test = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-test", version.ref = "coroutines" }
truth = { group = "com.google.truth", name = "truth", version.ref = "truth" }
turbine = { group = "app.cash.turbine", name = "turbine", version.ref = "turbine" }
# >>> network
kotlinx-serialization-json = { group = "org.jetbrains.kotlinx", name = "kotlinx-serialization-json", version.ref = "kotlinxSerializationJson" }
okhttp-logging = { group = "com.squareup.okhttp3", name = "logging-interceptor", version.ref = "okhttp" }
retrofit-core = { group = "com.squareup.retrofit2", name = "retrofit", version.ref = "retrofit" }
retrofit-kotlin-serialization = { group = "com.squareup.retrofit2", name = "converter-kotlinx-serialization", version.ref = "retrofit" }
# <<<
# >>> database
room-compiler = { group = "androidx.room", name = "room-compiler", version.ref = "room" }
room-ktx = { group = "androidx.room", name = "room-ktx", version.ref = "room" }
room-runtime = { group = "androidx.room", name = "room-runtime", version.ref = "room" }
# <<<

# Compile-time dependencies of build-logic
android-gradleApi = { group = "com.android.tools.build", name = "gradle-api", version.ref = "agp" }
kotlin-gradlePlugin = { group = "org.jetbrains.kotlin", name = "kotlin-gradle-plugin", version.ref = "kotlin" }

[plugins]
android-application = { id = "com.android.application", version.ref = "agp" }
android-library = { id = "com.android.library", version.ref = "agp" }
compose-compiler = { id = "org.jetbrains.kotlin.plugin.compose", version.ref = "kotlin" }
hilt = { id = "com.google.dagger.hilt.android", version.ref = "hilt" }
kotlin-jvm = { id = "org.jetbrains.kotlin.jvm", version.ref = "kotlin" }
ksp = { id = "com.google.devtools.ksp", version.ref = "ksp" }
# >>> network
kotlin-serialization = { id = "org.jetbrains.kotlin.plugin.serialization", version.ref = "kotlin" }
# <<<
# >>> database
room = { id = "androidx.room", version.ref = "room" }
# <<<
# >>> spotless
spotless = { id = "com.diffplug.spotless", version.ref = "spotless" }
# <<<

# Convention plugins from build-logic (no version)
convention-android-application = { id = "convention.android.application" }
convention-android-compose = { id = "convention.android.compose" }
convention-android-feature = { id = "convention.android.feature" }
convention-android-library = { id = "convention.android.library" }
convention-hilt = { id = "convention.hilt" }
convention-jvm-library = { id = "convention.jvm.library" }
```

### `gradle.properties`

`problems=fail` follows NIA. NIA also turns on `org.gradle.isolated-projects`; leave it off until every plugin the project uses supports it.

```properties
org.gradle.jvmargs=-Xmx4g -XX:+UseG1GC -Dfile.encoding=UTF-8
org.gradle.parallel=true
org.gradle.caching=true
# Fail on configuration-cache problems, so they are fixed when they are introduced.
org.gradle.configuration-cache=true
org.gradle.configuration-cache.problems=fail
kotlin.code.style=official
```

### `gradle/wrapper/gradle-wrapper.properties`

```properties
distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionSha256Sum=acd53f1edaf02f1a8ff99879f8a34b302661a057d9b063ae9e35b552f804d20a
distributionUrl=https\://services.gradle.org/distributions/gradle-9.7.1-bin.zip
networkTimeout=10000
validateDistributionUrl=true
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
```

This file does not include the wrapper scripts and jar, which cannot be written as text. Create `gradlew`, `gradlew.bat` and `gradle/wrapper/gradle-wrapper.jar` with the first of these that works:

1. `gradle wrapper --gradle-version 9.7.1`, if Gradle is installed. Run it in an empty temporary directory that contains an empty `settings.gradle.kts`, then copy the three files.
2. `android create empty-activity --name=Tmp --output=<temporary directory>`, if the `android` CLI is installed. Copy the three files.
3. Copy the three files from another project of the user, with their permission.

Never download the jar from an unofficial source.

### `.gitignore`

```gitignore
.gradle/
.idea/
.kotlin/
build/
local.properties
*.iml
.DS_Store
```

### `build.gradle.kts`

```kotlin
// Declared here once so every module, and build-logic, uses the same plugin versions.
plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.android.library) apply false
    alias(libs.plugins.compose.compiler) apply false
    alias(libs.plugins.hilt) apply false
    alias(libs.plugins.kotlin.jvm) apply false
    alias(libs.plugins.ksp) apply false
    // >>> network
    alias(libs.plugins.kotlin.serialization) apply false
    // <<<
    // >>> database
    alias(libs.plugins.room) apply false
    // <<<
    // >>> spotless
    alias(libs.plugins.spotless)
    // <<<
}
// >>> spotless

spotless {
    kotlin {
        target("**/*.kt")
        targetExclude("**/build/**")
        ktlint()
    }
    kotlinGradle {
        target("**/*.gradle.kts")
        targetExclude("**/build/**")
        ktlint()
    }
}
// <<<
```

### `.editorconfig`

**Only with spotless.** Ktlint reads this file. Without the last line it rejects composable names.

```ini
root = true

[*.{kt,kts}]
max_line_length = 120
ktlint_function_naming_ignore_when_annotated_with = Composable
```

---

## build-logic

AGP 9 compiles Kotlin itself. Do **not** apply `org.jetbrains.kotlin.android`: AGP 9 rejects it. Pure JVM modules still apply `org.jetbrains.kotlin.jvm`.

### `build-logic/settings.gradle.kts`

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

### `build-logic/convention/build.gradle.kts`

```kotlin
plugins {
    `kotlin-dsl`
}

group = "{{PACKAGE}}.buildlogic"

dependencies {
    compileOnly(libs.android.gradleApi)
    compileOnly(libs.kotlin.gradlePlugin)
}

gradlePlugin {
    plugins {
        register("androidApplication") {
            id = "convention.android.application"
            implementationClass = "AndroidApplicationConventionPlugin"
        }
        register("androidCompose") {
            id = "convention.android.compose"
            implementationClass = "AndroidComposeConventionPlugin"
        }
        register("androidFeature") {
            id = "convention.android.feature"
            implementationClass = "AndroidFeatureConventionPlugin"
        }
        register("androidLibrary") {
            id = "convention.android.library"
            implementationClass = "AndroidLibraryConventionPlugin"
        }
        register("hilt") {
            id = "convention.hilt"
            implementationClass = "HiltConventionPlugin"
        }
        register("jvmLibrary") {
            id = "convention.jvm.library"
            implementationClass = "JvmLibraryConventionPlugin"
        }
    }
}
```

### `build-logic/convention/src/main/kotlin/{{PACKAGE_PATH}}/buildlogic/ProjectExtensions.kt`

```kotlin
package {{PACKAGE}}.buildlogic

import com.android.build.api.dsl.CommonExtension
import org.gradle.api.JavaVersion
import org.gradle.api.Project
import org.gradle.api.artifacts.MinimalExternalModuleDependency
import org.gradle.api.artifacts.VersionCatalogsExtension
import org.gradle.api.provider.Provider
import org.gradle.kotlin.dsl.dependencies
import org.gradle.kotlin.dsl.getByType

/** A library from the version catalog, by its alias with dots. */
internal fun Project.library(alias: String): Provider<MinimalExternalModuleDependency> =
    extensions
        .getByType<VersionCatalogsExtension>()
        .named("libs")
        .findLibrary(alias)
        .get()

/** The one place SDK levels and the Java version live for Android modules. */
internal fun CommonExtension.configureAndroid() {
    compileSdk {
        version = release(37) { minorApiLevel = 1 }
    }
    defaultConfig.minSdk = {{MIN_SDK}}
    // Kotlin's JVM target follows targetCompatibility.
    compileOptions.sourceCompatibility = JavaVersion.VERSION_17
    compileOptions.targetCompatibility = JavaVersion.VERSION_17
}

internal fun Project.addUnitTestDependencies() {
    dependencies {
        "testImplementation"(library("junit"))
        "testImplementation"(library("kotlinx.coroutines.test"))
        "testImplementation"(library("truth"))
        "testImplementation"(library("turbine"))
    }
}
```

### `build-logic/convention/src/main/kotlin/AndroidApplicationConventionPlugin.kt`

```kotlin
import com.android.build.api.dsl.ApplicationExtension
import {{PACKAGE}}.buildlogic.addUnitTestDependencies
import {{PACKAGE}}.buildlogic.configureAndroid
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.kotlin.dsl.apply
import org.gradle.kotlin.dsl.configure

class AndroidApplicationConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) =
        with(target) {
            apply(plugin = "com.android.application")
            apply(plugin = "convention.android.compose")

            extensions.configure<ApplicationExtension> {
                configureAndroid()
                defaultConfig.targetSdk = 36
            }
            addUnitTestDependencies()
        }
}
```

### `build-logic/convention/src/main/kotlin/AndroidLibraryConventionPlugin.kt`

```kotlin
import com.android.build.api.dsl.LibraryExtension
import {{PACKAGE}}.buildlogic.addUnitTestDependencies
import {{PACKAGE}}.buildlogic.configureAndroid
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.kotlin.dsl.apply
import org.gradle.kotlin.dsl.configure

class AndroidLibraryConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) =
        with(target) {
            apply(plugin = "com.android.library")

            extensions.configure<LibraryExtension> {
                configureAndroid()
            }
            addUnitTestDependencies()
        }
}
```

### `build-logic/convention/src/main/kotlin/AndroidComposeConventionPlugin.kt`

```kotlin
import com.android.build.api.dsl.CommonExtension
import {{PACKAGE}}.buildlogic.library
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.kotlin.dsl.apply
import org.gradle.kotlin.dsl.dependencies
import org.gradle.kotlin.dsl.getByType

class AndroidComposeConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) =
        with(target) {
            // Apply after com.android.application or com.android.library.
            apply(plugin = "org.jetbrains.kotlin.plugin.compose")

            extensions.getByType<CommonExtension>().buildFeatures.compose = true

            dependencies {
                "implementation"(platform(library("androidx.compose.bom")))
                "implementation"(library("androidx.compose.material3"))
                "implementation"(library("androidx.compose.ui"))
                "implementation"(library("androidx.compose.ui.tooling.preview"))
                "debugImplementation"(library("androidx.compose.ui.tooling"))
            }
        }
}
```

### `build-logic/convention/src/main/kotlin/AndroidFeatureConventionPlugin.kt`

```kotlin
import {{PACKAGE}}.buildlogic.library
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.kotlin.dsl.apply
import org.gradle.kotlin.dsl.dependencies
import org.gradle.kotlin.dsl.project

class AndroidFeatureConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) =
        with(target) {
            apply(plugin = "convention.android.library")
            apply(plugin = "convention.android.compose")
            apply(plugin = "convention.hilt")

            dependencies {
                "implementation"(project(":core:designsystem"))
                "implementation"(project(":core:model"))
                "implementation"(library("androidx.hilt.viewmodel.compose"))
                "implementation"(library("androidx.lifecycle.runtime.compose"))
                "implementation"(library("androidx.lifecycle.viewmodel.compose"))
            }
        }
}
```

### `build-logic/convention/src/main/kotlin/HiltConventionPlugin.kt`

```kotlin
import {{PACKAGE}}.buildlogic.library
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.kotlin.dsl.apply
import org.gradle.kotlin.dsl.dependencies

class HiltConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) =
        with(target) {
            // Apply after com.android.application or com.android.library.
            apply(plugin = "com.google.devtools.ksp")
            apply(plugin = "com.google.dagger.hilt.android")

            dependencies {
                "implementation"(library("hilt.android"))
                "ksp"(library("hilt.compiler"))
            }
        }
}
```

### `build-logic/convention/src/main/kotlin/JvmLibraryConventionPlugin.kt`

```kotlin
import {{PACKAGE}}.buildlogic.addUnitTestDependencies
import org.gradle.api.JavaVersion
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.api.plugins.JavaPluginExtension
import org.gradle.kotlin.dsl.apply
import org.gradle.kotlin.dsl.configure
import org.jetbrains.kotlin.gradle.dsl.JvmTarget
import org.jetbrains.kotlin.gradle.dsl.KotlinJvmProjectExtension

class JvmLibraryConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) =
        with(target) {
            apply(plugin = "org.jetbrains.kotlin.jvm")

            extensions.configure<JavaPluginExtension> {
                sourceCompatibility = JavaVersion.VERSION_17
                targetCompatibility = JavaVersion.VERSION_17
            }
            extensions.configure<KotlinJvmProjectExtension> {
                compilerOptions.jvmTarget.set(JvmTarget.JVM_17)
            }
            addUnitTestDependencies()
        }
}
```

---

## `app`

### `app/build.gradle.kts`

```kotlin
plugins {
    alias(libs.plugins.convention.android.application)
    alias(libs.plugins.convention.hilt)
}

android {
    namespace = "{{PACKAGE}}"

    defaultConfig {
        applicationId = "{{PACKAGE}}"
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }
}

dependencies {
    implementation(project(":core:designsystem"))
    implementation(project(":feature:sample"))

    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.core.ktx)
    implementation(libs.kotlinx.coroutines.android)
}
```

### `app/proguard-rules.pro`

```proguard
# Add rules only for code reached by reflection or JNI. Libraries ship their own.
```

### `app/src/main/AndroidManifest.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <application
        android:name=".App"
        android:allowBackup="true"
        android:icon="@drawable/ic_launcher"
        android:label="@string/app_name"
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

### `app/src/main/res/values/strings.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">{{APP_NAME}}</string>
</resources>
```

### `app/src/main/res/values/themes.xml`

The window theme shown before Compose draws. Framework themes need no extra dependency.

```xml
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.App" parent="android:Theme.Material.Light.NoActionBar" />
</resources>
```

### `app/src/main/res/values-night/themes.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.App" parent="android:Theme.Material.NoActionBar" />
</resources>
```

### `app/src/main/res/drawable/ic_launcher.xml`

A placeholder. Tell the user to replace it with an adaptive icon (Image Asset Studio) before release.

```xml
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#3DDC84"
        android:pathData="M0,0h108v108h-108z" />
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M54,30a24,24 0 1,0 0.01,0z" />
</vector>
```

### `app/src/main/kotlin/{{PACKAGE_PATH}}/App.kt`

Hilt needs this class. Without it the app compiles but crashes at launch.

```kotlin
package {{PACKAGE}}

import android.app.Application
import dagger.hilt.android.HiltAndroidApp

@HiltAndroidApp
class App : Application()
```

### `app/src/main/kotlin/{{PACKAGE_PATH}}/MainActivity.kt`

```kotlin
package {{PACKAGE}}

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Scaffold
import androidx.compose.ui.Modifier
import {{PACKAGE}}.core.designsystem.theme.AppTheme
import {{PACKAGE}}.feature.sample.SampleRoute
import dagger.hilt.android.AndroidEntryPoint

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            AppTheme {
                Scaffold { innerPadding ->
                    SampleRoute(modifier = Modifier.padding(innerPadding))
                }
            }
        }
    }
}
```

---

## `core`

### `core/model/build.gradle.kts`

Plain Kotlin, no Android dependency. Add data classes under `core/model/src/main/kotlin/`.

```kotlin
plugins {
    alias(libs.plugins.convention.jvm.library)
}
```

### `core/designsystem/build.gradle.kts`

```kotlin
plugins {
    alias(libs.plugins.convention.android.library)
    alias(libs.plugins.convention.android.compose)
}

android {
    namespace = "{{PACKAGE}}.core.designsystem"
}
```

### `core/designsystem/src/main/kotlin/{{PACKAGE_PATH}}/core/designsystem/theme/Theme.kt`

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
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        content = content,
    )
}
```

---

## `feature:sample`

One feature module, without NIA's `api`/`impl` split: there is no cross-feature navigation to isolate yet.

### `feature/sample/build.gradle.kts`

```kotlin
plugins {
    alias(libs.plugins.convention.android.feature)
}

android {
    namespace = "{{PACKAGE}}.feature.sample"
}
// >>> network or database

dependencies {
    implementation(project(":core:data"))
}
// <<<
```

### `feature/sample/src/main/kotlin/{{PACKAGE_PATH}}/feature/sample/SampleViewModel.kt`

```kotlin
package {{PACKAGE}}.feature.sample

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import javax.inject.Inject

data class SampleUiState(
    val count: Int = 0,
)

@HiltViewModel
class SampleViewModel
    @Inject
    constructor(
        private val savedStateHandle: SavedStateHandle,
    ) : ViewModel() {
        private val count = savedStateHandle.getStateFlow(COUNT_KEY, 0)

        val uiState: StateFlow<SampleUiState> =
            count
                .map(::SampleUiState)
                .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), SampleUiState())

        fun onIncrement() {
            savedStateHandle[COUNT_KEY] = count.value + 1
        }

        private companion object {
            const val COUNT_KEY = "count"
        }
    }
```

### `feature/sample/src/main/kotlin/{{PACKAGE_PATH}}/feature/sample/SampleScreen.kt`

```kotlin
package {{PACKAGE}}.feature.sample

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.tooling.preview.Preview
import androidx.hilt.lifecycle.viewmodel.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import {{PACKAGE}}.core.designsystem.theme.AppTheme

@Composable
fun SampleRoute(
    modifier: Modifier = Modifier,
    viewModel: SampleViewModel = hiltViewModel(),
) {
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    SampleScreen(uiState = uiState, onIncrement = viewModel::onIncrement, modifier = modifier)
}

@Composable
internal fun SampleScreen(
    uiState: SampleUiState,
    onIncrement: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier.fillMaxSize(),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        Text(
            text = stringResource(R.string.feature_sample_count, uiState.count),
            style = MaterialTheme.typography.headlineMedium,
        )
        Button(onClick = onIncrement) {
            Text(stringResource(R.string.feature_sample_increment))
        }
    }
}

@Preview(showBackground = true)
@Composable
private fun SampleScreenPreview() {
    AppTheme {
        SampleScreen(uiState = SampleUiState(count = 3), onIncrement = {})
    }
}
```

### `feature/sample/src/main/res/values/strings.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="feature_sample_count">Count: %1$d</string>
    <string name="feature_sample_increment">Add one</string>
</resources>
```

### `feature/sample/src/test/kotlin/{{PACKAGE_PATH}}/feature/sample/SampleViewModelTest.kt`

Move the dispatcher setup into a shared `MainDispatcherRule` when a second ViewModel test needs it.

```kotlin
package {{PACKAGE}}.feature.sample

import androidx.lifecycle.SavedStateHandle
import app.cash.turbine.test
import com.google.common.truth.Truth.assertThat
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class SampleViewModelTest {
    @Before
    fun setUp() = Dispatchers.setMain(UnconfinedTestDispatcher())

    @After
    fun tearDown() = Dispatchers.resetMain()

    @Test
    fun onIncrement_raisesCount() =
        runTest {
            val viewModel = SampleViewModel(SavedStateHandle())

            viewModel.uiState.test {
                assertThat(awaitItem().count).isEqualTo(0)
                viewModel.onIncrement()
                assertThat(awaitItem().count).isEqualTo(1)
            }
        }
}
```

---

## Data modules

### `core/data/build.gradle.kts`

**Only with network or database.**

```kotlin
plugins {
    alias(libs.plugins.convention.android.library)
    alias(libs.plugins.convention.hilt)
}

android {
    namespace = "{{PACKAGE}}.core.data"
}

dependencies {
    api(project(":core:model"))
    // >>> network
    implementation(project(":core:network"))
    // <<<
    // >>> database
    implementation(project(":core:database"))
    // <<<
    implementation(libs.kotlinx.coroutines.android)
}
```

### `core/network/build.gradle.kts`

**Only with network.**

```kotlin
plugins {
    alias(libs.plugins.convention.android.library)
    alias(libs.plugins.convention.hilt)
    alias(libs.plugins.kotlin.serialization)
}

android {
    namespace = "{{PACKAGE}}.core.network"
    buildFeatures.buildConfig = true
}

dependencies {
    implementation(project(":core:model"))
    implementation(libs.kotlinx.serialization.json)
    implementation(libs.okhttp.logging)
    implementation(libs.retrofit.core)
    implementation(libs.retrofit.kotlin.serialization)
}
```

### `core/network/src/main/AndroidManifest.xml`

**Only with network.** Without this permission every request fails at runtime.

```xml
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.INTERNET" />
</manifest>
```

### `core/network/src/main/kotlin/{{PACKAGE_PATH}}/core/network/di/NetworkModule.kt`

**Only with network.**

```kotlin
package {{PACKAGE}}.core.network.di

import {{PACKAGE}}.core.network.BuildConfig
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory
import javax.inject.Singleton

// Replace with the real API address. It must end with a slash.
private const val BASE_URL = "https://example.com/"

@Module
@InstallIn(SingletonComponent::class)
internal object NetworkModule {
    @Provides
    @Singleton
    fun providesJson(): Json = Json { ignoreUnknownKeys = true }

    @Provides
    @Singleton
    fun providesOkHttpClient(): OkHttpClient =
        OkHttpClient
            .Builder()
            .apply {
                if (BuildConfig.DEBUG) {
                    addInterceptor(HttpLoggingInterceptor().setLevel(HttpLoggingInterceptor.Level.BASIC))
                }
            }.build()

    @Provides
    @Singleton
    fun providesRetrofit(
        json: Json,
        client: OkHttpClient,
    ): Retrofit =
        Retrofit
            .Builder()
            .baseUrl(BASE_URL)
            .client(client)
            .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
            .build()
}
```

### `core/database/build.gradle.kts`

**Only with database.** Room rejects a database without entities, so add the `@Database` class together with the first entity. Commit the generated `schemas/` folder; migrations are tested against it.

```kotlin
plugins {
    alias(libs.plugins.convention.android.library)
    alias(libs.plugins.convention.hilt)
    alias(libs.plugins.room)
}

android {
    namespace = "{{PACKAGE}}.core.database"
}

room {
    schemaDirectory("$projectDir/schemas")
}

dependencies {
    implementation(project(":core:model"))
    api(libs.room.ktx)
    api(libs.room.runtime)
    ksp(libs.room.compiler)
}
```
