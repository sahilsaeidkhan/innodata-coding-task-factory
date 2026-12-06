"""Feature tests for command aliases for click groups.

A command registered with ``aliases=[...]`` must be invocable by its
primary name or any alias, while ``list_commands`` / ``--help`` only
show primary names.

The new API is only accessed inside test functions (via helpers called
from tests) so that on the unmodified baseline each test fails
individually instead of causing a collection error.
"""

import re

import click
from click.testing import CliRunner


def _make_multi_cli():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["ls"])
    def list_items():
        click.echo("listing items")

    @cli.command(aliases=["rm"])
    def remove_item():
        click.echo("removing item")

    return cli


def test_alias_invokes_command():
    runner = CliRunner()
    cli = _make_multi_cli()
    result = runner.invoke(cli, ["ls"])
    assert result.exit_code == 0
    assert "listing items" in result.output


def test_primary_name_still_works():
    runner = CliRunner()
    cli = _make_multi_cli()
    result = runner.invoke(cli, ["list-items"])
    assert result.exit_code == 0
    assert "listing items" in result.output


def test_command_stores_aliases():
    @click.command(aliases=["ls", "dir"])
    def list_items():
        click.echo("listing items")

    assert list_items.aliases == ["ls", "dir"]


def test_default_aliases_empty():
    cmd = click.Command("plain")
    assert cmd.aliases == []


def test_get_command_alias_and_primary_same_object():
    cli = _make_multi_cli()
    ctx = click.Context(cli)
    primary = cli.get_command(ctx, "list-items")
    via_alias = cli.get_command(ctx, "ls")
    assert primary is not None
    assert via_alias is primary


def test_list_commands_primary_only_no_duplicates():
    cli = _make_multi_cli()
    ctx = click.Context(cli)
    names = cli.list_commands(ctx)
    assert "list-items" in names
    assert "remove-item" in names
    assert "ls" not in names
    assert "rm" not in names
    assert len(names) == len(set(names))


def test_group_help_lists_primary_not_alias():
    runner = CliRunner()
    cli = _make_multi_cli()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "list-items" in result.output
    # The alias must not appear as a separate command entry (a line
    # starting with the alias name in the Commands listing).
    assert not re.search(r"^\s+ls\s", result.output, re.MULTILINE)
    assert not re.search(r"^\s+rm\s", result.output, re.MULTILINE)


def test_unknown_command_still_fails_exit_2():
    runner = CliRunner()
    cli = _make_multi_cli()
    result = runner.invoke(cli, ["does-not-exist"])
    assert result.exit_code == 2


def test_alias_in_nested_group_resolves():
    runner = CliRunner()

    @click.group()
    def cli():
        pass

    @cli.group()
    def admin():
        pass

    @admin.command(aliases=["ls"])
    def list_users():
        click.echo("listing users")

    result = runner.invoke(cli, ["admin", "ls"])
    assert result.exit_code == 0
    assert "listing users" in result.output


def test_primary_name_shadows_alias():
    runner = CliRunner()

    @click.group()
    def cli():
        pass

    @cli.command(aliases=["ls"])
    def list_items():
        click.echo("from list-items")

    @cli.command(name="ls")
    def ls_command():
        click.echo("from primary ls")

    result = runner.invoke(cli, ["ls"])
    assert result.exit_code == 0
    assert "from primary ls" in result.output

    ctx = click.Context(cli)
    assert cli.get_command(ctx, "ls") is ls_command


def test_two_commands_different_aliases_both_resolve():
    runner = CliRunner()
    cli = _make_multi_cli()
    result_ls = runner.invoke(cli, ["ls"])
    result_rm = runner.invoke(cli, ["rm"])
    assert result_ls.exit_code == 0
    assert "listing items" in result_ls.output
    assert result_rm.exit_code == 0
    assert "removing item" in result_rm.output


def test_alias_help_shows_command_help():
    runner = CliRunner()

    @click.group()
    def cli():
        pass

    @cli.command(aliases=["ls"])
    def list_items():
        """List all the items."""
        click.echo("listing items")

    result = runner.invoke(cli, ["ls", "--help"])
    assert result.exit_code == 0
    assert "List all the items." in result.output
