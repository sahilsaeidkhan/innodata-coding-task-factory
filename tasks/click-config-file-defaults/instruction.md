# Add config-file defaults to click commands

## Context

You are working in a checkout of **pallets/click** (version 8.5.1) at `/app`.
The full existing test suite currently passes. Implement the feature below in
the click source tree (`src/click/`) without breaking any existing behavior.

## Feature: `ConfigFileCommand`

Add a new public class `ConfigFileCommand(click.Command)`, importable as
`click.ConfigFileCommand`, usable as `@click.command(cls=ConfigFileCommand)`:

- The command automatically has a `--config PATH` option (shown in
  `--help`).
- When `--config` is passed, the referenced file is loaded:
  - `.json` files are parsed as JSON;
  - `.toml` files are parsed as TOML using the standard library `tomllib`;
  - any other extension is an error.
- The file must contain a flat mapping whose keys are the command's option
  (parameter) names. Those values are applied through click's `default_map`
  mechanism on the command's context, giving this precedence:
  **explicit command-line arguments > config file values > declared
  defaults**.
- Keys in the file that do not correspond to an option of the command are
  ignored.
- Values from the file go through the normal click type casting, so e.g. a
  JSON `true` can set a flag option and a JSON list can feed a
  `multiple=True` option.
- Error handling: a missing file, an unreadable or syntactically invalid
  file, a top-level value that is not a mapping, or an unsupported file
  extension must fail cleanly with `click.UsageError` (exit code 2, a
  readable error message, no traceback).
- When `--config` is not passed, the command behaves exactly like a regular
  `click.Command`.

## Acceptance criteria

- Option values are taken from a JSON config file when not given on the
  command line; command-line values override the file; file values override
  declared defaults; the same works for a TOML file.
- All error cases above exit with code 2 and a clean usage error.
- All pre-existing click tests continue to pass.
