import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def measure_cmd(cmd: list[str], cwd: Path | None = None) -> tuple[float, int]:
    start = time.perf_counter()
    res = subprocess.run(cmd, check=False, cwd=cwd, capture_output=True, text=True)
    elapsed = time.perf_counter() - start
    return elapsed, res.returncode


def main() -> None:
    tmp_root = Path(tempfile.mkdtemp(prefix="pyharness_bench_"))
    project_name = "bench-app"
    project_dir = tmp_root / project_name
    results: list[tuple[str, float, str]] = []

    try:
        t_init, rc_init = measure_cmd(["pyharness", "init", project_name, "--target-dir", str(tmp_root)])
        results.append(("Scaffolding + venv + Git (`pyharness init`)", t_init, "OK" if rc_init == 0 else "FALHA"))

        if rc_init == 0:
            t_doc, rc_doc = measure_cmd(["pyharness", "doctor", "--project-dir", str(project_dir)])
            results.append(("Validação completa (`pyharness doctor`)", t_doc, "OK" if rc_doc == 0 else "FALHA"))

            t_prof, rc_prof = measure_cmd(["make", "profile"], cwd=project_dir)
            results.append(("Profiling de desempenho (`make profile`)", t_prof, "OK" if rc_prof == 0 else "FALHA"))

            if shutil.which("docker"):
                t_sbx, rc_sbx = measure_cmd(["make", "sandbox-check"], cwd=project_dir)
                results.append(("Sandbox isolada sem rede (`make sandbox-check`)", t_sbx, "OK" if rc_sbx == 0 else "FALHA"))
            else:
                results.append(("Sandbox isolada sem rede (`make sandbox-check`)", 0.0, "N/A (Docker indisponível)"))

        print("\n### Resultados Experimentais (`pyharness`)\n")
        print("| Operação | Tempo (s) | Estado |")
        print("| :--- | :---: | :---: |")
        for op, sec, status in results:
            print(f"| {op} | {sec:.3f}s | {status} |")
        print()
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


if __name__ == "__main__":
    main()
