# android-excellence

A Claude Code plugin that makes Claude write Android code the way [Now in Android](https://github.com/android/nowinandroid) does, and review its own Kotlin before committing.

## Install

You need Git and Python 3.9 or later. In Claude Code, run:

```
/plugin marketplace add https://github.com/dquang0706/android-excellence.git
```

```
/plugin install android-excellence@android-excellence
```

Then start a new session in your Android project.

## Use it

**Ask for what you want, as usual.** There is nothing to memorize:

> Add pull to refresh to the news screen.

> The app crashes when I rotate the bookmarks screen. Fix it.

> Commit this.

Claude then works in three steps:

1. **Load** the Android rules that fit the file, such as Compose, ViewModel or Gradle.
2. **Verify** the change: build, test, and try it on an emulator if one is available. If it could not run the app, it tells you.
3. **Review** the code against a checklist before committing.

## Commands

You can also start a step yourself:

| I want to… | Type |
|---|---|
| Start a new Android app | `/android-excellence:new-project` |
| Add a new feature module | `/android-excellence:new-feature` |
| Check that a change works in the app | `/android-excellence:android-verify` |
| Review my changes, a branch or a PR | `/android-excellence:android-review` |
| Set up GitHub Actions checks | `/android-excellence:android-ci` |

## Questions

**Claude says "Commit blocked". What do I do?**
Usually nothing. Some Kotlin has not been reviewed yet, so Claude reviews it and commits again.

**How do I commit without a review?**
Tell Claude: "commit without a review". Claude Code asks you to confirm.

**Does it change my project structure?**
No. It follows the layout you have, and your project's `CLAUDE.md` wins where the two differ.

**Does it affect my other projects?**
The hooks do nothing outside Android projects. Commits you make yourself, outside Claude Code, are never blocked.

**Can I make it work better?**
Add a `CLAUDE.md` with your build and test commands. Run `/init`, or start from [this template](skills/new-project/references/claude-md-template.md).

## More

- [How it works](docs/how-it-works.md): skills, hooks, limits, and using it with other plugins
- Test results: [workflow hooks](docs/evals/2026-12-30-v0.2.md) (v0.2), [GitHub Actions setup](docs/evals/2026-12-30-v0.4.md) (v0.4)
