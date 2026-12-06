# Add mutually exclusive options to click

## Context

You are working in a checkout of **pallets/click** (version 8.5.1) at `/app`.
The full existing test suite currently passes. Implement the feature below in
the click source tree (`src/click/`) without breaking any existing behavior.

## Feature: `Option(..., exclusive="<group>")`

Add support for mutually exclusive options:

- `click.Option` gains a new keyword argument `exclusive` that takes a group
  name (a string) or `None` (the default, meaning "not in any exclusive
  group").
- All options declared on the same command that share an `exclusive` group
  name form a mutual-exclusion group.
- When a command is invoked, if **two or more** options of the same exclusive
  group were *given a value from a non-default source*, the invocation must
  fail with `click.UsageError`. "Given" is determined with
  `Context.get_parameter_source(...)`: a value counts as given when its source
  is anything other than `ParameterSource.DEFAULT` — i.e. the command line,
  an environment variable, or a `default_map` entry all count as given.
- The `UsageError` message must name the conflicting options so the user can
  see which options clash (and ideally the group name).
- Options that were *not* given (their values come only from their declared
  defaults) must never trigger the error, even if several options in the
  group have defaults.
- The check applies per command: it must work for options declared on a plain
  command, on a `Group` itself, and on commands nested inside groups (each
  command checks its own options).
- Options in *different* exclusive groups on the same command must not
  interfere with each other, and options without `exclusive` are unaffected.

## Acceptance criteria

- `runner.invoke(cli, ["--json", "--yaml"])` for two options in one group
  exits with code 2 and an error naming both options; invoking with only one
  of them (or neither) succeeds.
- A flag pair in one group conflicts the same way when both flags are passed.
- An option set through an environment variable counts as given and can
  conflict with a command-line option.
- All pre-existing click tests continue to pass.
