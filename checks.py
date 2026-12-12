import hashlib
import os
import platform
import shlex
import subprocess
import sys
import sysconfig
import tempfile
import zipfile
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / "report.md"
CHECKS = {
    "black": "black --check --diff src tests",
    "flake8": "flake8 src --extend-ignore=CCR001",
    "complexity": "flake8 src --max-cognitive-complexity=7 --select=CCR001",
    "pyrefly": "pyrefly check --config pyrefly.toml",
    "vulture": "vulture src vulture_whitelist.py",
    "bandit": "bandit -r src",
    "pytest": "pytest -q -ra",
}
EXTRA = ["vulture tests", "bandit -r tests"]
PACKAGES = (
    "black flake8 flake8-cognitive-complexity pyrefly vulture bandit pytest requests"
)


def append(text):
    with REPORT.open("a", encoding="utf-8") as file:
        file.write(text + "\n")


def start():
    commit = os.getenv("GITHUB_SHA", "локальная копия")
    REPORT.write_text("# ДЗ 6. Результаты проверок\n\n", encoding="utf-8")
    append(f"Версия `{commit}` · Python {platform.python_version()}\n")
    append(", ".join(f"{p} {version(p)}" for p in PACKAGES.split()))
    append("\n## Исправленный проект\n")


def run(command, cwd=ROOT):
    if os.name == "nt" and command == CHECKS["black"]:
        paths = sorted(
            p.relative_to(cwd)
            for d in ("src", "tests")
            for p in (Path(cwd) / d).rglob("*.py")
        )
        if not paths:
            raise SystemExit("No Python files to check")
        codes = [
            run(f'black --check --diff "{path.as_posix()}"', cwd) for path in paths
        ]
        code = next((value for value in codes if value), 0)
        append(f"### `{command}` · {len(paths)} файлов · код {code}\n")
        return code
    args = shlex.split(command)
    if os.name == "nt" and args[0] == "flake8":
        args.extend(["-j", "1"])
    if args[0] == "pytest":
        args = [sys.executable, "-m", *args]
    elif args[0] == "pyrefly":
        exe = "pyrefly.exe" if os.name == "nt" else "pyrefly"
        args[0] = str(Path(sysconfig.get_path("scripts")) / exe)
    try:
        proc = subprocess.run(
            args,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONUTF8": "1", "NO_COLOR": "1"},
        )
    except OSError as exc:
        message = f"{args[0]} — {exc}"
        if getattr(exc, "winerror", None) == 4551:
            message += "\nWindows заблокировала запуск. Проверка не пройдена."
        append(f"### `{command}` · ошибка запуска\n\n{message}\n")
        raise SystemExit(message) from exc
    print(command, proc.returncode, flush=True)
    print(proc.stdout)
    append(f"### `{command}` · код {proc.returncode}\n")
    output = proc.stdout.rstrip().replace(str(cwd), ".").replace(str(ROOT), ".")
    output = output.replace(str(Path.home()), "~")
    append(f"````text\n{output}\n````\n")
    return proc.returncode


def compare():
    append("## Дополнительная диагностика tests/ после исправлений\n")
    for command in EXTRA:
        code = run(command)
        if code not in ((0, 3) if command.startswith("vulture") else (0, 1)):
            raise SystemExit(code)
    append("## До исправлений · исходный комплект\n")
    archive = ROOT / "baseline.zip"
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    append(f"SHA-256 `{checksum}`\n")
    with tempfile.TemporaryDirectory() as folder:
        with zipfile.ZipFile(archive) as source:
            source.extractall(folder)
        for name, command in CHECKS.items():
            if name == "pytest":
                break
            if name == "vulture":
                command = "vulture src"
            run(command, folder)
        for command in EXTRA:
            run(command, folder)
        append(
            "## Промежуточный замер · исправлены отступ call_register и имя правила Pyrefly\n"
        )
        manager = Path(folder) / "src/ru/hse/client/AccountManager.py"
        original = manager.read_text(encoding="utf-8")
        manager.write_text(
            original.replace("\ndef call_register", "\n    def call_register"),
            encoding="utf-8",
        )
        (Path(folder) / "pyrefly.toml").write_bytes(
            (ROOT / "pyrefly.toml").read_bytes()
        )
        for name in ("flake8", "complexity", "pyrefly", "vulture", "bandit"):
            run("vulture src" if name == "vulture" else CHECKS[name], folder)


def summary():
    text = REPORT.read_text(encoding="utf-8")
    if len(text.encode()) > 950000:
        text = text.split("## Дополнительная диагностика")[0]
        text += "\nПолный вывод доступен в артефакте static-analysis.\n"
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as file:
        file.write(text)


def main():
    task = sys.argv[1] if len(sys.argv) > 1 else "all"
    if task == "summary":
        summary()
        return
    if task in ("all", "black"):
        start()
    if task not in (*CHECKS, "all", "compare"):
        raise SystemExit("Unknown check")
    for name, command in CHECKS.items():
        if task in ("all", name):
            code = run(command)
            if code:
                raise SystemExit(code)
    if task in ("all", "compare"):
        compare()


if __name__ == "__main__":
    main()
