import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import typer
from jinja2 import Template
from rich.console import Console

app = typer.Typer(
    help="Harness de Engenharia de Software para projetos Python e Agentes IA."
)
console = Console()

TEMPLATE_DIR = Path(__file__).parent / "templates" / "base"

ADR_TEMPLATE = """# {{ number }}. {{ title }}

- **Data:** {{ today }}
- **Estado:** Aceite

## Contexto
Descreve o problema técnico ou requisito arquitetural que motivou esta decisão.

## Decisão
Descreve a solução escolhida e como se integra na arquitetura do projeto.

## Alternativas Consideradas
- **Alternativa A:** Vantagens e desvantagens.
- **Alternativa B:** Vantagens e desvantagens.

## Consequências
- **Positivas:** Benefícios esperados.
- **Limitações / Compromissos:** Riscos assumidos e formas de mitigação.
"""


def _get_venv_bin(project_path: Path) -> Path:
    folder = "Scripts" if sys.platform == "win32" else "bin"
    return project_path / ".venv" / folder


def _build_checks(prefix: str) -> list[tuple[str, list[str]]]:
    return [
        ("Linter e Estilo (Ruff)", [f"{prefix}ruff", "check", "src", "tests"]),
        ("Análise Estática de Tipos (Mypy)", [f"{prefix}mypy", "--strict", "src"]),
        (
            "Complexidade Ciclomática (Radon)",
            [f"{prefix}radon", "cc", "src", "-n", "C"],
        ),
        ("Testes e Cobertura (Pytest)", [f"{prefix}pytest", "--cov=src"]),
    ]


def _run_doctor_rich(target: Path) -> bool:
    venv_bin = _get_venv_bin(target)
    prefix = f"{venv_bin}/" if venv_bin.exists() else ""

    for name, cmd in _build_checks(prefix):
        console.print(f"\n[bold cyan]>>> A executar: {name}[/bold cyan]")
        result = subprocess.run(cmd, check=False, cwd=target)
        if result.returncode != 0:
            console.print(f"[bold red]Falha em {name}![/bold red]")
            return False

    console.print("\n[bold green]Todos os diagnósticos passaram![/bold green]")
    return True


def _run_doctor_json(target: Path) -> bool:
    venv_bin = _get_venv_bin(target)
    prefix = f"{venv_bin}/" if venv_bin.exists() else ""
    results: list[dict[str, object]] = []
    all_passed = True

    for name, cmd in _build_checks(prefix):
        res = subprocess.run(
            cmd, check=False, cwd=target, capture_output=True, text=True
        )
        passed = res.returncode == 0
        if not passed:
            all_passed = False
        results.append(
            {
                "check": name,
                "passed": passed,
                "output": (res.stdout + res.stderr).strip(),
            }
        )

    print(
        json.dumps(
            {"passed": all_passed, "checks": results}, indent=2, ensure_ascii=False
        )
    )
    return all_passed


@app.command()
def init(project_name: str, target_dir: Path | None = None) -> None:
    """Cria um novo projeto Python configurado com Git, venv, contratos, testes e CI/CD."""
    base_dir = target_dir if target_dir is not None else Path(".")
    project_path = base_dir / project_name

    if project_path.exists():
        console.print(
            f"[bold red]Erro:[/bold red] O diretório '{project_path}' já existe."
        )
        raise typer.Exit(code=1)

    console.print(f"[bold blue]A criar projeto '{project_name}'...[/bold blue]")
    shutil.copytree(TEMPLATE_DIR, project_path)

    (project_path / "pyproject.toml").write_text(
        f'[build-system]\nrequires = ["setuptools>=68.0"]\nbuild-backend = "setuptools.build_meta"\n\n'
        f'[project]\nname = "{project_name}"\nversion = "0.1.0"\n'
        f'requires-python = ">=3.11"\ndependencies = ["icontract>=2.6.6"]\n\n'
        f"[project.optional-dependencies]\n"
        f'dev = ["ruff", "mypy", "pytest", "pytest-cov", '
        f'"pytest-benchmark", "radon", "pre-commit"]\n\n'
        f'[tool.setuptools.packages.find]\nwhere = ["src"]\n\n'
        f"[tool.ruff]\nline-length = 100\n\n"
        f'[tool.ruff.lint]\nselect = ["E", "F", "I", "C90", "B"]\n\n'
        f"[tool.ruff.lint.mccabe]\nmax-complexity = 10\n",
        encoding="utf-8",
    )
    app_dir = project_path / "src" / "app"
    app_dir.mkdir(parents=True, exist_ok=True)
    (project_path / "src" / "app" / "__init__.py").touch()
    (project_path / "src" / "app" / "core.py").write_text(
        "import icontract\n\n\n"
        '@icontract.require(lambda b: b != 0, "O divisor não pode ser zero")\n'
        "@icontract.ensure(lambda a, b, result: abs(result * b - a) < 1e-9)\n"
        "def safe_divide(a: float, b: float) -> float:\n"
        "    return a / b\n",
        encoding="utf-8",
    )
    unit_tests_dir = project_path / "tests" / "unit"
    unit_tests_dir.mkdir(parents=True, exist_ok=True)
    (project_path / "tests" / "unit" / "__init__.py").touch()
    integration_dir = project_path / "tests" / "integration"
    integration_dir.mkdir(parents=True, exist_ok=True)
    (integration_dir / "__init__.py").touch()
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

    venv_dir = project_path / ".venv"
    subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], check=True)
    venv_pip = _get_venv_bin(project_path) / "pip"
    subprocess.run([str(venv_pip), "install", "--upgrade", "pip"], check=True)
    subprocess.run(
        [str(venv_pip), "install", "-e", ".[dev]"], cwd=project_path, check=True
    )

    freeze_res = subprocess.run(
        [str(venv_pip), "freeze"], capture_output=True, text=True, check=True
    )
    (project_path / "requirements.lock").write_text(freeze_res.stdout, encoding="utf-8")

    subprocess.run(["git", "init", "-b", "main"], cwd=project_path, check=True)
    subprocess.run(["git", "add", "."], cwd=project_path, check=True)
    subprocess.run(
        ["git", "commit", "-m", "chore: inicializar projeto configurado via pyharness"],
        cwd=project_path,
        check=True,
    )

    console.print(f"[bold green]Sucesso![/bold green] Projeto criado em {project_path}")


@app.command()
def doctor(
    project_dir: Path | None = None,
    json_output: bool = typer.Option(
        False,
        "--json",
        help="Devolve o diagnóstico em JSON estruturado para agentes IA.",
    ),
) -> None:
    """Executa diagnóstico estático, métricas de complexidade e testes no projeto."""
    target = project_dir if project_dir is not None else Path(".")
    passed = _run_doctor_json(target) if json_output else _run_doctor_rich(target)
    if not passed:
        raise typer.Exit(code=1)


@app.command()
def fix(project_dir: Path | None = None) -> None:
    """Formata o código (Ruff) e sincroniza o ficheiro requirements.lock."""
    target = project_dir if project_dir is not None else Path(".")
    venv_bin = _get_venv_bin(target)
    prefix = f"{venv_bin}/" if venv_bin.exists() else ""

    subprocess.run([f"{prefix}ruff", "format", "src", "tests"], cwd=target, check=False)
    subprocess.run(
        [f"{prefix}ruff", "check", "--fix", "src", "tests"], cwd=target, check=False
    )

    pip_path = venv_bin / "pip"
    if pip_path.exists():
        freeze = subprocess.run(
            [str(pip_path), "freeze"], capture_output=True, text=True, check=True
        )
        (target / "requirements.lock").write_text(freeze.stdout, encoding="utf-8")

    console.print(
        "[bold green]Código formatado e requirements.lock atualizado![/bold green]"
    )


@app.command()
def commit(message: str, project_dir: Path | None = None) -> None:
    """Valida o projeto (doctor) e cria um commit rastreável (Conventional Commits)."""
    target = project_dir if project_dir is not None else Path(".")
    pattern = r"^(feat|fix|test|refactor|docs|chore|ci|build)(\([a-zA-Z0-9_-]+\))?: .+"
    if not re.match(pattern, message):
        console.print(
            "[bold red]Erro:[/bold red] Usa Conventional Commits (ex: 'feat: adicionar cálculo')."
        )
        raise typer.Exit(code=1)

    if not _run_doctor_rich(target):
        console.print(
            "[bold red]Commit bloqueado:[/bold red] corrige os erros do doctor primeiro."
        )
        raise typer.Exit(code=1)

    subprocess.run(["git", "add", "-A"], cwd=target, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=target, check=True)
    console.print("[bold green]Self-testing commit registado com sucesso![/bold green]")


@app.command()
def sandbox(
    project_dir: Path | None = None,
    cmd: str = typer.Option(
        "pytest", "--cmd", help="Comando a correr no contentor isolado."
    ),
) -> None:
    """Constrói a imagem Docker e executa comandos numa sandbox isolada sem rede."""
    target = project_dir if project_dir is not None else Path(".")
    if not (target / "Dockerfile").exists():
        console.print(
            "[bold red]Erro:[/bold red] Dockerfile não encontrado nesta pasta."
        )
        raise typer.Exit(code=1)

    image_tag = "pyharness-sandbox:latest"
    console.print("[bold cyan]>>> A construir imagem Docker da sandbox...[/bold cyan]")
    build_res = subprocess.run(
        ["docker", "build", "-t", image_tag, "."], check=False, cwd=target
    )
    if build_res.returncode != 0:
        raise typer.Exit(code=build_res.returncode)

    console.print(
        f"[bold cyan]>>> A executar '{cmd}' sem rede (--network none)...[/bold cyan]"
    )
    run_res = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", image_tag, *cmd.split()],
        check=False,
        cwd=target,
    )
    if run_res.returncode != 0:
        raise typer.Exit(code=run_res.returncode)
    console.print("[bold green]Execução na sandbox concluída com sucesso![/bold green]")


@app.command()
def profile(project_dir: Path | None = None) -> None:
    """Executa profiling determinístico (cProfile) e guarda o relatório."""
    target = project_dir if project_dir is not None else Path(".")
    venv_bin = _get_venv_bin(target)
    py_exec = (
        str(venv_bin / "python") if (venv_bin / "python").exists() else sys.executable
    )

    res = subprocess.run(
        [py_exec, "-m", "cProfile", "-s", "cumtime", "-m", "pytest", "tests/unit"],
        check=False,
        cwd=target,
        capture_output=True,
        text=True,
    )
    report_path = target / "profile_report.txt"
    report_path.write_text(res.stdout + "\n" + res.stderr, encoding="utf-8")
    if res.returncode != 0:
        console.print("[bold red]Falha nos testes durante o profiling![/bold red]")
        raise typer.Exit(code=res.returncode)
    console.print(
        f"[bold green]Relatório de performance guardado em {report_path}[/bold green]"
    )


@app.command()
def adr(title: str, project_dir: Path | None = None) -> None:
    """Cria um novo Architecture Decision Record (ADR) numerado em docs/adr/."""
    target = project_dir if project_dir is not None else Path(".")
    adr_dir = target / "docs" / "adr"
    adr_dir.mkdir(parents=True, exist_ok=True)

    existing = sorted(adr_dir.glob("[0-9][0-9][0-9]-*.md"))
    num_str = f"{len(existing) + 1:03d}"
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "decisao"
    file_path = adr_dir / f"{num_str}-{slug}.md"

    rendered = Template(ADR_TEMPLATE).render(
        number=num_str,
        title=title,
        today=date.today().isoformat(),
    )
    file_path.write_text(rendered, encoding="utf-8")
    console.print(f"[bold green]ADR criado:[/bold green] {file_path}")


if __name__ == "__main__":
    app()
