"""Tests for click.DateRange feature."""
from datetime import datetime

import click
import pytest
from click.testing import CliRunner


def _make_option_cli():
    @click.command()
    @click.option("--range", "rng", type=click.DateRange())
    def cli(rng):
        click.echo(f"{rng.start.isoformat()}|{rng.end.isoformat()}|{type(rng).__name__}")

    return cli


def test_valid_range_via_option():
    runner = CliRunner()
    cli = _make_option_cli()
    result = runner.invoke(cli, ["--range", "2026-01-01:2026-01-31"])
    assert result.exit_code == 0, result.output
    assert "2026-01-01T00:00:00" in result.output
    assert "2026-01-31T00:00:00" in result.output
    assert "DateRangeValue" in result.output


def test_valid_range_direct_convert():
    dr = click.DateRange()
    value = dr.convert("2026-01-01:2026-01-31", None, None)
    assert value.start == datetime(2026, 1, 1)
    assert value.end == datetime(2026, 1, 31)


def test_unpacking():
    dr = click.DateRange()
    value = dr.convert("2026-03-01:2026-03-15", None, None)
    start, end = value
    assert start == datetime(2026, 3, 1)
    assert end == datetime(2026, 3, 15)


def test_custom_formats():
    dr = click.DateRange(formats=["%d/%m/%Y"])
    value = dr.convert("01/02/2026:03/02/2026", None, None)
    assert value.start == datetime(2026, 2, 1)
    assert value.end == datetime(2026, 2, 3)


def test_custom_formats_via_option():
    runner = CliRunner()

    @click.command()
    @click.option("--range", "rng", type=click.DateRange(formats=["%d/%m/%Y"]))
    def cli(rng):
        click.echo(f"{rng.start:%Y-%m-%d}|{rng.end:%Y-%m-%d}")

    result = runner.invoke(cli, ["--range", "01/02/2026:03/02/2026"])
    assert result.exit_code == 0, result.output
    assert "2026-02-01|2026-02-03" in result.output


def test_start_after_end_option_error():
    runner = CliRunner()
    cli = _make_option_cli()
    result = runner.invoke(cli, ["--range", "2026-02-01:2026-01-01"])
    assert result.exit_code == 2
    assert result.output.strip() != ""


def test_start_after_end_direct_fail():
    dr = click.DateRange()
    with pytest.raises(click.BadParameter):
        dr.convert("2026-02-01:2026-01-01", None, None)


def test_malformed_date_error():
    runner = CliRunner()
    cli = _make_option_cli()
    result = runner.invoke(cli, ["--range", "2026-13-01:2026-12-01"])
    assert result.exit_code == 2


def test_missing_colon_error():
    runner = CliRunner()
    cli = _make_option_cli()
    result = runner.invoke(cli, ["--range", "2026-01-01"])
    assert result.exit_code == 2


def test_empty_side_error():
    runner = CliRunner()
    cli = _make_option_cli()
    result = runner.invoke(cli, ["--range", ":2026-01-01"])
    assert result.exit_code == 2
    result2 = runner.invoke(cli, ["--range", "2026-01-01:"])
    assert result2.exit_code == 2


def test_used_as_argument():
    runner = CliRunner()

    @click.command()
    @click.argument("rng", type=click.DateRange())
    def cli(rng):
        click.echo(f"{rng.start:%Y-%m-%d}|{rng.end:%Y-%m-%d}")

    result = runner.invoke(cli, ["2026-05-01:2026-05-10"])
    assert result.exit_code == 0, result.output
    assert "2026-05-01|2026-05-10" in result.output


def test_convert_idempotent():
    dr = click.DateRange()
    value = dr.convert("2026-01-01:2026-01-31", None, None)
    again = dr.convert(value, None, None)
    assert again is value
    assert again.start == datetime(2026, 1, 1)
    assert again.end == datetime(2026, 1, 31)


def test_same_day_range_valid():
    dr = click.DateRange()
    value = dr.convert("2026-06-15:2026-06-15", None, None)
    assert value.start == value.end == datetime(2026, 6, 15)
