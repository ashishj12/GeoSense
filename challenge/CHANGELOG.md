# Changelog

## 3.1.2

- Removed generated scanner reports and local test caches from the release.
- Added upload-oriented packaging guidance and release integrity checks.

## 3.1.1

- Updated vulnerable Python dependencies.
- Pinned the Python base image by digest.
- Added explicit UTF-8 input handling.
- Removed generated scanner reports from the starter pack.

## 3.1.0

- Replaced dynamic urllib calls with fixed-host requests calls.
- Added non-root Docker runtime.
- Removed scan-report paths from the pack and removed `.semgrepignore`.
- Replaced bare test asserts with explicit failures.
- Added standardized OpenGrep and Trivy commands.
