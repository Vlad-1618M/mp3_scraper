# ______ YouTube Audio Downloader + .mp3 organizer: ______ 
# OS Arch - Alpine Linux:
# Single image with data baked in - for testing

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

# ___ copy everything to an image:
COPY . /test/

# ___ Install yt-dlp
# RUN pip install --no-cache-dir yt-dlp
RUN pip install --no-cache-dir -r build/requirements.txt

# ___ Set bash as default shell
SHELL ["/bin/bash", "-c"]

# ___ Default command: bash shell
CMD ["/bin/bash"]

# ___ Labels
LABEL maintainer="YouTube MP3 Project"
LABEL description="Container for downloading YouTube audio and organizing MP3 files - Alpine Linux"
LABEL version="1.1-alpine-standalone"