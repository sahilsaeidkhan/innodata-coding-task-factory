# Add a numbered-menu prompt for click Choice options

## Context

You are working in a checkout of **pallets/click** (version 8.5.1) at `/app`.
The full existing test suite currently passes. Implement the feature below in
the click source tree (`src/click/`) without breaking any existing behavior.

## Feature: `MenuOption`

Add a new public class `MenuOption(click.Option)`, importable as
`click.MenuOption`. It behaves like a prompting `click.Choice` option, but
presents the choices as a numbered menu. Construction:

```python
@click.command()
@click.option("--color", cls=MenuOption, choices=["red", "green", "blue"])
def cli(color): ...
```

Equivalently, `MenuOption(["--color"], choices=[...])` used directly must
work; if the caller passes an explicit `type=click.Choice([...])`, use it.
Prompting is on by default (as if `prompt=True` was passed).

Behavior when the value is prompted for (not supplied on the command line):

- Before asking for input, print the choices as a numbered list, one per
  line, e.g. `1. red`, `2. green`, `3. blue`.
- The user may answer with either the **number** of a choice (`2`) or the
  **exact value text** (`green`). Both select that choice.
- Invalid input — an unknown value or an out-of-range number — prints an
  error line and re-prompts, staying in the prompt loop until a valid
  answer is given.
- End-of-input / abort behaves exactly like a normal click prompt
  (`click.exceptions.Abort`, exit code 1 under `CliRunner`).
- The resulting value is the chosen choice string and passes the normal
  `Choice` validation.

Behavior when the value **is** supplied on the command line: no menu is
printed, and the value is validated by the `Choice` type exactly as usual
(invalid values are rejected with exit code 2).

The feature must work under `click.testing.CliRunner` with scripted input.

## Acceptance criteria

- Input `2\n` selects the second choice; the numbered list appears in the
  output. Input with the value text selects that value.
- Invalid input followed by valid input succeeds after re-prompting.
- All pre-existing click tests continue to pass.
