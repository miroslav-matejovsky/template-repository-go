# Local file tasks

Shared tasks come from [mise-tasks](https://github.com/miroslav-matejovsky/mise-tasks)
(`tasks/common` and `tasks/go`) via `task_config.includes` in `.mise/config.toml`.
`.mise/tasks` is listed last in `includes` for project-local file tasks and overrides:

- `doctor.py`: overrides the placeholder `doctor` task from `mise-tasks` with Go
  environment checks; add project-specific checks here.

Each script starts with a Python shebang and declares its task metadata with
`#MISE` comments. mise exposes names without `.py`, such as `mise run doctor`.
Scripts use Python's standard library and resolve the repository root via
`MISE_PROJECT_ROOT` (falling back to the current working directory).

Keep scripts executable in Git with `git add --chmod=+x -- .mise/tasks/<name>.py`.
The shebang and LF line endings support direct execution on Linux and macOS;
mise uses the shebang to select Python on Windows.

Unit tests for local tasks live in `.mise/tests/test_tasks.py`. See
[development tooling](../../docs/tooling.md) for commands and behavior.
