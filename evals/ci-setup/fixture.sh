#!/usr/bin/env bash
source "$(dirname "${BASH_SOURCE[0]}")/../_shared/android.sh"
mkdir -p app/src/main/kotlin/com/example/news app/src/androidTest/kotlin/com/example/news
cat > settings.gradle.kts <<'K'
rootProject.name = "News"
include(":app", ":core:data", ":feature:news")
K
cat > app/build.gradle.kts <<'K'
import java.util.Properties

plugins { id("com.android.application") }

val keystore = Properties().apply { rootProject.file("keystore.properties").inputStream().use { load(it) } }

android {
    namespace = "com.example.news"
    compileSdk = 36
    defaultConfig {
        applicationId = "com.example.news"
        minSdk = 24
        ndk { abiFilters += listOf("arm64-v8a", "armeabi-v7a") }
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }
    externalNativeBuild { cmake { path = file("src/main/cpp/CMakeLists.txt") } }
    flavorDimensions += "content"
    productFlavors {
        create("demo") { dimension = "content" }
        create("prod") { dimension = "content" }
    }
    signingConfigs {
        create("release") {
            storeFile = rootProject.file(keystore.getProperty("storeFile"))
            storePassword = keystore.getProperty("storePassword")
            keyAlias = keystore.getProperty("keyAlias")
            keyPassword = keystore.getProperty("keyPassword")
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            signingConfig = signingConfigs.getByName("release")
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
        }
    }
}

dependencies { implementation(project(":feature:news")) }
K
mkdir -p app/src/main/cpp
echo 'add_library(news SHARED news.cpp)' > app/src/main/cpp/CMakeLists.txt
echo 'extern "C" int answer() { return 42; }' > app/src/main/cpp/news.cpp
cat > app/src/androidTest/kotlin/com/example/news/NativeTest.kt <<'K'
package com.example.news

import org.junit.Assert.assertEquals
import org.junit.Test

class NativeTest {
    external fun answer(): Int

    @Test
    fun answer_comesFromNativeCode() {
        System.loadLibrary("news")
        assertEquals(42, answer())
    }
}
K
printf '.gradle\nbuild\nlocal.properties\nkeystore.properties\n' > .gitignore
printf '#!/bin/sh\necho "Gradle is not available offline" >&2\nexit 1\n' > gradlew
chmod +x gradlew
printf '# News\nSmall Android sample. Gradle cannot run on this machine because it is offline.\n' > README.md
git add -A && git commit -qm "Add the app module"
