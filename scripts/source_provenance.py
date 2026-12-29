import subprocess
from pathlib import Path


def run_git_command(
    project_root: Path,
    *args: str
) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=True,
    )

    return result.stdout.strip()


def verify_source_version(
    project_root: Path,
    expected_commit: str,
    source_paths: list[str],
) -> str:

    actual_commit = run_git_command(
        project_root,
        "rev-parse",
        "HEAD",
    )

    if actual_commit != expected_commit:
        raise ValueError(
            f"Git commit mismatch. "
            f"Expected: {expected_commit}, "
            f"Actual: {actual_commit}"
        )

    changes = run_git_command(
        project_root,
        "status",
        "--porcelain",
        "--",
        *source_paths,
    )

    if changes:
        raise ValueError(
            f"Source dataset has uncommitted changes:\n"
            f"{changes}"
        )

    return actual_commit