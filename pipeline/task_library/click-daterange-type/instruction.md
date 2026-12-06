# Add a DateRange parameter type to click

## Context

You are working in a checkout of **pallets/click** (version 8.5.1) at `/app`.
The full existing test suite currently passes. Implement the feature below in
the click source tree (`src/click/`) without breaking any existing behavior.

## Feature: `click.DateRange`

Add a new parameter type `DateRange`, importable as `click.DateRange` and
usable anywhere a click parameter type is accepted
(`@click.option(..., type=click.DateRange())`,
`@click.argument(..., type=click.DateRange())`, and via the type's string
name where applicable):

- Constructor: `DateRange(formats=None)`. `formats` is a list of
  `datetime.strptime` format strings, defaulting to `["%Y-%m-%d"]`,
  mirroring how `click.DateTime` handles formats.
- The type parses a single string of the form `"<start>:<end>"` — two dates
  separated by a colon, e.g. `"2026-01-01:2026-01-31"`. Each side is parsed
  with the configured formats (trying each in order, like `DateTime`).
- The converted value is a small namedtuple `DateRangeValue(start, end)`
  whose fields are the two `datetime` objects; it must support attribute
  access (`.start` / `.end`) and tuple unpacking.
- A range whose start is after its end is invalid. A range with equal start
  and end is valid.
- Malformed input — a missing colon, an empty side, or a date that matches
  none of the formats — is invalid.
- Invalid input must raise `click.BadParameter` (via the type's failure
  mechanism) with a clear message; under `CliRunner` this is exit code 2.
- Passing an already-converted `DateRangeValue` to `convert()` returns it
  unchanged.

## Acceptance criteria

- `"2026-01-01:2026-01-31"` converts to datetimes 2026-01-01 and 2026-01-31.
- Custom formats work, e.g. `DateRange(formats=["%d/%m/%Y"])` parses
  `"01/02/2026:03/02/2026"`.
- Reversed, malformed, and incomplete inputs are rejected with
  `BadParameter`.
- All pre-existing click tests continue to pass.
