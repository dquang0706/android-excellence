#!/usr/bin/env bash
set -euo pipefail
git init -q -b main .
git config user.name "Eval" && git config user.email "eval@example.com"
mkdir -p src/main/kotlin
echo 'rootProject.name = "slugs"' > settings.gradle.kts
echo 'plugins { kotlin("jvm") version "2.3.0" }' > build.gradle.kts
echo 'package com.example.slugs' > src/main/kotlin/Slug.kt
git add -A && git commit -qm "Initial commit"
