from pathlib import Path
import json
import os
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parent
schema = json.loads((root / "check.json").read_text(encoding="utf-8"))

def java(binary):
    home = os.environ.get("SURFINGCODER_JAVA_HOME") or os.environ.get("JAVA_HOME")
    if not home:
        return binary
    name = binary + (".exe" if os.name == "nt" else "")
    return str(Path(home) / "bin" / name)

def prepare():
    if "{java}" in schema["command"]:
        (root / "bin").mkdir(exist_ok=True)
        subprocess.run([java("javac"), "-Xlint:all", "-Werror", "-d", "bin", "Main.java"],
                       cwd=root, check=True, timeout=60)
    if "{native}" in schema["command"]:
        (root / "bin").mkdir(exist_ok=True)
        if os.name == "nt":
            command_line = ["cl", "/nologo", "/std:c17", "/W4", "/WX", "/D_CRT_SECURE_NO_WARNINGS",
                            r"/Fe:bin\row-profile.exe", r"/Fo:bin\main.obj", "main.c"]
            environment = os.environ.get("SURFINGCODER_VCVARS64")
            if environment:
                if not Path(environment).is_file() or any(char in environment for char in '"%!\r\n'):
                    raise RuntimeError("Set SURFINGCODER_VCVARS64 to a valid Visual Studio environment script.")
                comspec = os.environ.get("ComSpec", "cmd.exe")
                command_line = f'"{comspec}" /d /c call "{environment}" >nul && ' + subprocess.list2cmdline(command_line)
        else:
            command_line = [os.environ.get("CC", "cc"), "-std=c17", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-O2", "-o", "bin/row-profile", "main.c"]
        subprocess.run(command_line, cwd=root, check=True, timeout=60)

def command():
    tools = {"{python}": sys.executable, "{bash}": "bash", "{java}": java("java")}
    native = "row-profile.exe" if os.name == "nt" else "row-profile"
    tools["{native}"] = str(root / "bin" / native)
    if os.name == "nt" and "{bash}" in schema["command"]:
        git = shutil.which("git")
        if not git:
            raise RuntimeError("Git Bash is required on Windows.")
        tools["{bash}"] = str(Path(git).resolve().parents[1] / "bin/bash.exe")
    return [tools.get(element, element) for element in schema["command"]]

def run(fixture):
    return subprocess.run([*command(), fixture, *schema["arguments"]], cwd=root, capture_output=True,
                          text=True, encoding="utf-8", timeout=45)

if __name__ == "__main__":
    prepare()
    sample = run(schema["sample"])
    assert sample.returncode == 0, sample.stderr
    data = json.loads(sample.stdout)
    assert [[row["id"], [[fit["case"], fit["quarterTurn"], fit["clearanceMm"]] for fit in row["fits"]]]
            for row in data["instruments"]] == schema["expected"]
    assert data["instruments"][0]["fits"][0]["volumeMm3"] == 2002000
    invalid = run(schema["invalid"])
    assert invalid.returncode == 2 and invalid.stderr, invalid.stdout
    print("Sample and invalid input checks passed.")
