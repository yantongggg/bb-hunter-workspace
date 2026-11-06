FROM debian:bookworm-slim

ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends binutils checksec file gdb libimage-exiftool-perl python3-pwntools \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 10001 solver
USER solver
WORKDIR /work

CMD ["python3", "-c", "import pwn; print(pwn.__file__)"]
