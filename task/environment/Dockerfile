FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        git \
        python3 \
        patch \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
COPY repo/ /workspace/

RUN make \
    && git init -q \
    && git add -A \
    && git -c user.email=task@example.invalid -c user.name=task commit -qm "SQLite 3.51.0 amalgamation"
