---
name: android-ci
description: Use when setting up, extending or fixing GitHub Actions for an Android project — pull request checks, a build workflow, CI that fails while the local build passes, or adding screenshot, emulator or baseline profile jobs.
---

# Android CI

Writes a GitHub Actions workflow that runs the project's own checks: formatting, lint, unit tests, a debug build, and a release build with R8.

GitHub Actions only. Publishing to Play and signing are out of scope.

## Procedure

### 1. Look at the project

| Find out | Where | Why |
|---|---|---|
| Existing workflows | `.github/workflows/` at the root | Extend the one that builds the app; do not add a second |
| Default branch | `git symbolic-ref --short refs/remotes/origin/HEAD` | Goes in `push.branches` |
| Commands and flavors | `CLAUDE.md`, `app/build.gradle.kts` | See step 2 |
| Formatter | Spotless, ktlint or detekt in the root build file or `build-logic` | No formatter, no format step |
| Java version | `./gradlew --version` | Use the version the project builds with |
| Wrapper | `git ls-files -s gradlew gradle/wrapper` | `gradlew` must have mode `100755`, and the jar must be tracked |
| Inputs that are not in Git | `keystore.properties`, `google-services.json`, `local.properties` keys read by build files | The runner does not have them |

### 2. Write `.github/workflows/build.yml`

Start from `references/build.yml` and change only what step 1 calls for.

- **Task names.** `lint` and `test` exist in every Android module, so nothing is missed. A variant task such as `testDebugUnitTest` or `lintDemoDebug` silently skips modules that do not have it, including plain JVM modules. If the full set is too slow with flavors, name one variant and add the tasks of the modules it skips.
- **Flavors.** `assembleDebug` and `assembleRelease` build every flavor. Build one, such as `assembleProdRelease`, when they differ only in configuration.
- **R8.** Check that the release build type sets `isMinifyEnabled = true`. If it does not, say so: the release step then does not test shrinking. Do not turn it on unasked.
- **Action versions** were checked on 2026-12-30. Later, look up the newest major version: `git ls-remote --tags --refs https://github.com/actions/checkout 'v[0-9]*'`.
- **Cache.** Keep `cache-provider: basic`. The default provider is proprietary and only a free preview for private repositories.

**Missing inputs.** Fix them in the build file, so that other developers' clean clones work too. Pull requests from forks get no secrets.

| Missing | Fix |
|---|---|
| Signing properties | Read the file only if it exists, and set the signing config only then. The release APK is then unsigned, which is enough for CI |
| API key | `providers.gradleProperty("KEY").orElse("")`, or the project's equivalent |
| `google-services.json` | Ask the user: commit it, or have CI write a placeholder with the same package names |

### 3. Offer the optional jobs

If the project already has screenshot tests, instrumented tests or a baseline profile module, tell the user what a job for it would add and cost. Add it when the user asks for it, following `references/optional-jobs.md`.

### 4. Try it in a clean clone

A normal checkout hides files that were never committed. Commit nothing for this: clone, then copy in the changed files.

```bash
git clone -q . <temp dir>/ci && cp -R .github <temp dir>/ci/   # plus any build file you changed
cd <temp dir>/ci && ./gradlew <each task from the workflow>
```

Set `ANDROID_HOME` if the project relies on `local.properties` for the SDK. Run every Gradle command in the workflow. If one fails because of the project, such as an old lint error, show the user the failure. Do not weaken the check with `continue-on-error`, `|| true`, a new lint baseline or a disabled rule unless the user chooses that.

### 5. Report

```text
Workflow: <path>, runs on <triggers>
Passed in a clean clone: <commands>
Failing or not run: <commands, and why>
Not verified: the workflow has not run on GitHub yet
Left out: <formatter, optional jobs, and why>
```

Drop the `Not verified` line only after a run on GitHub has passed. The user decides when to push. For private repositories, mention that runs use the account's Actions minutes.

Then update the project's `CLAUDE.md`, if it has one, with the CI commands.

## When CI fails but the local build passes

| Symptom | Likely cause |
|---|---|
| `Permission denied: ./gradlew` | `git update-index --chmod=+x gradlew` |
| File not found while configuring | A file that is not in Git; see "Missing inputs" |
| `Unable to access jarfile` or `ClassNotFoundException: GradleWrapperMain` | `*.jar` in `.gitignore`; track the wrapper jar with `git add -f` |
| Daemon disappeared, or exit code 137 | Out of memory. Lower `org.gradle.jvmargs` or `--max-workers` for CI |
| Unresolved reference only on Linux | File name case differs from the import or resource name |
| Screenshot differences only on CI | Baselines came from a workstation; record them on CI |
