import json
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
        ".dockerignore",
        ".pre-commit-config.yaml",
        ".github/workflows/ci.yml",
        "src/app/__init__.py",
        "src/app/core.py",
        "tests/unit/__init__.py",
        "tests/unit/test_core.py",
        "tests/integration/__init__.py",
    ]
    for rel_path in expected_files:
        assert (project_dir / rel_path).is_file(), f"Ficheiro em falta: {rel_path}"

    pyproject_text = (project_dir / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "meu-servico"' in pyproject_text


def test_init_fails_when_directory_exists(tmp_path: Path) -> None:
    (tmp_path / "existente").mkdir()
    result = runner.invoke(app, ["init", "existente", "--target-dir", str(tmp_path)])
    assert result.exit_code == 1
    assert "já existe" in " ".join(result.output.split())


@patch("pyharness.cli.subprocess.run")
def test_doctor_passes_when_all_checks_succeed(
    mock_run: MagicMock, tmp_path: Path
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "ok"\n', encoding="utf-8"
    )
    mock_run.return_value = MagicMock(returncode=0)

    result = runner.invoke(app, ["doctor", "--project-dir", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert "Todos os diagnósticos passaram!" in result.output
    assert mock_run.call_count == 4


@patch("pyharness.cli.subprocess.run")
def test_doctor_fails_on_static_analysis_error(
    mock_run: MagicMock, tmp_path: Path
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "fail"\n', encoding="utf-8"
    )
    mock_run.side_effect = [
        MagicMock(returncode=0),
        MagicMock(returncode=1),
    ]

    result = runner.invoke(app, ["doctor", "--project-dir", str(tmp_path)])

    assert result.exit_code != 0
    assert mock_run.call_count == 2


@patch("pyharness.cli.subprocess.run")
def test_doctor_json_output_success_and_failure(
    mock_run: MagicMock, tmp_path: Path
) -> None:
    mock_run.return_value = MagicMock(returncode=0, stdout="ok", stderr="")
    res_ok = runner.invoke(app, ["doctor", "--project-dir", str(tmp_path), "--json"])
    assert res_ok.exit_code == 0
    payload_ok = json.loads(res_ok.output)
    assert payload_ok["passed"] is True
    assert len(payload_ok["checks"]) == 4

    mock_run.side_effect = [
        MagicMock(returncode=0, stdout="ok", stderr=""),
        MagicMock(returncode=1, stdout="", stderr="mypy error"),
        MagicMock(returncode=0, stdout="ok", stderr=""),
        MagicMock(returncode=0, stdout="ok", stderr=""),
    ]
    res_fail = runner.invoke(app, ["doctor", "--project-dir", str(tmp_path), "--json"])
    assert res_fail.exit_code == 1
    payload_fail = json.loads(res_fail.output)
    assert payload_fail["passed"] is False


@patch("pyharness.cli.subprocess.run")
def test_fix_formats_and_updates_lockfile(mock_run: MagicMock, tmp_path: Path) -> None:
    venv_bin = tmp_path / ".venv" / ("Scripts" if Path().anchor == "\\" else "bin")
    venv_bin.mkdir(parents=True)
    pip_file = venv_bin / "pip"
    pip_file.touch()

    mock_run.side_effect = [
        MagicMock(returncode=0),
        MagicMock(returncode=0),
        MagicMock(returncode=0, stdout="ruff==0.17.6\n"),
    ]

    result = runner.invoke(app, ["fix", "--project-dir", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert (tmp_path / "requirements.lock").read_text(
        encoding="utf-8"
    ) == "ruff==0.17.6\n"


def test_commit_rejects_invalid_conventional_message(tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["commit", "mensagem sem prefixo", "--project-dir", str(tmp_path)]
    )
    assert result.exit_code == 1
    assert "Conventional Commits" in result.output


@patch("pyharness.cli.subprocess.run")
def test_commit_blocked_when_doctor_fails(mock_run: MagicMock, tmp_path: Path) -> None:
    mock_run.return_value = MagicMock(returncode=1)

    result = runner.invoke(
        app, ["commit", "feat: nova funcionalidade", "--project-dir", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert "Commit bloqueado" in result.output


@patch("pyharness.cli.subprocess.run")
def test_commit_succeeds_when_doctor_passes(
    mock_run: MagicMock, tmp_path: Path
) -> None:
    mock_run.return_value = MagicMock(returncode=0)

    result = runner.invoke(
        app, ["commit", "feat(cli): adicionar teste", "--project-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.output
    assert "Self-testing commit registado com sucesso!" in result.output
    assert mock_run.call_count == 6


def test_sandbox_fails_without_dockerfile(tmp_path: Path) -> None:
    result = runner.invoke(app, ["sandbox", "--project-dir", str(tmp_path)])
    assert result.exit_code == 1
    assert "Dockerfile não encontrado" in result.output


@patch("pyharness.cli.subprocess.run")
def test_sandbox_runs_build_and_container(mock_run: MagicMock, tmp_path: Path) -> None:
    (tmp_path / "Dockerfile").write_text("FROM python:3.12-slim\n", encoding="utf-8")

    mock_run.return_value = MagicMock(returncode=0)
    res_ok = runner.invoke(
        app, ["sandbox", "--project-dir", str(tmp_path), "--cmd", "pytest -q"]
    )
    assert res_ok.exit_code == 0
    assert "Execução na sandbox concluída com sucesso!" in res_ok.output

    mock_run.side_effect = [MagicMock(returncode=2)]
    res_build_fail = runner.invoke(app, ["sandbox", "--project-dir", str(tmp_path)])
    assert res_build_fail.exit_code == 2

    mock_run.side_effect = [MagicMock(returncode=0), MagicMock(returncode=3)]
    res_run_fail = runner.invoke(app, ["sandbox", "--project-dir", str(tmp_path)])
    assert res_run_fail.exit_code == 3


@patch("pyharness.cli.subprocess.run")
def test_profile_generates_report_and_handles_failure(
    mock_run: MagicMock, tmp_path: Path
) -> None:
    mock_run.return_value = MagicMock(
        returncode=0, stdout="100 function calls", stderr=""
    )
    res_ok = runner.invoke(app, ["profile", "--project-dir", str(tmp_path)])
    assert res_ok.exit_code == 0
    report = tmp_path / "profile_report.txt"
    assert report.is_file()
    assert "100 function calls" in report.read_text(encoding="utf-8")

    mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="Test failed")
    res_fail = runner.invoke(app, ["profile", "--project-dir", str(tmp_path)])
    assert res_fail.exit_code == 1
    assert "Falha nos testes durante o profiling!" in res_fail.output


def test_adr_creates_sequential_numbered_files(tmp_path: Path) -> None:
    res1 = runner.invoke(app, ["adr", "Usar FastAPI", "--project-dir", str(tmp_path)])
    res2 = runner.invoke(
        app, ["adr", "Adotar PostgreSQL", "--project-dir", str(tmp_path)]
    )

    assert res1.exit_code == 0
    assert res2.exit_code == 0

    adr1 = tmp_path / "docs" / "adr" / "001-usar-fastapi.md"
    adr2 = tmp_path / "docs" / "adr" / "002-adotar-postgresql.md"
    assert adr1.is_file()
    assert adr2.is_file()
    assert "# 001. Usar FastAPI" in adr1.read_text(encoding="utf-8")
