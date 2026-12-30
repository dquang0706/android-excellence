# How it works

For installation and everyday use, see the [README](../README.md).

## Skills and agent

| Name | Used for |
|---|---|
| `kotlin-conventions` | Any `.kt` file: coroutines, errors, naming, dependency injection |
| `android-architecture` | ViewModels, repositories, use cases, data sources, screen state |
| `android-compose` | Compose UI, theming, components |
| `android-modularization` | Gradle modules, `*.gradle.kts` files, version catalogs |
| `android-testing` | Tests and test strategy |
| `android-verify` | Building, testing and trying a change in the running app |
| `android-review` | Reviewing changes against the [checklist](../skills/android-review/references/checklist.md) |
| `android-ci` | Setting up or fixing GitHub Actions checks |
| `new-feature` | Scaffolding a new feature module |
| `new-project` | Starting a new Android project |
| `android-reviewer` (agent) | Larger reviews, dispatched by `android-review` |

## Hooks

Hooks keep the three steps from being forgotten, including in subagents and long sessions. They need `python3`, never run Gradle, and do nothing outside Android projects.

| When | What happens |
|---|---|
| A session or subagent starts | A one-page rules card is added. It returns after `/clear` and compaction |
| Claude edits Kotlin | Claude is told which skill fits, once per skill, if it is not loaded |
| Before `git commit` | The commit is blocked if it includes Kotlin that was not reviewed in its current form |
| After `git commit` | Claude is told about unreviewed Kotlin the first check could not see, such as files written by the same command |

**Verify is not enforced by a hook**, because not every change needs a device.

### What counts as reviewed

The exact content of each file. One review can cover several commits. If a file changes afterwards, only that file needs another look. The record is kept in `.git/android-excellence/`, shared by all worktrees and never committed.

To skip a review, Claude runs `AE_SKIP_REVIEW=1 git commit …`, and Claude Code asks you to confirm.

### Limits

- The project's `settings.gradle` or `settings.gradle.kts` must be at the root of the Git repository. Flutter and React Native projects are therefore not covered by the hooks.
- Merges, rebases, cherry-picks and reverts are never blocked.
- If a hook fails, the action goes ahead.

## With other plugins

Both are optional and not included.

- **[superpowers](https://github.com/obra/superpowers)** decides *when* to plan, debug and test. This plugin covers *how* to do it on Android. For large or unclear work, start with `brainstorming`; for bugs, `systematic-debugging`.
- **General code review** tools still make sense for large PRs. `android-review` checks Android conventions, not business logic or security.

## Development

`bash scripts/validate.sh` checks the plugin structure and runs the hook tests. To check the `new-project` templates, write them out and build the result. This needs a Gradle wrapper and the Android SDK:

```bash
python3 scripts/render_skeleton.py /tmp/news network database spotless
```

`evals/run.sh` measures Claude's behavior and uses your Claude quota.
