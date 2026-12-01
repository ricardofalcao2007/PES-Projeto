import shutil
import subprocess
import sys
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer(help="Harness de Engenharia de Software para projetos Python e Agentes IA.")
console = Console()

TEMPLATE_DIR = Path(__file__).parent / "templates" / "base"


def _get_venv_bin(project_path: Path) -> Path:
    folder = "Scripts" if sys.platform == "win32" else "bin"
    return project_path / ".venv" / folder


@app.command()
def init(project_name: str, target_dir: Path | None = None) -> None:
    """Cria um novo projeto Python configurado com Git, venv, contratos, testes e CI/CD."""
    base_dir = target_dir if target_dir is not None else Path(".")
    project_path = base_dir / project_name

    if project_path.exists():
        console.print(f"[bold red]Erro:[/bold red] O diretório '{project_path}' já existe.")
        raise typer.Exit(code=1)

    console.print(f"[bold blue]A criar projeto '{project_name}'...[/bold blue]")
    shutil.copytree(TEMPLATE_DIR, project_path)

    # 1. Gerar pyproject.toml declarativo no novo projeto
    (project_path / "pyproject.toml").write_text(
        f'[build-system]\nrequires = ["setuptools>=68.0"]\nbuild-backend = "setuptools.build_meta"\n\n'
        f'[project]\nname = "{project_name}"\nversion = "0.1.0"\n'
        f'requires-python = ">=3.11"\ndependencies = ["icontract>=2.6.6"]\n\n'
        f'[project.optional-dependencies]\n'
        f'dev = ["ruff", "mypy", "pytest", "pytest-cov", "pytest-benchmark", "radon", "pre-commit"]\n\n'
        f'[tool.setuptools.packages.find]\nwhere = ["src"]\n\n'
        f'[tool.ruff]\nline-length = 100\n\n'
        f'[tool.ruff.lint]\nselect = ["E", "F", "I", "C90", "B"]\n\n'
        f'[tool.ruff.lint.mccabe]\nmax-complexity = 10\n',
        encoding="utf-8",
    )

    # 2. Gerar código inicial com contratos e testes unitários
    (project_path / "src" / "app").mkdir(parents=True, exist_ok=True)
    (project_path / "tests" / "unit").mkdir(parents=True, exist_ok=True)
    (project_path / "tests" / "integration").mkdir(parents=True, exist_ok=True)
    (project_path / "src" / "app" / "__init__.py").touch()
    (project_path / "src" / "app" / "core.py").write_text(
        "import icontract\n\n\n"
        '@icontract.require(lambda b: b != 0, "O divisor não pode ser zero")\n'
        "@icontract.ensure(lambda a, b, result: abs(result * b - a) < 1e-9)\n"
        "def safe_divide(a: float, b: float) -> float:\n"
        "    return a / b\n",
        encoding="utf-8",
    )
    (project_path / "tests" / "unit" / "__init__.py").touch()
    (project_path / "tests" / "unit" / "test_core.py").write_text(
        "import icontract\n"
        "import pytest\n\n"
        "from app.core import safe_divide\n\n\n"
        "def test_safe_divide_valid() -> None:\n"
        "    assert safe_divide(10.0, 2.0) == 5.0\n\n\n"
        "def test_safe_divide_zero_violation() -> None:\n"
        "    with pytest.raises(icontract.ViolationError):\n"
        "        safe_divide(10.0, 0.0)\n",
        encoding="utf-8",
    )

    # 3. Criar ambiente virtual nativo e instalar dependências com pip
    venv_dir = project_path / ".venv"
    subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], check=True)
    venv_pip = _get_venv_bin(project_path) / "pip"
    subprocess.run([str(venv_pip), "install", "--upgrade", "pip"], check=True)
    subprocess.run([str(venv_pip), "install", "-e", ".[dev]"], cwd=project_path, check=True)

    freeze_res = subprocess.run(
        [str(venv_pip), "freeze"], capture_output=True, text=True, check=True
    )
    (project_path / "requirements.lock").write_text(freeze_res.stdout, encoding="utf-8")

    # 4. Inicializar repositório Git e criar o commit inicial rastreável
    subprocess.run(["git", "init", "-b", "main"], cwd=project_path, check=True)
    subprocess.run(["git", "add", "."], cwd=project_path, check=True)
    subprocess.run(
        ["git", "commit", "-m", "chore: inicializar projeto configurado via pyharness"],
        cwd=project_path,
        check=True,
    )

    console.print(f"[bold green]Sucesso![/bold green] Projeto criado em {project_path}")


@app.command()
def doctor(project_dir: Path | None = None) -> None:
    """Executa diagnóstico estático, métricas de complexidade e testes no projeto."""
    target = project_dir if project_dir is not None else Path(".")
    venv_bin = _get_venv_bin(target)
    prefix = f"{venv_bin}/" if venv_bin.exists() else ""

    checks = [
        ("Linter e Estilo (Ruff)", [f"{prefix}ruff", "check", "src", "tests"]),
        ("Análise Estática de Tipos (Mypy)", [f"{prefix}mypy", "--strict", "src"]),
        ("Complexidade Ciclomática (Radon)", [f"{prefix}radon", "cc", "src", "-n", "C"]),
        ("Testes e Cobertura (Pytest)", [f"{prefix}pytest", "--cov=src"]),
    ]

    for name, cmd in checks:
        console.print(f"\n[bold cyan]>>> A executar: {name}[/bold cyan]")
        result = subprocess.run(cmd, check=False, cwd=target)
        if result.returncode != 0:
            console.print(f"[bold red]Falha em {name}![/bold red]")
            raise typer.Exit(code=result.returncode)

    console.print("\n[bold green]Todos os diagnósticos passaram![/bold green]")


if __name__ == "__main__":
    app()
