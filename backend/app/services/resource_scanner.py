"""Resource scanner for analyzing local repos and GitHub repos for cost-relevant infrastructure."""

import logging
import os
from pathlib import Path

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# Files that contain cost-relevant infrastructure information
COST_RELEVANT_PATTERNS = [
    # IaC
    "terraform/*.tf",
    "terraform/**/*.tf",
    "infra/*.tf",
    "infra/**/*.tf",
    "*.tf",
    "bicep/*.bicep",
    "bicep/**/*.bicep",
    "pulumi/*.ts",
    "pulumi/*.py",
    # Kubernetes
    "k8s/*.yaml",
    "k8s/*.yml",
    "k8s/**/*.yaml",
    "k8s/**/*.yml",
    "kubernetes/*.yaml",
    "kubernetes/**/*.yaml",
    "helm/**/values.yaml",
    "helm/**/Chart.yaml",
    # Docker / Compose
    "docker-compose*.yml",
    "docker-compose*.yaml",
    "Dockerfile",
    "**/Dockerfile",
    # CI/CD (pipeline costs)
    ".github/workflows/*.yml",
    ".github/workflows/*.yaml",
    "azure-pipelines.yml",
    ".gitlab-ci.yml",
    "Jenkinsfile",
    # Config
    "package.json",
    "requirements.txt",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    # Documentation
    "README.md",
    "docs/architecture*.md",
    "docs/infrastructure*.md",
    "CHANGELOG.md",
    # Monitoring / observability (cost implications)
    "monitoring/**/*.yaml",
    "monitoring/**/*.yml",
    "grafana/**/*.json",
    "prometheus*.yml",
    # Security / networking
    "security/**/*.yaml",
    "security/**/*.yml",
    "kong/*.yaml",
    "kong/*.yml",
    "kong/**/*.yaml",
    "nginx*.conf",
    "traefik*.yaml",
]

# Max file size to read (avoid huge generated files)
MAX_FILE_SIZE = 50_000  # 50KB

# Max total context size to avoid blowing up the AI prompt
MAX_TOTAL_CONTEXT = 150_000  # 150KB


def _match_patterns(file_path: str, patterns: list[str]) -> bool:
    """Check if a file path matches any of the cost-relevant patterns."""
    from fnmatch import fnmatch

    normalized = file_path.replace("\\", "/")
    for pattern in patterns:
        if fnmatch(normalized, pattern):
            return True
    return False


def _should_skip_dir(name: str) -> bool:
    """Skip directories that won't contain useful infrastructure files."""
    return name in {
        "node_modules", ".git", "__pycache__", ".venv", "venv",
        ".next", "dist", "build", "target", ".terraform",
        "vendor", ".cache", "coverage", ".nyc_output",
    }


async def scan_local_path(path: str) -> dict:
    """Scan a local directory for cost-relevant infrastructure files.

    The path is relative to the workspace mount point (/workspace in Docker,
    or WORKSPACE_MOUNT_PATH from config).

    Returns a structured summary with file contents.
    """
    workspace_root = settings.WORKSPACE_MOUNT_PATH
    full_path = os.path.join(workspace_root, path.lstrip("/"))
    full_path = os.path.realpath(full_path)

    # Security: ensure path is within the workspace
    if not full_path.startswith(os.path.realpath(workspace_root)):
        raise ValueError(f"Path must be within the workspace: {workspace_root}")

    if not os.path.isdir(full_path):
        raise FileNotFoundError(f"Directory not found: {path}")

    repo_name = os.path.basename(full_path)
    files_found: list[dict] = []
    total_size = 0

    for root, dirs, filenames in os.walk(full_path):
        # Skip irrelevant directories
        dirs[:] = [d for d in dirs if not _should_skip_dir(d)]

        for filename in filenames:
            abs_path = os.path.join(root, filename)
            rel_path = os.path.relpath(abs_path, full_path)

            if not _match_patterns(rel_path, COST_RELEVANT_PATTERNS):
                continue

            try:
                file_size = os.path.getsize(abs_path)
                if file_size > MAX_FILE_SIZE:
                    files_found.append({
                        "path": rel_path,
                        "size": file_size,
                        "content": f"[File too large: {file_size:,} bytes, skipped]",
                        "truncated": True,
                    })
                    continue

                if total_size + file_size > MAX_TOTAL_CONTEXT:
                    files_found.append({
                        "path": rel_path,
                        "size": file_size,
                        "content": "[Context limit reached, remaining files skipped]",
                        "truncated": True,
                    })
                    break

                with open(abs_path, "r", errors="replace") as f:
                    content = f.read()

                files_found.append({
                    "path": rel_path,
                    "size": file_size,
                    "content": content,
                    "truncated": False,
                })
                total_size += file_size

            except (OSError, UnicodeDecodeError) as e:
                logger.warning("Could not read %s: %s", abs_path, e)
                continue

        if total_size >= MAX_TOTAL_CONTEXT:
            break

    # Also get directory tree (top 2 levels)
    tree_lines = _get_tree(full_path, max_depth=2)

    return {
        "source": "local",
        "name": repo_name,
        "path": path,
        "tree": "\n".join(tree_lines),
        "files": files_found,
        "total_files": len(files_found),
        "total_size": total_size,
    }


async def scan_github_repo(repo_url: str) -> dict:
    """Scan a GitHub repository for cost-relevant infrastructure files.

    Accepts URLs like:
    - https://github.com/org/repo
    - github.com/org/repo
    - org/repo

    Uses the GitHub API (unauthenticated for public repos, or with
    GITHUB_TOKEN env var for private repos).
    """
    # Parse the repo identifier
    owner, repo = _parse_github_url(repo_url)
    api_base = "https://api.github.com"

    headers = {"Accept": "application/vnd.github.v3+json"}
    token = os.environ.get("GITHUB_TOKEN", "")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        # Get the repo tree (recursive)
        tree_resp = await client.get(
            f"{api_base}/repos/{owner}/{repo}/git/trees/HEAD?recursive=1"
        )
        if tree_resp.status_code == 404:
            raise FileNotFoundError(f"Repository not found: {owner}/{repo}")
        tree_resp.raise_for_status()
        tree_data = tree_resp.json()

        # Filter for cost-relevant files
        relevant_files = []
        for item in tree_data.get("tree", []):
            if item["type"] != "blob":
                continue
            if _match_patterns(item["path"], COST_RELEVANT_PATTERNS):
                relevant_files.append(item)

        # Fetch file contents
        files_found: list[dict] = []
        total_size = 0

        for item in relevant_files:
            if total_size >= MAX_TOTAL_CONTEXT:
                files_found.append({
                    "path": item["path"],
                    "size": item.get("size", 0),
                    "content": "[Context limit reached, remaining files skipped]",
                    "truncated": True,
                })
                break

            file_size = item.get("size", 0)
            if file_size > MAX_FILE_SIZE:
                files_found.append({
                    "path": item["path"],
                    "size": file_size,
                    "content": f"[File too large: {file_size:,} bytes, skipped]",
                    "truncated": True,
                })
                continue

            try:
                content_resp = await client.get(
                    f"{api_base}/repos/{owner}/{repo}/contents/{item['path']}"
                )
                content_resp.raise_for_status()
                content_data = content_resp.json()

                if content_data.get("encoding") == "base64":
                    import base64
                    content = base64.b64decode(content_data["content"]).decode(
                        "utf-8", errors="replace"
                    )
                else:
                    content = content_data.get("content", "")

                files_found.append({
                    "path": item["path"],
                    "size": file_size,
                    "content": content,
                    "truncated": False,
                })
                total_size += len(content)

            except Exception as e:
                logger.warning("Could not fetch %s: %s", item["path"], e)
                files_found.append({
                    "path": item["path"],
                    "size": file_size,
                    "content": f"[Error fetching: {e}]",
                    "truncated": True,
                })

        # Build tree from the full tree data
        tree_lines = [f"{owner}/{repo}/"]
        for item in tree_data.get("tree", [])[:200]:  # cap at 200 entries
            depth = item["path"].count("/")
            if depth <= 2:
                prefix = "  " * depth + ("" if item["type"] == "tree" else "")
                suffix = "/" if item["type"] == "tree" else ""
                name = item["path"].split("/")[-1]
                tree_lines.append(f"{'  ' * depth}{name}{suffix}")

        return {
            "source": "github",
            "name": f"{owner}/{repo}",
            "path": repo_url,
            "tree": "\n".join(tree_lines[:100]),
            "files": files_found,
            "total_files": len(files_found),
            "total_size": total_size,
        }


def format_resource_context(scan_result: dict) -> str:
    """Format a scan result into a context block for the AI prompt."""
    lines = [
        f"[RESOURCE: {scan_result['name']}]",
        f"Source: {scan_result['source']}",
        f"Infrastructure files found: {scan_result['total_files']}",
        "",
        "Directory structure:",
        scan_result["tree"],
        "",
    ]

    for f in scan_result["files"]:
        lines.append(f"--- {f['path']} ({f['size']:,} bytes) ---")
        lines.append(f["content"])
        lines.append("")

    lines.append(f"[END RESOURCE: {scan_result['name']}]")
    return "\n".join(lines)


def _parse_github_url(url: str) -> tuple[str, str]:
    """Parse a GitHub URL or owner/repo string into (owner, repo)."""
    url = url.strip().rstrip("/")

    # Strip .git suffix
    if url.endswith(".git"):
        url = url[:-4]

    # Handle full URLs
    for prefix in ["https://github.com/", "http://github.com/", "github.com/"]:
        if url.startswith(prefix):
            url = url[len(prefix):]
            break

    parts = url.split("/")
    if len(parts) >= 2:
        return parts[0], parts[1]

    raise ValueError(f"Could not parse GitHub repo from: {url}")


def _get_tree(path: str, max_depth: int = 2, prefix: str = "") -> list[str]:
    """Get a directory tree listing."""
    lines = []
    if not prefix:
        lines.append(os.path.basename(path) + "/")

    try:
        entries = sorted(os.listdir(path))
    except OSError:
        return lines

    dirs = [e for e in entries if os.path.isdir(os.path.join(path, e)) and not _should_skip_dir(e)]
    files = [e for e in entries if os.path.isfile(os.path.join(path, e))]

    all_entries = [(d, True) for d in dirs] + [(f, False) for f in files]

    for i, (name, is_dir) in enumerate(all_entries[:50]):  # cap listing
        connector = "  "
        lines.append(f"{prefix}{connector}{name}{'/' if is_dir else ''}")
        if is_dir and max_depth > 1:
            sub_lines = _get_tree(
                os.path.join(path, name),
                max_depth=max_depth - 1,
                prefix=prefix + "  ",
            )
            lines.extend(sub_lines)

    return lines
