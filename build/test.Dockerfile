# ______ YouTube Audio Downloader + .mp3 organizer: ______
# OS Arch - Alpine Linux:
# ___ Test image: pytest + shell tests. Alternative to main Dockerfile.

FROM python:3.11-alpine

# ___ set locale | Unicode support:
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8
ENV LANGUAGE=C.UTF-8
ENV PYTHONUNBUFFERED=1

# ___ set working directory:
WORKDIR /test

# ___ install system dependencies | apk package manager:
RUN apk add --no-cache \
    bash \
    ffmpeg \
    curl \
    tree \
    vim \
    tzdata

# ___ copy project:
COPY . /test/

# ___ Install deps + pytest + coverage + pytest-html:
RUN pip install --no-cache-dir -r build/requirements.txt && \
    pip install --no-cache-dir pytest pytest-cov pytest-html

# ___ Make shell test runner executable:
RUN chmod +x main_tests/shell/run_shell_tests.sh

# ___ Set bash as default shell:
SHELL ["/bin/bash", "-c"]

# ___ Default: run all tests with coverage + pytest-html. Override for interactive shell:
CMD ["bash", "-c", "mkdir -p main_tests/output_test_results && pytest --cov=pysrc --cov-report=term-missing --cov-report=html:main_tests/output_test_results/htmlcov --html=main_tests/output_test_results/report.html --self-contained-html && main_tests/shell/run_shell_tests.sh"]

# ___ Labels:
LABEL maintainer="YouTube MP3 Project"
LABEL description="Test container: pytest + shell tests - Alpine Linux"
LABEL version="1.2-alpine-test"

# ___ Usage:
# Build:   docker build -t mp3-scraper-test:latest -f build/test.Dockerfile .
# Run:     docker run --rm mp3-scraper-test:latest
# Pytest:  docker run --rm mp3-scraper-test:latest pytest main_tests/pytest/ -v
# Shell:   docker run --rm mp3-scraper-test:latest bash main_tests/shell/run_shell_tests.sh
# Shell:   docker run -it --rm mp3-scraper-test:latest /bin/bash