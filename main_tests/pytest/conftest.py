# ___ Pytest configuration and fixtures for mp3-scraper tests:

import os
import sys
from pathlib import Path

import pytest

# ___ Add project root to path:
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def _get_mp3_test_dirs() -> list[Path]:
    """___ Resolve mp3 dirs from env, config file, or pyproject."""
    dirs = []
    env_val = os.environ.get("MP3_TEST_DIRS")
    if env_val:
        dirs = [d.strip() for d in env_val.split(",") if d.strip()]
    else:
        # ___ Try main_tests/pytest/mp3_dirs.config (one path per line)
        config_file = Path(__file__).parent / "mp3_dirs.config"
        if config_file.exists():
            with open(config_file, encoding="utf-8") as f:
                dirs = [ln.strip() for ln in f if ln.strip() and not ln.strip().startswith("#")]
        if not dirs:
            # ___ Fallback: pyproject.toml or default
            try:
                import tomllib
            except ImportError:
                try:
                    import tomli as tomllib
                except ImportError:
                    tomllib = None
            if tomllib:
                config_path = PROJECT_ROOT / "pyproject.toml"
                if config_path.exists():
                    with open(config_path, "rb") as f:
                        data = tomllib.load(f)
                    cfg = data.get("tool", {}).get("mp3_scraper", {}).get("test", {})
                    dirs = cfg.get("mp3_dirs", ["youtube_audio_downloads"])
            else:
                dirs = ["youtube_audio_downloads"]
    return [PROJECT_ROOT / d if not Path(d).is_absolute() else Path(d) for d in dirs]


OUTPUT_DIR = PROJECT_ROOT / "main_tests" / "output_test_results"


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    """___ Ensure pytest-html writes to output_test_results (not root)."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if config.pluginmanager.getplugin("html"):
        path = getattr(config.option, "htmlpath", None)
        if not path or str(path) in ("report.html", "last_report.html"):
            config.option.htmlpath = str(OUTPUT_DIR / "report.html")


def pytest_sessionfinish(session, exitstatus):
    """___ Remove redundant last_report.html from root; move .benchmarks to output_test_results."""
    # ___ last_report.html: SeleniumBase copies report to cwd; we already have report.html in output_test_results
    last_report = PROJECT_ROOT / "last_report.html"
    if last_report.exists():
        last_report.unlink(missing_ok=True)
    # ___ report.html in root (fallback if pytest-html wrote there)
    src_report = PROJECT_ROOT / "report.html"
    if src_report.exists():
        dst = OUTPUT_DIR / "report.html"
        try:
            src_report.replace(dst)
        except OSError:
            dst.write_text(src_report.read_text(encoding="utf-8", errors="replace"))
            src_report.unlink(missing_ok=True)
    # ___ .benchmarks (pytest-benchmark)
    src_bench = PROJECT_ROOT / ".benchmarks"
    if src_bench.exists() and src_bench.is_dir():
        dst_bench = OUTPUT_DIR / ".benchmarks"
        import shutil
        if dst_bench.exists():
            for item in src_bench.iterdir():
                shutil.move(str(item), str(dst_bench / item.name))
            src_bench.rmdir()
        else:
            shutil.move(str(src_bench), str(dst_bench))


@pytest.fixture(scope="session")
def mp3_test_dirs():
    """___ Dirs containing .mp3 files to test. Config: pyproject.toml [tool.mp3_scraper.test] or env MP3_TEST_DIRS."""
    return _get_mp3_test_dirs()
