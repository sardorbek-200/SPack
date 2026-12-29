from pathlib import Path

__version__ = "1.0.0"


def setup(base_dir: str | Path = ".") -> None:
    """Create the initial spack project structure."""
    root = Path(base_dir)

    page_dir = root / "Page"
    components_dir = root / "Companents"
    api_dir = root / "api"

    page_dir.mkdir(parents=True, exist_ok=True)
    components_dir.mkdir(parents=True, exist_ok=True)
    api_dir.mkdir(parents=True, exist_ok=True)

    index_file = page_dir / "index.py"
    if not index_file.exists():
        index_file.write_text("", encoding="utf-8")

    api_init = api_dir / "__init__.py"
    if not api_init.exists():
        api_init.write_text("", encoding="utf-8")
