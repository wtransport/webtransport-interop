# Changelog

All notable changes to WebTransport Interop will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned for future release

No planned changes for the next release yet.

## [0.6.1] - 2026-12-31

### Changed

- **Core Dependencies**: Bumped the `pywebtransport` requirement to `>=0.25.0,<1.0.0` to maintain upstream interface compatibility and execution baseline alignment.
- **Endpoint Registry**: Migrated the `pywebtransport` client endpoint to the v0.25.0 interface to maintain scenario parity with upstream conformance tests.
- **Contract-Driven Architecture**: Renamed the `config` module to `configuration`, its `*Config` classes to `*Configuration`, and the `ProtocolCapabilities` stream fields to `bidirectional_stream` and `unidirectional_stream`.
- **CI Infrastructure**: Restricted the `id-token` and `pages` write permissions to the `deploy` job.

### Fixed

- **Endpoint Registry**: Verified the `SUS` session error code for unexpected baton values in the `pywebtransport` client endpoint.
- **Issue Forms**: Moved the forms to `.github/ISSUE_TEMPLATE`, where GitHub reads them.

## [0.6.0] - 2026-12-16

### Changed

- **Core Dependencies**: Bumped the `pywebtransport` requirement to `>=0.24.0,<1.0.0` to maintain upstream interface compatibility and execution baseline alignment.
- **Endpoint Registry**: Migrated the `pywebtransport` client endpoint to the v0.24.0 interface to maintain scenario parity with upstream conformance tests.

## [0.5.1] - 2026-11-28

### Changed

- **Core Dependencies**: Bumped the `pywebtransport` requirement to `>=0.23.0,<1.0.0` to maintain upstream interface compatibility and execution baseline alignment.
- **Endpoint Registry**: Migrated the `pywebtransport` client endpoint to the v0.23.0 interface to maintain scenario parity with upstream conformance tests.

## [0.5.0] - 2026-11-08

### Changed

- **Core Dependencies**: Bumped the `pywebtransport` requirement to `>=0.22.0,<1.0.0` to maintain upstream interface compatibility and execution baseline alignment.
- **Endpoint Registry**: Updated the target protocol conformance baseline from Draft-16 to Draft-17.
- **Contract-Driven Architecture**: Renamed the `ProtocolCapabilities` stream fields to `stream_bidi` and `stream_uni`, and removed the unused `ExecutionResult.details` field.
- **Engineering Standards**: Aligned identifier naming, logging, and call conventions with `pywebtransport`.

### Fixed

- **Runtime Engine**: Reported endpoint versions resolved after startup for scenarios that fail during execution.

## [0.4.1] - 2026-10-23

### Changed

- **Core Dependencies**: Bumped the `pywebtransport` requirement to `>=0.21.0,<1.0.0` to maintain upstream interface compatibility and execution baseline alignment.
- **Endpoint Registry**: Migrated the `pywebtransport` client endpoint to the v0.21.0 interface to maintain scenario parity with upstream conformance tests.

## [0.4.0] - 2026-07-14

### Changed

- **Core Dependencies**: Bumped the `pywebtransport` requirement to `>=0.20.0,<1.0.0` to maintain upstream interface compatibility and execution baseline alignment.
- **Endpoint Registry**: Updated the target protocol conformance baseline from Draft-15 to Draft-16.
- **CI Infrastructure**: Migrated runner images to `ubuntu-26.04` across all pipeline stages.

## [0.3.1] - 2026-06-17

### Changed

- **Endpoint Registry**: Integrated synchronous container image fetching into the server initialization sequence to enforce remote baseline synchronization.
- **CI Infrastructure**: Transitioned pipeline orchestration to Directed Acyclic Graph (DAG) scheduling, localized environment variables to explicit job scopes, and terminated implicit artifact propagation.

## [0.3.0] - 2026-05-28

### Changed

- **Execution Environment**: Elevated the minimum Python runtime constraint from `>=3.12` to `>=3.14` across all project manifests and static analysis toolchains.
- **Core Dependencies**: Bumped the `pywebtransport` protocol engine requirement to `>=0.18.0,<1.0.0` to maintain upstream interface compatibility and execution baseline alignment.
- **CI Infrastructure**: Synchronized runner images with the `3.14` baseline, enforced non-interactive system provisioning to prevent deadlocks, and implemented job-scoped pip cache keys to eliminate race conditions during concurrent matrix execution.

## [0.2.1] - 2026-05-13

### Changed

- **Automated Provisioning**: Enforced deterministic Firefox binary resolution by symlinking the SeleniumManager download to the virtual environment execution path.
- **Endpoint Registry**: Explicitly bound the Firefox client driver to the provisioned virtual environment binary to prevent arbitrary host system resolution.

## [0.2.0] - 2026-05-12

### Added

- **Endpoint Registry**: Integrated Mozilla Firefox as a client endpoint, utilizing Selenium WebDriver to execute against stable browser binaries.
- **Automated Provisioning**: Added the `selenium` package to project dependencies to support dynamic environment provisioning for WebDriver-based endpoints.

### Changed

- **Endpoint Registry**: Refactored Chrome and Edge execution handlers to catch JavaScript promise rejections natively, enabling direct propagation of protocol-level exceptions.
- **Visualization Layer**: Integrated Firefox identity mappings into the frontend registry and condensed vertical spacing metrics to maintain optimal information density.

## [0.1.1] - 2026-05-10

### Changed

- **CI Infrastructure**: Shifted automated matrix execution schedules to off-peak hours to mitigate upstream resource contention.
- **Visualization Layer**: Decoupled harness version metadata into an isolated DOM element and enforced structural width constraints to optimize high-resolution layout.
- **Visualization Layer**: Condensed footer navigation nomenclature and normalized network exception status strings to strict lowercase.

## [0.1.0] - 2026-05-04

This is the initial release of WebTransport Interop. It establishes a deterministic execution framework for validating protocol conformance across WebTransport implementations. The system employs a contract-driven registry architecture to orchestrate star-topology interoperability tests against controlled baselines.

### Added

- **Contract-Driven Architecture**: Introduced `BaseEndpoint` and `BaseScenario` abstractions utilizing `HarnessCapabilities` and `ProtocolCapabilities` for strict capability negotiation and execution isolation.
- **Execution Orchestrator**: Implemented `MatrixRunner` to enforce star-topology execution against baseline implementations (`pywebtransport` for clients, `wtransport_interop_service` for servers).
- **Runtime Engine**: Implemented `TestRuntime` for deterministic orchestration of endpoint lifecycles, incorporating automated startup delays and two-phase teardown mechanisms.
- **Endpoint Registry**:
  - Integrated browser-based client endpoints (Google Chrome, Microsoft Edge) via Playwright.
  - Integrated native library endpoints (`pywebtransport` client and server).
  - Added a remote endpoint proxy (`wtransport_interop_service`) for fetching status from the public interoperability service.
- **Scenario Registry**: Established the initial conformance matrix comprising `echo` (bidirectional stream and datagram reflection) and `devious_baton` (complex protocol state machine validation).
- **Semantic Reporting**: Implemented a reporting layer that serializes execution outcomes into a versioned, timestamped `matrix_result.json` artifact.
- **Visualization Layer**: Introduced an HTML/JS/CSS frontend to parse and render `matrix_result.json` into an interactive interoperability status matrix.
- **Automated Provisioning**: Added the `provision.py` utility for dynamic resolution and installation of stable browser binaries based on the active registry.
- **CI/CD Infrastructure**:
  - Configured GitHub Actions for automated matrix execution and deployment of the visualization layer to GitHub Pages.
  - Configured GitLab CI for multi-stage static analysis (linting, typing) and repository synchronization.
- **Engineering Standards**: Established full compliance with Python 3.12+ strict typing, Conventional Commits, and Developer Certificate of Origin (DCO) requirements.

[Unreleased]: https://github.com/wtransport/webtransport-interop/compare/v0.6.1...HEAD
[0.6.1]: https://github.com/wtransport/webtransport-interop/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/wtransport/webtransport-interop/compare/v0.5.1...v0.6.0
[0.5.1]: https://github.com/wtransport/webtransport-interop/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/wtransport/webtransport-interop/compare/v0.4.1...v0.5.0
[0.4.1]: https://github.com/wtransport/webtransport-interop/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/wtransport/webtransport-interop/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/wtransport/webtransport-interop/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/wtransport/webtransport-interop/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/wtransport/webtransport-interop/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/wtransport/webtransport-interop/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/wtransport/webtransport-interop/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/wtransport/webtransport-interop/releases/tag/v0.1.0
