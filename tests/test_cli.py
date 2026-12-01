from pathlib import Path
from unittest.mock import MagicMock, patch

from typer.testing import CliRunner

from pyharness.cli import app

runner = CliRunner()


@patch("pyharness.cli.subprocess.run")
def test_init_creates_expected_structure(mock_run: MagicMock, tmp_path: Path) -> None:
    mock_run.return_value = MagicMock(returncode=0, stdout="icontract==2.7.1\n")

    result = runner.invoke(app, ["init", "meu-servico", "--target-dir", str(tmp_path)])

    assert result.exit_code == 0, result.output
    project_dir = tmp_path / "meu-servico"

    expected_files = [
        "AGENTS.md",
        "Dockerfile",
        "Makefile",
        "pyproject.toml",
        "requirements.lock",
        ".gitignore",
        ".pre-commit-config.yaml",
        ".github/workflows/ci.yml",
        "src/app/__init__.py",
        "src/app/core.py",
        "tests/unit/__init__.py",
        "tests/unit/test_core.py",
    ]
    for rel_path in expected_files:
        assert (project_dir / rel_path).is_file(), f"Ficheiro em falta: {rel_path}"

    pyproject_text = (project_dir / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "meu-servico"' in pyproject_text


@patch("pyharness.cli.subprocess.run")
def test_doctor_passes_when_all_checks_succeed(mock_run: MagicMock, tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "ok"\n', encoding="utf-8")
    mock_run.return_value = MagicMock(returncode=0)

    result = runner.invoke(app, ["doctor", "--project-dir", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert "Todos os diagnósticos passaram!" in result.output
    assert mock_run.call_count == 4


@patch("pyharness.cli.subprocess.run")
def test_doctor_fails_on_static_analysis_error(mock_run: MagicMock, tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "fail"\n', encoding="utf-8")
    # Simula sucesso no Ruff (0) e falha no Mypy (1)
    mock_run.side_effect = [
        MagicMock(returncode=0),
        MagicMock(returncode=1),
    ]

    result = runner.invoke(app, ["doctor", "--project-dir", str(tmp_path)])

    assert result.exit_code != 0
    assert mock_run.call_count == 2
