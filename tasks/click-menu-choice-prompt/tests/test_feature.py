"""Feature tests for click.MenuOption (numbered-menu Choice prompt).

Standalone: run with ``pytest test_feature.py`` from the worktree root.
MenuOption is imported inside each test so that on the unmodified
baseline every test fails individually with ImportError instead of
causing a collection error.
"""

import click
from click.testing import CliRunner

CHOICES = ["red", "green", "blue"]


def _make_command(menu_option_cls, **option_kwargs):
    option_kwargs.setdefault("prompt", True)

    @click.command()
    def cli(color):
        click.echo(f"color={color}")

    # Replace the auto-created params with a single MenuOption.
    cli.params = [menu_option_cls(["--color"], choices=list(CHOICES), **option_kwargs)]
    return cli


def _make_command_with_callback(menu_option_cls, seen):
    def callback(ctx, param, value):
        seen.append(value)
        return value

    @click.command()
    def cli(color):
        click.echo(f"color={color}")

    cli.params = [
        menu_option_cls(
            ["--color"], choices=list(CHOICES), prompt=True, callback=callback
        )
    ]
    return cli


def test_number_input_selects_second_choice():
    from click import MenuOption

    runner = CliRunner()
    result = runner.invoke(_make_command(MenuOption), [], input="2\n")
    assert result.exit_code == 0, result.output
    assert "color=green" in result.output


def test_menu_lists_all_choices_numbered():
    from click import MenuOption

    runner = CliRunner()
    result = runner.invoke(_make_command(MenuOption), [], input="1\n")
    assert result.exit_code == 0, result.output
    assert "1. red" in result.output
    assert "2. green" in result.output
    assert "3. blue" in result.output
    assert "color=red" in result.output


def test_value_text_selects_choice():
    from click import MenuOption

    runner = CliRunner()
    result = runner.invoke(_make_command(MenuOption), [], input="green\n")
    assert result.exit_code == 0, result.output
    assert "color=green" in result.output


def test_first_choice_by_number():
    from click import MenuOption

    runner = CliRunner()
    result = runner.invoke(_make_command(MenuOption), [], input="1\n")
    assert result.exit_code == 0, result.output
    assert "color=red" in result.output


def test_invalid_number_then_valid_reprompts():
    from click import MenuOption

    runner = CliRunner()
    result = runner.invoke(_make_command(MenuOption), [], input="9\n1\n")
    assert result.exit_code == 0, result.output
    assert "invalid" in result.output.lower()
    assert "color=red" in result.output


def test_out_of_range_then_value_text():
    from click import MenuOption

    runner = CliRunner()
    result = runner.invoke(_make_command(MenuOption), [], input="0\nblue\n")
    assert result.exit_code == 0, result.output
    assert "invalid" in result.output.lower()
    assert "color=blue" in result.output


def test_unknown_value_then_valid():
    from click import MenuOption

    runner = CliRunner()
    result = runner.invoke(_make_command(MenuOption), [], input="purple\nblue\n")
    assert result.exit_code == 0, result.output
    assert "invalid" in result.output.lower()
    assert "color=blue" in result.output


def test_eof_aborts_with_exit_code_1():
    from click import MenuOption

    runner = CliRunner()
    result = runner.invoke(_make_command(MenuOption), [], input="")
    assert result.exit_code == 1, result.output


def test_command_line_value_shows_no_menu():
    from click import MenuOption

    runner = CliRunner()
    result = runner.invoke(_make_command(MenuOption), ["--color", "blue"])
    assert result.exit_code == 0, result.output
    assert "color=blue" in result.output
    assert "1. red" not in result.output
    assert "2. green" not in result.output


def test_command_line_invalid_value_rejected():
    from click import MenuOption

    runner = CliRunner()
    result = runner.invoke(_make_command(MenuOption), ["--color", "purple"])
    assert result.exit_code == 2, result.output


def test_callback_receives_exact_choice_string():
    from click import MenuOption

    seen = []
    runner = CliRunner()
    result = runner.invoke(_make_command_with_callback(MenuOption, seen), [], input="3\n")
    assert result.exit_code == 0, result.output
    assert "color=blue" in result.output
    assert seen == ["blue"]
    assert isinstance(seen[0], str)


def test_explicit_choice_type_accepted():
    from click import MenuOption

    @click.command()
    def cli(color):
        click.echo(f"color={color}")

    cli.params = [
        MenuOption(
            ["--color"], type=click.Choice(list(CHOICES)), prompt=True
        )
    ]
    runner = CliRunner()
    result = runner.invoke(cli, [], input="2\n")
    assert result.exit_code == 0, result.output
    assert "1. red" in result.output
    assert "color=green" in result.output
