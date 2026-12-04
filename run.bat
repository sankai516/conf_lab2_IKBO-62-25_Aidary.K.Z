@echo off
set REPO=http://dl-cdn.alpinelinux.org/alpine/v3.20/main/x86_64/

if "%1"=="" (
    set PKG=curl
) else (
    set PKG=%1
)

set OUT=%PKG%.svg

echo Package: %PKG%
python -m src.cli --package %PKG% --repo %REPO% --output %OUT%