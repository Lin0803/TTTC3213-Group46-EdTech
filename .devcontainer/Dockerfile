FROM mcr.microsoft.com/devcontainers/python:1-3.11-bookworm

# The project does not use Yarn. Disable its stale apt entry before installing Docker.
RUN sed -i '\|dl\.yarnpkg\.com/debian|s/^deb /# deb /' /etc/apt/sources.list.d/*.list
