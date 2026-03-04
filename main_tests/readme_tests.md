# Tests:

## Structure:

```
main_tests/
├── readme_tests.md                 # This file
├── run_tests.sh                    # Interactive runner (pytest / shell / both)
├── output_test_results/            # Pytest metadata (gitignored): cache, .coverage, htmlcov, report.html, .benchmarks
├── pytest/                         # Python unit tests (pytest)
│   ├── conftest.py                 # Path setup, mp3_test_dirs fixture
│   ├── mp3_dirs.config             # Dirs with .mp3 to test (one per line)
│   ├── test_config.py              # Pipeline Config tests
│   ├── test_classifier.py          # MP3Classifier filename tests
│   ├── test_network.py             # Connectivity, speed, redirects, proxy
│   ├── test_mp3_dirs.py            # Existing .mp3 dirs (youtube_audio_downloads, etc.)
│   ├── test_pipeline_mocked.py     # Pipeline stages with mocked yt-dlp/ffmpeg (no real downloads)
│   └── mp3_dirs.config             # Dirs to test (one per line)
└── shell/                          # Shell script tests
    ├── run_shell_tests.sh          # Script existence, deps, usage, curl URLs
    └── curl_urls.config            # YouTube URLs to curl-test (one per line, editable)

pytest.ini              # Pytest config, cache_dir --> main_tests/output_test_results/
pyproject.toml          # [tool.coverage.run] data_file --> main_tests/output_test_results/
```

---

## Run Tests:

### Interactive (recommended)

```bash
❯ ./main_tests/run_tests.sh

=== Test Runner ===
  [1] Pytest only
  [2] Shell tests only
  [3] Both (pytest + shell)
  [0] Cancel

Choice [0-3]:

```

Menu:
- **[1]** Pytest only --> [s] simple, [c] coverage, [n] skip network (offline)
- **[2]** Shell tests only
- **[3]** Both --> pytest mode, then shell

**Reports in main_tests/output_test_results/:** `report.html` (test results), `htmlcov/` (coverage, choice [c] only)

### Non-interactive

```bash
./main_tests/run_tests.sh 1 s    # Pytest simple
./main_tests/run_tests.sh 1 c    # Pytest with coverage
./main_tests/run_tests.sh 1 n    # Pytest, skip network tests (offline)
./main_tests/run_tests.sh 2      # Shell only
./main_tests/run_tests.sh 3 c    # Both, pytest with coverage
```

### Direct commands (project root)

```bash
pytest --html=main_tests/output_test_results/report.html --self-contained-html
pytest --cov=pysrc --cov-report=term-missing --cov-report=html:main_tests/output_test_results/htmlcov --html=main_tests/output_test_results/report.html --self-contained-html
./main_tests/shell/run_shell_tests.sh
```

### Containerized (build/test.Dockerfile)

Use the test image for reproducible runs (CI, no local Python):

```bash
# ___ Build test image
docker build -t mp3-scraper-test:latest -f build/test.Dockerfile .

# ___ Run pytest
docker run --rm mp3-scraper-test:latest pytest

# ___ Run pytest with coverage
docker run --rm mp3-scraper-test:latest pytest --cov=pysrc --cov-report=term-missing

# ___ Run shell tests
docker run --rm mp3-scraper-test:latest bash main_tests/shell/run_shell_tests.sh

# ___ Run all tests
docker run --rm mp3-scraper-test:latest bash -c "pytest --cov=pysrc --cov-report=term-missing && main_tests/shell/run_shell_tests.sh"
```

### Config

- **pytest.ini** — testpaths, cache_dir, markers (network)
- **pyproject.toml** — `[tool.coverage.run]`, `[tool.mp3_scraper.test]` mp3_dirs
- **main_tests/pytest/mp3_dirs.config** — dirs with .mp3 to test (overrides pyproject)
- **main_tests/output_test_results/** — all pytest metadata (gitignored). conftest removes redundant `last_report.html` from root (SeleniumBase creates it) and moves `.benchmarks` here.

---

## Reports

| Report | Path | When |
|--------|------|------|
| **pytest-html** (test results) | `main_tests/output_test_results/report.html` | Always (choice s or c) |
| **Coverage** (code coverage) | `main_tests/output_test_results/htmlcov/index.html` | Choice [c] only |
| **Terminal** | `--cov-report=term-missing` | Choice [c] only |

**Config:** `pyproject.toml` `[tool.coverage.run]` data_file --> `main_tests/output_test_results/.coverage`

---

## What Each Test Covers

| Test | Scope |
|------|-------|
| **test_config.py** | Config defaults, worker counts, pipeline_enabled |
| **test_classifier.py** | Filename normalize/validate, path separators, extension |
| **test_network.py** | Internet connectivity, download speed (human format), redirects, proxy headers |
| **test_mp3_dirs.py** | Scan configured dirs for .mp3, validate filenames with classifier |
| **test_pipeline_mocked.py** | OutputHelper, MetadataFetcher (mocked yt-dlp), AudioConverter logic, DownloadPipeline init |
| **run_shell_tests.sh** | Script existence, get_youtube_audio usage, yt-dlp/ffmpeg, curl URLs |

### MP3 Dir Tests (test_mp3_dirs.py)

Config dirs in **main_tests/pytest/mp3_dirs.config** (one path per line) or **pyproject.toml** `[tool.mp3_scraper.test] mp3_dirs`, or env **MP3_TEST_DIRS=dir1,dir2**. Default: `youtube_audio_downloads`. Tests skip if dirs missing or empty.

### Network Tests (test_network.py)

- **Connectivity:** Reach httpbin.org, report latency (ms)
- **Download speed:** Download 10 KB, report speed in KB/s or MB/s
- **Redirects:** Report redirect chain; fail if redirected to unexpected domain
- **Proxy/VPN:** Report proxy-related headers (X-Forwarded-For, Via, etc.)

Skip when offline: `pytest -m "not network"` or run_tests.sh choice **[n]**

### Pipeline Mocked Tests (test_pipeline_mocked.py)

No real yt-dlp, ffmpeg, or mutagen calls. <br>
Uses `unittest.mock.patch` to mock external deps:

- **OutputHelper** — info/error/success output
- **MetadataFetcher** — `_fetch_metadata` with mocked `yt_dlp.YoutubeDL.extract_info`
- **AudioConverter** — `_sanitize_filename`, `_calculate_timeout` (pure logic)
- **DownloadPipeline** — init and counters

Runs fully offline: <br>
no network required.

### Curl URL Tests (run_shell_tests.sh)

Curls each YouTube URL from **main_tests/shell/curl_urls.config** (one per line). Edit the config to add/change URLs. Reports:

- Pass/fail per URL (curl -sI, 15s timeout)
- Total count of URLs tested
- List of which URLs were tested

Default: `https://www.youtube.com/@Vlad-1618.M/playlists`. Requires network:

---

## Adding Tests

- **Pytest:** Add `test_*.py` under `main_tests/pytest/`.
- **MP3 dirs:** Edit `main_tests/pytest/mp3_dirs.config` to add dirs with .mp3 files.
- **Shell:** Extend `main_tests/shell/run_shell_tests.sh` with new `test_*` functions.
- **Curl URLs:** Edit `main_tests/shell/curl_urls.config` to add YouTube URLs to curl-test.
