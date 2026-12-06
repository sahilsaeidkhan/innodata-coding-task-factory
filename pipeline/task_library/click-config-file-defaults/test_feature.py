import json

import click
from click.testing import CliRunner


def _make_cmd():
    from click import ConfigFileCommand

    @click.command(cls=ConfigFileCommand)
    @click.option("--name", default="world")
    @click.option("--count", default=1, type=int)
    def cli(name, count):
        click.echo(f"name={name} count={count}")

    return cli


def test_json_value_applied(tmp_path):
    from click import ConfigFileCommand  # noqa: F401

    cli = _make_cmd()
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"name": "alice"}), encoding="utf-8")
    result = CliRunner().invoke(cli, ["--config", str(cfg)])
    assert result.exit_code == 0, result.output
    assert "name=alice" in result.output


def test_cli_arg_overrides_file(tmp_path):
    cli = _make_cmd()
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"name": "alice"}), encoding="utf-8")
    result = CliRunner().invoke(cli, ["--config", str(cfg), "--name", "bob"])
    assert result.exit_code == 0, result.output
    assert "name=bob" in result.output


def test_file_overrides_declared_default(tmp_path):
    cli = _make_cmd()
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"count": 5}), encoding="utf-8")
    result = CliRunner().invoke(cli, ["--config", str(cfg)])
    assert result.exit_code == 0, result.output
    assert "count=5" in result.output


def test_toml_file_applied(tmp_path):
    cli = _make_cmd()
    cfg = tmp_path / "config.toml"
    cfg.write_text('name = "tomluser"\ncount = 3\n', encoding="utf-8")
    result = CliRunner().invoke(cli, ["--config", str(cfg)])
    assert result.exit_code == 0, result.output
    assert "name=tomluser" in result.output
    assert "count=3" in result.output


def test_missing_file_clean_error(tmp_path):
    cli = _make_cmd()
    missing = tmp_path / "nope.json"
    result = CliRunner().invoke(cli, ["--config", str(missing)])
    assert result.exit_code == 2, result.output
    assert "Traceback" not in result.output


def test_invalid_json_clean_error(tmp_path):
    cli = _make_cmd()
    cfg = tmp_path / "bad.json"
    cfg.write_text("{not valid json", encoding="utf-8")
    result = CliRunner().invoke(cli, ["--config", str(cfg)])
    assert result.exit_code == 2, result.output
    assert "Traceback" not in result.output


def test_unsupported_extension(tmp_path):
    cli = _make_cmd()
    cfg = tmp_path / "config.yaml"
    cfg.write_text("name: alice\n", encoding="utf-8")
    result = CliRunner().invoke(cli, ["--config", str(cfg)])
    assert result.exit_code == 2, result.output
    assert "Traceback" not in result.output


def test_no_config_defaults_normally():
    cli = _make_cmd()
    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert "name=world" in result.output
    assert "count=1" in result.output


def test_unknown_keys_ignored(tmp_path):
    cli = _make_cmd()
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"name": "carol", "unknown_opt": 123}), encoding="utf-8")
    result = CliRunner().invoke(cli, ["--config", str(cfg)])
    assert result.exit_code == 0, result.output
    assert "name=carol" in result.output


def test_flag_from_file(tmp_path):
    from click import ConfigFileCommand

    @click.command(cls=ConfigFileCommand)
    @click.option("--verbose", is_flag=True, default=False)
    def cli(verbose):
        click.echo(f"verbose={verbose}")

    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"verbose": True}), encoding="utf-8")
    result = CliRunner().invoke(cli, ["--config", str(cfg)])
    assert result.exit_code == 0, result.output
    assert "verbose=True" in result.output


def test_multiple_option_from_file(tmp_path):
    from click import ConfigFileCommand

    @click.command(cls=ConfigFileCommand)
    @click.option("--tag", multiple=True)
    def cli(tag):
        click.echo(f"tags={','.join(tag)}")

    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"tag": ["a", "b", "c"]}), encoding="utf-8")
    result = CliRunner().invoke(cli, ["--config", str(cfg)])
    assert result.exit_code == 0, result.output
    assert "tags=a,b,c" in result.output


def test_config_option_in_help():
    cli = _make_cmd()
    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert "--config" in result.output


def test_non_dict_top_level_clean_error(tmp_path):
    cli = _make_cmd()
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps(["a", "b"]), encoding="utf-8")
    result = CliRunner().invoke(cli, ["--config", str(cfg)])
    assert result.exit_code == 2, result.output
    assert "Traceback" not in result.output
