# ______ YouTube Audio Downloader + .mp3 organizer: ______ 
# OS Arch - Alpine Linux:

FROM python:3.11-alpine

# ___ set locale | Unicode support:
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8
ENV LANGUAGE=C.UTF-8
ENV PYTHONUNBUFFERED=1

# ___ set working directory:
WORKDIR /workspace

# ___ install system dependencies | apk package manager:
RUN apk add --no-cache \
    bash \
    ffmpeg \
    curl \
    tree \
    vim \
    tzdata \
    git

# ___ Copy requirements first for better layer caching:
COPY build/requirements.txt /tmp/requirements.txt

# ___ Install Python dependencies:
RUN pip install --no-cache-dir -r /tmp/requirements.txt && \
    rm /tmp/requirements.txt

# ___ Copy project files into image:
COPY pysrc/ /workspace/pysrc/
COPY shell_scripts/ /workspace/shell_scripts/
COPY docs/ /workspace/docs/
COPY README.md /workspace/

# ___ Create directories for outputs:
RUN mkdir -p /workspace/youtube_audio_downloads \
             /workspace/download_logs \
             /workspace/temp_downloads \
             /workspace/failed_downloads

# ___ Set bash as default shell:
SHELL ["/bin/bash", "-c"]

# ___ Default command: bash shell:
CMD ["/bin/bash"]

# ___ Labels:
LABEL maintainer="YouTube mp3 scraper"
LABEL description="Container for downloading YouTube audio and organizing MP3 files - Alpine Linux"
LABEL version="2.0-alpine-optimized"

# ___ Usage:
# Build:   docker build -t youtube-mp3-scraper:latest -f build/Dockerfile .
# Run:     docker-compose up -d
# Enter:   docker exec -it youtube_mp3_workspace bash
# Execute: python3 pysrc/optimized/get_mp3_main.py "https://youtube.com/..."
