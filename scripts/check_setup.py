
import sys
import os
import importlib.util
import importlib.metadata
import configparser
from pathlib import Path

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
VENV_PATH = ROOT / ".venv"

passed = 0
failed = 0
pending = 0


def check(name, status, message):
    global passed, failed, pending

    symbols = {
        "PASS": "[PASS]",
        "FAIL": "[FAIL]",
        "PENDING": "[PENDING]"
    }

    if status == "PASS":
        passed += 1
    elif status == "FAIL":
        failed += 1
    else:
        pending += 1

    print(f"{symbols[status]} {name}: {message}")


def section(title):
    print(f"\n[{title}]")


# --------------------------------------------------
# HEADER
# --------------------------------------------------

print("\n" + "=" * 65)
print("          INSIGHTIQ PROJECT ENVIRONMENT CHECK")
print("=" * 65)


# --------------------------------------------------
# 1. PYTHON ENVIRONMENT
# --------------------------------------------------

section("1] PYTHON ENVIRONMENT")

check(
    "Virtual environment exists",
    "PASS" if VENV_PATH.is_dir() else "FAIL",
    str(VENV_PATH)
)

current_prefix = Path(sys.prefix).resolve()
expected_prefix = VENV_PATH.resolve()

check(
    "Python running inside project venv",
    "PASS" if current_prefix == expected_prefix else "FAIL",
    f"Active prefix: {current_prefix}"
)

print(f"Python version: {sys.version.split()[0]}")
print(f"Python executable: {sys.executable}")


# --------------------------------------------------
# 2. VIRTUAL ENVIRONMENT ISOLATION
# --------------------------------------------------

section("2] ENVIRONMENT ISOLATION")

config_file = VENV_PATH / "pyvenv.cfg"

if config_file.is_file():
    config = configparser.ConfigParser()
    config.read_string("[venv]\n" + config_file.read_text())

    isolated = config.getboolean(
        "venv",
        "include-system-site-packages",
        fallback=True
    )

    check(
        "System packages isolation",
        "PASS" if not isolated else "FAIL",
        f"include-system-site-packages = {str(isolated).lower()}"
    )
else:
    check(
        "Virtual environment configuration",
        "FAIL",
        "pyvenv.cfg missing"
    )


# --------------------------------------------------
# 3. ROS PACKAGE LEAKAGE
# --------------------------------------------------

section("3] ROS PACKAGE LEAKAGE")

pythonpath = os.environ.get("PYTHONPATH", "")

check(
    "PYTHONPATH",
    "PASS" if not pythonpath else "FAIL",
    pythonpath if pythonpath else "Not configured"
)

ros_paths = [
    path for path in sys.path
    if "/opt/ros/" in path or "/ros2_ws/" in path
]

check(
    "ROS paths in Python search path",
    "FAIL" if ros_paths else "PASS",
    ", ".join(ros_paths) if ros_paths else "None detected"
)

ros_packages = {
    "rclpy",
    "nav2-msgs",
    "nav2-common",
    "turtlebot3-msgs",
    "ros-gz-bridge"
}

installed = {
    dist.metadata["Name"].lower().replace("_", "-")
    for dist in importlib.metadata.distributions()
    if dist.metadata.get("Name")
}

found_ros = sorted(ros_packages.intersection(installed))

check(
    "ROS distributions visible to pip",
    "FAIL" if found_ros else "PASS",
    ", ".join(found_ros) if found_ros else "None detected"
)


# --------------------------------------------------
# 4. PROJECT STRUCTURE
# --------------------------------------------------

section("4] PROJECT STRUCTURE")

required_directories = [
    "backend",
    "backend/api",
    "backend/agents",
    "backend/analytics",
    "backend/rag",
    "backend/services",
    "frontend",
    "data",
    "tests",
    "scripts"
]

for directory in required_directories:
    exists = (ROOT / directory).is_dir()

    check(
        directory,
        "PASS" if exists else "FAIL",
        "Directory exists" if exists else "Directory missing"
    )


# --------------------------------------------------
# 5. PYTHON PACKAGE FILES
# --------------------------------------------------

section("5] PYTHON PACKAGE FILES")

package_files = [
    "backend/__init__.py",
    "backend/api/__init__.py",
    "backend/agents/__init__.py",
    "backend/analytics/__init__.py",
    "backend/rag/__init__.py",
    "backend/services/__init__.py"
]

for file in package_files:
    exists = (ROOT / file).is_file()

    check(
        file,
        "PASS" if exists else "FAIL",
        "File exists" if exists else "File missing"
    )


# --------------------------------------------------
# 6. PYTHON DEPENDENCIES
# --------------------------------------------------

section("6] PYTHON DEPENDENCIES")

required_modules = [
    "fastapi",
    "uvicorn",
    "langchain",
    "langchain_openai",
    "langchain_text_splitters",
    "langgraph",
    "openai",
    "sqlalchemy",
    "psycopg",
    "pgvector",
    "pymupdf",
    "pandas",
    "numpy",
    "sklearn",
    "redis",
    "streamlit",
    "plotly",
    "dotenv",
    "pytest"
]

for module in required_modules:
    try:
        available = importlib.util.find_spec(module) is not None
    except (ImportError, ValueError, ModuleNotFoundError):
        available = False

    check(
        module,
        "PASS" if available else "FAIL",
        "Installed" if available else "Not installed"
    )


# --------------------------------------------------
# 7. CONFIGURATION FILES
# --------------------------------------------------

section("7] CONFIGURATION FILES")

config_files = [
    "requirements.txt",
    ".env",
    ".env.example",
    ".gitignore"
]

for file in config_files:
    exists = (ROOT / file).is_file()

    check(
        file,
        "PASS" if exists else "PENDING",
        "File exists" if exists else "Not created yet"
    )


# --------------------------------------------------
# 8. FASTAPI APPLICATION
# --------------------------------------------------

section("8] FASTAPI APPLICATION")

main_file = ROOT / "backend" / "main.py"

if main_file.is_file():

    check(
        "backend/main.py",
        "PASS",
        "File exists"
    )

    try:
        sys.path.insert(0, str(ROOT))

        from backend.main import app

        check(
            "FastAPI application import",
            "PASS",
            f"Application: {app.title}"
        )

        routes = [
            route.path
            for route in app.routes
            if hasattr(route, "path")
        ]

        print("Available routes:", routes)

    except Exception as error:
        check(
            "FastAPI application import",
            "FAIL",
            str(error)
        )

else:
    check(
        "FastAPI application",
        "PENDING",
        "backend/main.py not created yet"
    )


# --------------------------------------------------
# 9. GIT CONFIGURATION
# --------------------------------------------------

section("9] GIT CONFIGURATION")

git_dir = ROOT / ".git"

check(
    "Git repository",
    "PASS" if git_dir.is_dir() else "PENDING",
    "Initialized" if git_dir.is_dir() else "Not initialized"
)


# --------------------------------------------------
# 10. VERIFICATION SUMMARY
# --------------------------------------------------

print("\n" + "=" * 65)
print("                  VERIFICATION SUMMARY")
print("=" * 65)

print(f"PASSED   : {passed}")
print(f"FAILED   : {failed}")
print(f"PENDING  : {pending}")

print("-" * 65)

if failed == 0 and pending == 0:
    print("RESULT: ALL CHECKS PASSED")
elif failed > 0:
    print("RESULT: ISSUES FOUND — REVIEW FAILED CHECKS")
else:
    print("RESULT: ENVIRONMENT OK — SOME TASKS PENDING")

print("=" * 65)
