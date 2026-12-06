"""Feature tests: mutually exclusive options via click.Option(..., exclusive=...).

The new API (the ``exclusive`` kwarg) is only accessed inside test
functions, so on the unmodified baseline every test fails individually
(TypeError: unexpected keyword argument) instead of erroring at
collection time.
"""

import click
from click.testing import CliRunner


def _make_cmd():
    @click.command()
    @click.option("--json", "json_out", is_flag=True, exclusive="fmt")
    @click.option("--yaml", "yaml_out", is_flag=True, exclusive="fmt")
    @click.option("--name", default="world")
    def cmd(json_out, yaml_out, name):
        click.echo(f"json={json_out} yaml={yaml_out} name={name}")

    return cmd


def test_two_conflicting_flags_error():
    cmd = _make_cmd()
    result = CliRunner().invoke(cmd, ["--json", "--yaml"])
    assert result.exit_code == 2
    assert "--json" in result.output
    assert "--yaml" in result.output


def test_only_one_given_works():
    cmd = _make_cmd()
    result = CliRunner().invoke(cmd, ["--json"])
    assert result.exit_code == 0
    assert "json=True" in result.output


def test_neither_given_defaults_do_not_trigger():
    cmd = _make_cmd()
    result = CliRunner().invoke(cmd, [])
    assert result.exit_code == 0
    assert "json=False yaml=False" in result.output


def test_value_options_conflict():
    @click.command()
    @click.option("--host", exclusive="src")
    @click.option("--port", exclusive="src")
    def cmd(host, port):
        click.echo(f"host={host} port={port}")

    result = CliRunner().invoke(cmd, ["--host", "a", "--port", "80"])
    assert result.exit_code == 2
    assert "--host" in result.output
    assert "--port" in result.output


def test_value_option_alone_works():
    @click.command()
    @click.option("--host", exclusive="src")
    @click.option("--port", exclusive="src")
    def cmd(host, port):
        click.echo(f"host={host} port={port}")

    result = CliRunner().invoke(cmd, ["--host", "a"])
    assert result.exit_code == 0
    assert "host=a" in result.output


def test_envvar_counts_as_given():
    @click.command()
    @click.option("--token", envvar="MY_TOKEN", exclusive="auth")
    @click.option("--user", envvar="MY_USER", exclusive="auth")
    def cmd(token, user):
        click.echo(f"token={token} user={user}")

    runner = CliRunner()
    # envvar for one + CLI for the other -> conflict
    result = runner.invoke(cmd, ["--user", "bob"], env={"MY_TOKEN": "secret"})
    assert result.exit_code == 2
    assert "--token" in result.output
    assert "--user" in result.output


def test_envvar_alone_works():
    @click.command()
    @click.option("--token", envvar="MY_TOKEN", exclusive="auth")
    @click.option("--user", envvar="MY_USER", exclusive="auth")
    def cmd(token, user):
        click.echo(f"token={token} user={user}")

    result = CliRunner().invoke(cmd, [], env={"MY_TOKEN": "secret"})
    assert result.exit_code == 0
    assert "token=secret" in result.output


def test_default_map_counts_as_given():
    @click.command()
    @click.option("--alpha", exclusive="g")
    @click.option("--beta", exclusive="g")
    def cmd(alpha, beta):
        click.echo(f"alpha={alpha} beta={beta}")

    result = CliRunner().invoke(
        cmd, ["--beta", "2"], default_map={"alpha": "1"}
    )
    assert result.exit_code == 2
    assert "--alpha" in result.output
    assert "--beta" in result.output


def test_group_options_conflict_when_invoking_subcommand():
    @click.group()
    @click.option("--fast", is_flag=True, exclusive="mode")
    @click.option("--safe", is_flag=True, exclusive="mode")
    @click.pass_context
    def cli(ctx, fast, safe):
        ctx.ensure_object(dict)
        ctx.obj["fast"] = fast

    @cli.command()
    def run():
        click.echo("ran")

    result = CliRunner().invoke(cli, ["--fast", "--safe", "run"])
    assert result.exit_code == 2
    assert "--fast" in result.output
    assert "--safe" in result.output


def test_subcommand_of_nested_group_conflict():
    @click.group()
    def cli():
        pass

    @cli.group()
    def inner():
        pass

    @inner.command()
    @click.option("--csv", "csv_out", is_flag=True, exclusive="out")
    @click.option("--xml", "xml_out", is_flag=True, exclusive="out")
    def export(csv_out, xml_out):
        click.echo("exported")

    result = CliRunner().invoke(cli, ["inner", "export", "--csv", "--xml"])
    assert result.exit_code == 2
    assert "--csv" in result.output
    assert "--xml" in result.output


def test_subcommand_of_nested_group_single_ok():
    @click.group()
    def cli():
        pass

    @cli.group()
    def inner():
        pass

    @inner.command()
    @click.option("--csv", "csv_out", is_flag=True, exclusive="out")
    @click.option("--xml", "xml_out", is_flag=True, exclusive="out")
    def export(csv_out, xml_out):
        click.echo(f"csv={csv_out}")

    result = CliRunner().invoke(cli, ["inner", "export", "--csv"])
    assert result.exit_code == 0
    assert "csv=True" in result.output


def test_three_in_group_two_given_error():
    @click.command()
    @click.option("--a", is_flag=True, exclusive="trio")
    @click.option("--b", is_flag=True, exclusive="trio")
    @click.option("--c", is_flag=True, exclusive="trio")
    def cmd(a, b, c):
        click.echo("ok")

    result = CliRunner().invoke(cmd, ["--a", "--c"])
    assert result.exit_code == 2
    assert "--a" in result.output
    assert "--c" in result.output


def test_two_different_groups_do_not_interfere():
    @click.command()
    @click.option("--json", "j", is_flag=True, exclusive="fmt")
    @click.option("--quiet", "q", is_flag=True, exclusive="verb")
    def cmd(j, q):
        click.echo(f"j={j} q={q}")

    result = CliRunner().invoke(cmd, ["--json", "--quiet"])
    assert result.exit_code == 0
    assert "j=True q=True" in result.output


def test_error_is_usage_error_mentions_group():
    cmd = _make_cmd()
    result = CliRunner().invoke(cmd, ["--json", "--yaml"])
    assert result.exit_code == 2
    assert "fmt" in result.output
