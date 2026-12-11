# Development tooling

`.mise/config.toml` declares tool versions, remote task includes from
[mise-tasks](https://github.com/miroslav-matejovsky/mise-tasks) (`tasks/common` and
`tasks/go`, pinned to a semver tag), and project-local tasks. `.mise/tasks` is
appended last in `task_config.includes` for project-local file tasks and overrides.
mise installs Go, Python, golangci-lint, and the Go command-line tools. Python task
scripts use only the standard library and work on Windows, Linux, and macOS.

## Setup and configuration

Install [mise](https://mise.jdx.dev/getting-started.html), review `.mise/config.toml`, and run
`mise trust` followed by `mise install`. Git must be available for repository
maintenance and fetching remote task includes. GitHub CLI (`gh`) must be installed
and authenticated for releases.

Remote `git::` task includes require `[settings] experimental = true` in
`.mise/config.toml`. Shared task packs are pinned to a semver tag (such as
`?ref=v0.1.0`) so mise's remote git cache stays predictable. To update shared tasks,
bump the `?ref=` tag in `.mise/config.toml`. To override a shared task locally,
define an inline `[tasks.<name>]` in `.mise/config.toml` or add an executable
script in `.mise/tasks/`.

Tool versions are explicit in `[tools]`. Keep the Go version aligned with `go.mod`.
Go command-line packages use mise's [go backend](https://mise.jdx.dev/dev-tools/backends/go.html).
golangci-lint uses its published binary. To change a tool version, edit its entry
in `.mise/config.toml` and run `mise install`.

For private environment variables, copy `.mise/config.local.toml.example` to
`.mise/config.local.toml`, replace the example values, and run `mise trust` if prompted.
mise applies its `[env]` values to tasks and `mise exec` commands. Local mise
configuration files are ignored by Git.

## Tasks

Run tasks as `mise run <name>`. `mise run` or `mise tasks ls` lists available tasks.
Unless noted otherwise, tasks are provided by `mise-tasks` (`tasks/common` and
`tasks/go`).

| Task | Behavior |
| --- | --- |
| `all` | Runs clean, tidy, fmt, vet, deadcode, arch-lint, lint, and test in order; stops on failure. |
| `clean` | Removes `.test-results`, `.cache`, `site`, `bin`, and project `.exe` files. Preserves `.git`, `.venv`, and `vendor` while scanning executables. Does not follow directory links or junctions. |
| `tidy` | Runs `go mod tidy`. |
| `fmt` | Formats Go packages with `go fmt ./...`. |
| `vet` | Runs `go vet ./...`. |
| `deadcode` | Checks `./cmd/...`; fails on findings or tool errors. |
| `arch-lint` | Checks package dependencies using `.go-arch-lint.yml`. |
| `lint` | Runs golangci-lint using `.golangci.yml`. |
| `test` | Runs Go unit tests with gotestsum. |
| `test:tasks` | Local task in `.mise/config.toml`. Runs unit tests for project-local Python tasks in `.mise/tasks/`. |
| `run` | Starts the example application with `go run ./cmd/...`. |
| `vendor` | Runs `go mod tidy` and `go mod vendor`. |
| `deps` | Tidies modules and lists direct dependencies with available updates. |
| `release` | Validates, tags, pushes, and publishes a Go module release. |
| `doctor` | Local override in `.mise/tasks/doctor.py`. Prints an ok or FAIL line per check: required tools are on PATH, `go.mod` and mise share the Go major.minor version, and local task scripts in `.mise/tasks` are executable. Fails if any check fails. Not part of `all`. |
| `dev` | Shows an overview of `dev/` (`plans`, `studies`, `issues`, `backlog`, `principles`). Defaults to a summarized view (`-s`/`--summary`); pass `-d`/`--detailed` to list items per category. Categories exceeding `--limit` (default `5`; `0` disables the limit) fall back to a summarized view. |
| `gcpr` | Git close pull request. On `mirmat-wip` with a clean tree and no `mirmat-wip` branch on origin: switches to `main`, pulls, deletes and recreates `mirmat-wip` from `main`, and pushes it with upstream tracking. Stops without changes if any precondition fails. Pull requests are managed manually. |

`test` streams combined Go test output to the terminal and writes a UTF-8 log to
`.test-results/unit-<timestamp>.log`. The task fails when tests fail. `all` removes
previous logs during cleanup.

Run unit tests for project-local Python tasks with:

```text
mise run test:tasks
```

Local Python task tests live in `.mise/tests/test_tasks.py` and use unittest
discovery. Shared task tests live in the `mise-tasks` repository.

Local Python file tasks in `.mise/tasks/` have `#!/usr/bin/env python` shebangs and
LF line endings. Their executable bits are stored in Git so mise discovers and
executes them on Linux and macOS. When adding a local task from Windows, use
`git add --chmod=+x -- .mise/tasks/<name>.py`. mise reads the shebang on Windows to
select the Python interpreter. Task names omit the `.py` extension.

## Dependencies

Run `mise run deps` to inspect module updates. After editing dependency versions,
run `mise run vendor` to synchronize module metadata and the vendor tree, then
review the resulting changes. Check case-only dependency path collisions when
moving a vendor tree between Windows and Linux.

## Releases

```text
mise run release 0.1.0
mise run release 0.2.0-rc.1
```

The script accepts semantic versions with an optional leading `v`. It requires
`main`, a clean working tree, authenticated GitHub CLI, and a local HEAD matching
`origin/main` after fetching. The version tag must be absent locally and on origin.

After validation, the script creates an annotated tag, pushes it to origin, and
creates a GitHub release with generated notes. Prerelease versions are marked as
prereleases. If publishing fails after the push, the error identifies the pushed
tag and the GitHub command to retry after checking for an existing release.

## Troubleshooting

Run `mise run doctor` first; it names each problem and how to fix it.
If mise reports untrusted configuration, review the file it names and run
`mise trust`. If a tool is missing, run `mise install`. Use `mise exec -- <command>`
to run a tool with the project's versions without activating mise in your shell.
For failed Go tests, inspect the log path printed by `mise run test`.
