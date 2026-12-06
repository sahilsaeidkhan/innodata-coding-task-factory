# Add command aliases to click groups

## Context

You are working in a checkout of **pallets/click** (version 8.5.1) at `/app`.
The full existing test suite currently passes. Implement the feature below in
the click source tree (`src/click/`) without breaking any existing behavior.

## Feature: `@group.command(aliases=[...])`

Add support for alternate names (aliases) for commands registered on a
`click.Group`:

- `click.Command` gains an `aliases` attribute: a list of alternate names
  (default: empty). It must be settable through the normal command
  construction path so that `@group.command(aliases=["ls"])` and
  `@click.command(aliases=["ls"])` work.
- `Group.get_command(ctx, name)` resolves a name as follows: an exact
  primary command name always wins; otherwise, if `name` matches one of a
  registered command's aliases, that command is returned; otherwise the
  existing not-found behavior applies (`None` → "No such command" error,
  exit code 2).
- Aliases work end-to-end: invoking a group with an alias runs the command,
  including passing arguments/options through, and including commands
  registered on nested groups. `<alias> --help` shows the command's help.
- `Group.list_commands(ctx)` continues to return only the primary command
  names: aliases must not appear as separate entries and no command may be
  listed twice. Consequently, a group's `--help` output lists each command
  once, under its primary name.

## Acceptance criteria

- A command registered with `aliases=["ls"]` runs identically via its
  primary name and via `ls`.
- `get_command` returns the same command object for the primary name and
  for each alias.
- Help listings contain the primary name only; unknown names still error.
- All pre-existing click tests continue to pass.
