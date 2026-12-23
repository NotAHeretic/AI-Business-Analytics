
import sys
import os
import importlib.util
import configparser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENV_PATH = ROOT / ".venv"

passed = 0
failed = 0
pending = 0


def check(name, status, message):
    global passed, failed, pending

    if status == "PASS":
        passed += 1
    elif status == "FAIL":
        failed += 1
    else:
        pending += 1

    print(f"[{status}] {name}: {message}")


def section(title):
    print(f"\n[{title}]")


print("\n" + "=" * 65)
print("          INSIGHTIQ PROJECT ENVIRONMENT CHECK")
print("=" * 65)


# 1. Python environment
section("1. PYTHON ENVIRONMENT")

check(
    "Virtual environment",
    "PASS" if VENV_PATH.is_dir() else "FAIL",
    str(VENV_PATH)
)

active_prefix = Path(sys.prefix).resolve()
expected_prefix = VENV_PATH.resolve()

check(
    "Active project venv",
    "PASS" if active_prefix == expected_prefix else "FAIL",
    str(active_prefix)
)

print("Python version:", sys.version.split()[0])
print("Python executable:", sys.executable)


# 2. Environment isolation
section("2. ENVIRONMENT ISOLATION")

config_file = VENV_PATH / "pyvenv.cfg"

if config_file.is_file():
    config = configparser.ConfigParser()
    config.read_string("[venv]\n" + config_file.read_text())

    includes_system = config.getboolean(
        "venv",
        "include-system-site-packages",
        fallback=False
    )

    check(
        "System site packages",
        "FAIL" if includes_system else "PASS",
        f"include-system-site-packages = {str(includes_system).lower()}"
    )
else:
    check("pyvenv.cfg", "FAIL", "Configuration missing")

pythonpath = os.environ.get("PYTHONPATH", "")

check(
    "PYTHONPATH",
    "PASS" if not pythonpath else "FAIL",
    pythonpath if pythonpath else "Not configured"
)


# 3. Project structure
section("3. PROJECT STRUCTURE")

required_directories = [
    "backend",
    "backend/api",
    "backend/agents",
    "backend/analytics",
    "backend/rag",
    "backend/services",
    "frontend",
    "data",
    "scripts",
    "tests"
]

for directory in required_directories:
    exists = (ROOT / directory).is_dir()

    check(
        directory,
        "PASS" if exists else "FAIL",
        "Exists" if exists else "Missing"
    )


# 4. Python package files
section("4. PYTHON PACKAGE FILES")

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
        "Exists" if exists else "Missing"
    )


# 5. Dependencies
section("5. PYTHON DEPENDENCIES")

required_modules = [
    "fastapi",
    "uvicorn",
    "multipart",
    "psycopg",
    "pgvector",
    "sqlglot",
    "google.genai",
    "sentence_transformers",
    "langgraph",
    "langchain_text_splitters",
    "fitz",
    "pandas",
    "numpy",
    "redis",
    "streamlit",
    "plotly",
    "requests",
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
        "Available" if available else "Not installed"
    )


# 6. Configuration files
section("6. CONFIGURATION FILES")

for file in ["requirements.txt", ".env", ".gitignore"]:
    exists = (ROOT / file).is_file()

    check(
        file,
        "PASS" if exists else "FAIL",
        "Exists" if exists else "Missing"
    )


# 7. FastAPI application
section("7. FASTAPI APPLICATION")

main_file = ROOT / "backend" / "main.py"

if main_file.is_file():
    try:
        sys.path.insert(0, str(ROOT))

        from backend.main import app

        check(
            "FastAPI import",
            "PASS",
            f"Application: {app.title}"
        )

        routes = app.openapi()["paths"]

        expected_routes = [
            "/api/chat",
            "/api/analytics/summary",
            "/api/analytics/category",
            "/api/analytics/region",
            "/api/analytics/monthly",
            "/api/analytics/subcategory",
            "/api/analytics/top-products",
            "/api/analytics/worst-products",
            "/api/analytics/anomalies",
            "/api/analytics/insights",
            "/api/analytics/cache-status",
            "/api/upload/pdf",
            "/api/upload/csv",
            "/",
            "/health"
        ]

        missing_routes = [
            route for route in expected_routes
            if route not in routes
        ]

        check(
            "API route registration",
            "PASS" if not missing_routes else "FAIL",
            f"{len(routes)} routes registered"
            if not missing_routes
            else f"Missing routes: {missing_routes}"
        )

    except Exception as error:
        check(
            "FastAPI application",
            "FAIL",
            str(error)
        )

else:
    check(
        "FastAPI application",
        "FAIL",
        "backend/main.py missing"
    )


# 8. Git configuration
section("8. GIT CONFIGURATION")

git_dir = ROOT / ".git"

check(
    "Git repository",
    "PASS" if git_dir.is_dir() else "FAIL",
    "Initialized" if git_dir.is_dir() else "Not initialized"
)


# 9. Automated tests
section("9. AUTOMATED TESTS")

test_files = list((ROOT / "tests").rglob("test_*.py"))

if test_files:
    check(
        "Test files",
        "PASS",
        f"{len(test_files)} test file(s) found"
    )
else:
    check(
        "Test files",
        "PENDING",
        "No automated test files found"
    )


# 10. Verification summary
print("\n" + "=" * 65)
print("                  VERIFICATION SUMMARY")
print("=" * 65)

print(f"PASSED  : {passed}")
print(f"FAILED  : {failed}")
print(f"PENDING : {pending}")

if failed:
    print("RESULT: ISSUES FOUND")
elif pending:
    print("RESULT: ENVIRONMENT CHECKED — TASKS PENDING")
else:
    print("RESULT: ALL CHECKS PASSED")

print("=" * 65)
