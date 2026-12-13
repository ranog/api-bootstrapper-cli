import pytest
import typer
from typer.testing import CliRunner

from api_bootstrapper_cli.cli import app, main
from tests.conftest import normalize_help_lines


runner = CliRunner()


def test_should_show_main_help():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "bootstrap-env" in result.stdout
    assert "CLI to bootstrap and manage Python API projects" in result.stdout


def test_should_show_bootstrap_env_help(expected_bootstrap_help):
    result = runner.invoke(app=app, args=["bootstrap-env", "--help"])

    assert result.exit_code == 0
    assert normalize_help_lines(result.stdout) == expected_bootstrap_help


def test_should_require_command():
    result = runner.invoke(app, [])

    assert result.exit_code == 2
    assert "Usage:" in result.stdout or "Commands" in result.stdout


def test_should_have_callable_main_function():
    assert callable(main)


def test_should_be_typer_instance():
    assert isinstance(app, typer.Typer)


def test_should_show_add_alembic_help():
    result = runner.invoke(app, ["add-alembic", "--help"])

    assert result.exit_code == 0
    assert "Add Alembic database migrations support" in result.stdout


def test_should_list_all_commands():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "bootstrap-env" in result.stdout
    assert "add-alembic" in result.stdout
    assert "add-pre-commit" in result.stdout
    assert "add-mypy" in result.stdout
    assert "install-skills" in result.stdout
    assert "install-agent-skills" in result.stdout


def test_should_show_bootstrap_env_options(expected_bootstrap_help):
    result = runner.invoke(app, ["bootstrap-env", "--help"])

    assert result.exit_code == 0
    assert normalize_help_lines(result.stdout) == expected_bootstrap_help


@pytest.mark.parametrize(
    ("top_level_command", "grouped_command"),
    [
        ("bootstrap-env", ["env", "bootstrap"]),
        ("add-pre-commit", ["hooks", "add-pre-commit"]),
        ("add-alembic", ["db", "add-alembic"]),
    ],
)
def test_should_keep_top_level_commands_and_grouped_aliases_available(
    top_level_command: str, grouped_command: list[str]
):
    top_level_result = runner.invoke(app, [top_level_command, "--help"])
    grouped_result = runner.invoke(app, [*grouped_command, "--help"])

    assert top_level_result.exit_code == 0
    assert grouped_result.exit_code == 0
