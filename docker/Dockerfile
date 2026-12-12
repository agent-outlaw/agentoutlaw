# The image S4 runs the outlaws in (D-26). Ubuntu 24.04, pinned by digest,
# with only Python 3 added: the outlaws and the harness's code are not copied
# in; S4 bind-mounts the repository read-only at its own path.
#
#   docker build -t agentoutlaw-outlaw:0.1 docker/
FROM ubuntu@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3 \
 && rm -rf /var/lib/apt/lists/*
