from __future__ import annotations

from pathlib import Path

import click
import typer
from rich.console import Console

from api_bootstrapper_cli.core.init_project_use_case import (
    InitializationFailure,
    InitializeProjectRequest,
    InitializeProjectUseCase,
)
from api_bootstrapper_cli.core.project_profiles import get_installed_profile_catalog
from api_bootstrapper_cli.core.protocols import ManagerChoice
from api_bootstrapper_cli.core.shell import ShellError


console = Console()


def list_profiles_callback(
    context: click.Context, _parameter: click.Parameter, value: bool
) -> bool:
    if not value or context.resilient_parsing:
        return value

    catalog = get_installed_profile_catalog()
    console.print("[bold]Available project profiles:[/bold]")
    for installed_profile in catalog.profiles:
        default_marker = (
            " [default]"
            if installed_profile.identifier == catalog.default_identifier
            else ""
        )
        console.print(
            f"- {installed_profile.identifier} ({installed_profile.version})"
            f"{default_marker}: {installed_profile.purpose}",
            markup=False,
        )

    raise typer.Exit()


def init(
    python: str = typer.Option(..., "--python", "-p", help="Python version to install"),
    path: Path = typer.Option(
        Path("."),
        "--path",
        help="Project directory path",
        file_okay=False,
        dir_okay=True,
        resolve_path=True,
    ),
    install: bool = typer.Option(
        True,
        "--install/--no-install",
        help="Install dependencies after environment setup",
    ),
    manager: ManagerChoice = typer.Option(
        ManagerChoice.pyenv,
        "--manager",
        help="Python environment / dependency manager backend.",
        case_sensitive=False,
    ),
    profile: str | None = typer.Option(
        None,
        "--profile",
        help="Installed project profile to apply.",
    ),
    list_profiles: bool = typer.Option(
        False,
        "--list-profiles",
        help="List installed profiles and exit without creating a project.",
        is_eager=True,
        callback=list_profiles_callback,
    ),
) -> None:
    """Initialize a complete Python project with a bundled profile."""
    try:
        selected_profile = get_installed_profile_catalog().resolve(profile)
        console.print(
            "\n[bold cyan]Selected profile: "
            f"{selected_profile.identifier} ({selected_profile.version})[/bold cyan]"
        )
        console.print(f"[bold]Purpose:[/bold] {selected_profile.purpose}")
        console.print(
            f"[bold]Capabilities:[/bold] {', '.join(selected_profile.capabilities)}\n"
        )

        outcome = InitializeProjectUseCase().execute(
            InitializeProjectRequest(
                project_root=path,
                python_version=python,
                manager=manager,
                install_dependencies=install,
                profile_identifier=profile,
            )
        )

        console.print(
            "[bold green]✓ Project initialized successfully "
            f"with profile {outcome.profile_identifier} "
            f"({outcome.profile_version}).[/bold green]"
        )
        console.print(
            f"[bold]Metadata:[/bold] {outcome.metadata_path.relative_to(path)}"
        )
        console.print("[bold]Next steps:[/bold]")
        for next_step in outcome.next_steps:
            console.print(f"  {next_step}")
        console.print()
    except ValueError as error:
        console.print(f"\n[bold red]✗ Initialization failed:[/bold red] {error}\n")
        console.print(f"[bold]Profile:[/bold] {profile or 'default'}")
        console.print("[bold]Step:[/bold] validation")
        console.print(
            "[bold]Next step:[/bold] Choose an installed profile and retry the command."
        )
        raise typer.Exit(1) from error
    except InitializationFailure as error:
        console.print(f"\n[bold red]✗ Initialization failed:[/bold red] {error}\n")
        console.print(f"[bold]Profile:[/bold] {error.profile_identifier}")
        console.print(f"[bold]Step:[/bold] {error.step}")
        console.print(f"[bold]Next step:[/bold] {error.retry_hint}")
        raise typer.Exit(1) from error
    except (RuntimeError, OSError, ShellError) as error:
        console.print(f"\n[bold red]✗ Initialization failed:[/bold red] {error}\n")
        raise typer.Exit(1) from error
    except Exception as error:
        console.print(
            f"\n[bold red]✗ Initialization failed (unexpected):[/bold red] {error}\n"
        )
        raise typer.Exit(1) from error
