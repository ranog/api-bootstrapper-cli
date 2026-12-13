from pathlib import Path


def test_should_install_uv_before_running_tests() -> None:
    workflow_path = Path(".github/workflows/ci.yml")
    workflow = workflow_path.read_text(encoding="utf-8")

    assert "uses: astral-sh/setup-uv@" in workflow
    assert workflow.index("uses: astral-sh/setup-uv@") < workflow.index(
        "- name: Run tests"
    )
