# openDAQ-CI

This repository contains reusable GitHub Actions CI workflows for openDAQ-based module projects.

## Table of Contents

- [Unified Reusable Workflow](#unified-reusable-workflow)
  - [Inputs](#inputs)
  - [Outputs](#outputs)
  - [Overview](#overview)
    - [Job Naming](#job-naming)
      - [Platform Naming](#platform-naming)
    - [Pipeline Configuration](#pipeline-configuration)
    - [Job Execution](#job-execution)
  - [Usage](#usage)
    - [Basic](#basic)
    - [Upstream Ref](#upstream-ref)
    - [Another Repository or Commit](#another-repository-or-commit)
    - [Include Jobs](#include-jobs)
    - [Exclude Jobs](#exclude-jobs)
    - [Exclude Tests](#exclude-tests)
    - [Additional Packages](#additional-packages)
    - [Post-Package Command](#post-package-command)
    - [Python Version](#python-version)
    - [Build Stagings and Installers](#build-stagings-and-installers)
    - [Consume Stagings](#consume-stagings)
    - [Rename Artifacts](#rename-artifacts)
    - [Job Timeout](#job-timeout)
- [Stage Workflow](#stage-workflow)
  - [Inputs](#inputs-1)
  - [Overview](#overview-1)
    - [Pipeline](#pipeline)
    - [Staging Structure](#staging-structure)
    - [Tags and Identity](#tags-and-identity)
- [License](#license)

## Unified Reusable Workflow

[![Test Reusable CI](https://github.com/openDAQ/openDAQ-CI/actions/workflows/test-reusable.yml/badge.svg)](https://github.com/openDAQ/openDAQ-CI/actions/workflows/test-reusable.yml)

The unified `reusable.yml` workflow is designed to provide a centralized approach to CI management and compatibility testing of openDAQ-based projects against upstream SDK. It dynamically configures CI pipelines from caller inputs — handling toolchain selection and environment setup — and orchestrates jobs across target platforms, architectures, and compilers.

### Inputs

```yaml
- uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
  with:
    # Override openDAQ SDK git reference.
    # Format: tag, branch, or SHA
    # Optional: '' - empty string, resolved by the caller
    opendaq-ref: ''

    # The repository to check out and build.
    # Format: owner/name
    # Optional: '' - empty string, the run's own repository
    # Example: 'openDAQ/OpcUaModules'
    repository: ''

    # The commit, branch or tag of that repository to build.
    # Format: tag, branch, or SHA
    # Optional: '' - empty string, the run's own commit
    # Example: '5cfded5f006a11131743901e3befa276d6efe14b'
    ref: ''

    # Include matrix jobs by name.
    # Format: JSON array of strings
    # Pattern: wildcard
    # Optional: ["*"] default, all jobs included
    # Example: '["ubuntu-*", "macos-*"]'
    include-jobs: ''

    # Exclude matrix jobs by name (applied after include-jobs).
    # Format: JSON array of strings
    # Pattern: wildcard
    # Optional: [] empty, no jobs excluded
    # Example: '["*-debug", "macos-*"]'
    exclude-jobs: ''

    # Install additional packages per job.
    # Format: JSON array of objects
    # Fields:
    #   match-jobs     — job names list (optional: ["*"] default)
    #   apt-install    — apt packages (optional, collect)
    #   pip-install    — pip packages (optional, collect)
    #   brew-install   — brew packages (optional, collect)
    #   choco-install  — choco packages (optional, collect)
    #   winget-install     — winget packages (optional, collect)
    #   vcpkg-install      — vcpkg packages (optional, collect; triplet from the job OS and arch,
    #                        installed/<triplet>/bin goes on PATH, built archives cached between runs)
    #   use-python-version — specific Python version (optional, last match wins)
    #                        e.g. "3.12"; pip install uses this interpreter
    #   run                — run after packages setup (optional, last match wins)
    #   artifacts          — dependency stagings to consume (optional, collect)
    #                        each entry {name, dir}: name is a download-artifact glob,
    #                        dir is the extract target of the artifacts it matches only;
    #                        downloaded and extracted before configure so the build
    #                        resolves them via find_package
    #                        (point CMAKE_PREFIX_PATH at dir via cmake-presets)
    # Optional: [] empty, no extra packages
    # Example: >
    #   [
    #     {
    #       "match-jobs": ["ubuntu-*"],
    #       "apt-install": ["libpcap-dev", "mosquitto"],
    #       "run": "mosquitto -d"
    #     },
    #     {
    #       "match-jobs": ["windows-*"],
    #       "winget-install": ["EclipseFoundation.Mosquitto"]
    #     },
    #     {
    #       "match-jobs": ["macos-*"],
    #       "brew-install": ["mosquitto"],
    #       "run": "$(brew --prefix mosquitto)/sbin/mosquitto -d"
    #     },
    #     {
    #       "match-jobs": ["*"],
    #       "use-python-version": "3.12",
    #       "pip-install": ["numpy"]
    #     }
    #   ]
    packages: ''

    # Map CMake presets to jobs.
    # Format: JSON array of objects
    # Fields:
    #   match-jobs       — job names list (optional: ["*"] default)
    #   configure-preset — configure preset name (mostly required)
    #                      inherited, toolchains and build type are ignored
    #   build-targets    — targets to build instead of all (optional, last match wins)
    #                      list of target names; sets the build preset's `targets`
    #   test-preset      — test preset name (optional)
    #                      if omitted, tests will not run for matched jobs
    #   run-tests-priv   — run ctest with elevated privileges (optional, last match wins)
    #                      useful for tests that bind to privileged ports on macOS
    #   cache-variables  — extra CMake cache variables (optional, dict, merged across matches)
    #                      CMAKE_BUILD_TYPE, CMAKE_C_COMPILER, CMAKE_CXX_COMPILER are reserved
    #   cache-externals  — cache the FetchContent sources between runs (optional, last match wins)
    #                      true caches build/.deps, a path caches that directory instead; FetchContent
    #                      is pointed there, so leave FETCHCONTENT_*_DIR out of cache-variables;
    #                      restored per job without build type, saved under the dependency pins
    # Optional: [] empty, no configuration inherited, no tests run
    # Example: >
    #   [
    #     {
    #       "configure-preset": "module",
    #       "test-preset": "module-test"
    #     },
    #     {
    #       "match-jobs": ["macos-*"],
    #       "run-tests-priv": true
    #     },
    #     {
    #       "match-jobs": ["windows-*"],
    #       "cache-variables": {
    #         "MY_MODULE_ENABLE_FOO": "ON"
    #       }
    #     }
    #   ]
    cmake-presets: ''

    # Generate CPack presets per job (staging tarball and/or native installer).
    # Format: JSON array of objects
    # Fields:
    #   match-jobs     — job names list (optional: ["*"] default)
    #   enable-staging — produce a TGZ staging tarball (optional bool, last match wins)
    #                    uploaded as `staging-<job>`
    #   package        — cpack generator for a native installer (optional, last match wins)
    #                    e.g. "DEB" / "NSIS" / "productbuild"; uploaded as `package-<job>`
    #   variables      — extra CPack variables (optional, dict, merged across matches)
    #                    e.g. component scoping: CPACK_COMPONENTS_ALL, CPACK_*_COMPONENT_INSTALL
    #   package-preset — project packagePreset for the generated base to inherit (optional, last match wins)
    # The package name is set via cmake-presets cache-variables (OPENDAQ_PACKAGE_NAME_OVERRIDE),
    # not here.
    # Optional: [] empty, no packaging
    # Example: >
    #   [
    #     {
    #       "match-jobs": ["*"],
    #       "enable-staging": true,
    #       "variables": {
    #         "CPACK_COMPONENTS_ALL": "core",
    #         "CPACK_ARCHIVE_COMPONENT_INSTALL": "ON"
    #       }
    #     },
    #     {
    #       "match-jobs": ["ubuntu-*"],
    #       "package": "DEB",
    #       "variables": { "CPACK_DEB_COMPONENT_INSTALL": "ON" }
    #     }
    #   ]
    cpack-presets: ''

    # Artifact names pattern, `*` is replaced with original name.
    # Use to avoid conflicts when calling reusable.yml multiple times within the same workflow.
    # Format: string with `*` placeholder
    # Optional: '*' default
    #           '' disables artifact upload
    # Example: 'full-*'
    upload-pattern: ''

    # Override job timeout per platform.
    # Format: JSON array of objects
    # Fields:
    #   match-jobs      — job names list (optional: ["*"] default)
    #   timeout-minutes — job timeout in minutes (required)
    # Optional: [] empty, default 120 minutes
    # Example: >
    #   [
    #     {
    #       "timeout-minutes": 180
    #     },
    #     {
    #       "match-jobs": ["windows-*"],
    #       "timeout-minutes": 240
    #     }
    #   ]
    timeout: ''
```

### Outputs

| Output | Description |
|--------|-------------|
| `matrix` | Generated jobs matrix content, JSON |
| `cmake-user-presets` | Generated CMakeUserPresets.json content |

### Overview

The workflow runs in two stages:

- **Generate** — configures the pipeline: creates the jobs matrix and CMake user presets from caller inputs
- **CI** — uses a matrix strategy to run each job on a dedicated runner within its own environment

#### Job Naming

Every CI job has a unique name that serves as a key — the caller uses it to request additional packages for the environment and to map CMake presets for building and testing the project. Job names follow this pattern:

```txt
<os>-<arch>-<generator>-<compiler>-<build_type>
```

The pattern components and their values are listed in the platform naming table:

##### Platform Naming

| os | arch | generator | compiler | build_type |
|----|------|-----------|----------|------------|
| windows-2022 | x86_64 | msvs | v143 | debug |
| windows-2022 | x86_64 | msvs | v143 | release |
| windows-2022 | x86 | msvs | v143 | release |
| windows-2022 | x86_64 | ninja | clang | release |
| windows-2022 | x86_64 | ninja | intel-cc | release |
| windows-11 | armv8 | msvs | v143 | release |
| windows-2025 | x86_64 | msvs | v142 | release |
| windows-2025 | x86_64 | msvs | v145 | debug |
| windows-2025 | x86 | msvs | v145 | release |
| windows-2025 | x86_64 | ninja | clang-20 | release |
| windows-2025 | x86_64 | ninja | clang-22 | release |
| ubuntu-20.04 | x86 | ninja | gcc-7 | release |
| ubuntu-20.04 | x86_64 | ninja | clang-9 | release |
| ubuntu-20.04 | armv8 | ninja | clang-9 | release |
| ubuntu-22.04 | x86_64 | ninja | gcc | release |
| ubuntu-22.04 | armv8 | ninja | gcc | release |
| ubuntu-24.04 | x86_64 | ninja | gcc-14 | debug |
| ubuntu-24.04 | armv8 | ninja | gcc-14 | debug |
| ubuntu-24.04 | x86_64 | ninja | gcc-14 | release |
| ubuntu-24.04 | x86_64 | ninja | clang-18 | release |
| ubuntu-24.04 | x86_64 | ninja | intel-cc | release |
| ubuntu-26.04 | armv8 | ninja | gcc-15 | debug |
| ubuntu-26.04 | x86_64 | ninja | clang-22 | release |
| manylinux_2_28 | x86_64 | ninja | gcc-14 | release |
| manylinux_2_28 | armv8 | ninja | gcc-14 | release |
| macos-26 | x86_64 | ninja | appleclang-17 | debug |
| macos-26 | x86_64 | ninja | appleclang-17 | release |
| macos-26 | x86_64 | ninja | appleclang-21 | debug |
| macos-26 | x86_64 | ninja | appleclang-21 | release |
| macos-26 | armv8 | ninja | appleclang-21 | debug |
| macos-26 | armv8 | ninja | appleclang-21 | release |
| macos-27 | armv8 | ninja | appleclang-21 | release |

Example: `ubuntu-24.04-x86_64-ninja-gcc-14-release`

This naming approach allows the caller to flexibly configure which jobs to run or to set additional parameters for a specific job or a group of jobs using wildcard patterns. Moreover, using an array of patterns or full names enables targeting multiple jobs with a single argument.

#### Pipeline Configuration

The generate stage takes the full set of matrix jobs and processes them as follows:

**Include filtering.** Each job name is matched against `include-jobs` patterns. If no pattern matches, the job is excluded from the matrix. By default, `include-jobs` is `["*"]` — all jobs are included.

**Exclude filtering.** After include filtering, each job name is matched against `exclude-jobs` patterns. Filters are applied until the first match — if a match is found, the job is excluded from the matrix.

**Package resolution.** The `packages` array is iterated in order. For each entry, the `match-jobs` filter is applied to the job name — if it matches, the corresponding package lists are appended to the packages that will be installed during that job's execution. The `run` command, if specified, is executed after package installation; each subsequent match overrides the previous — last match wins. `vcpkg-install` packages are installed for the job's triplet (OS and architecture, e.g. `x86-windows`), `installed/<triplet>/bin` is added to `PATH`, and the archives vcpkg builds are kept in the actions cache so a later run unpacks e.g. OpenSSL instead of rebuilding it. The `run` value can be a direct command or a path (absolute or relative to the working directory) to a shell script within the project repository. The `use-python-version` field requests a specific Python interpreter for the job (last match wins); the workflow installs it on the runner and uses it for `pip install` commands. For `windows-*-x86-*` jobs, a 32-bit Python build is installed. The `artifacts` field lists dependency stagings to consume — for each entry, every artifact matching the `name` glob is downloaded and extracted into `dir` before the configure step, so the build resolves the staged dependencies via `find_package`; the caller points `CMAKE_PREFIX_PATH` at that directory through `cmake-presets` `cache-variables`.

**Preset mapping.** The `cmake-presets` array is iterated in the same way — each field follows the last-match-wins strategy. If the job name matches the `match-jobs` filter, the configure and test preset names are recorded in the matrix entry to be used as inherited presets in the generated `CMakeUserPresets.json`. If the configure preset is explicitly set to an empty string, the job will run with a default preset containing only the compiler and build type. If no test preset is provided or it is set to an empty string explicitly, tests will not run for that job. When `run-tests-priv` is set to `true`, `ctest` is invoked with elevated privileges (`sudo -E`) — useful for tests that require privileged ports, e.g. on macOS. The `cache-variables` field, if specified, contributes extra CMake cache variables to the generated user preset; values are merged across all matching entries (later matches override earlier ones). The reserved variables `CMAKE_BUILD_TYPE`, `CMAKE_C_COMPILER`, and `CMAKE_CXX_COMPILER` cannot be overridden — they are always set by the generated preset to ensure consistent builds across runners. The `build-targets` field, if specified, restricts the build to the listed targets (last match wins) by setting the generated build preset's `targets`, so a job can build a single target — e.g. one wrapper against an installed core — instead of the whole project. `cache-externals` points FetchContent (`FETCHCONTENT_BASE_DIR` and `FETCHCONTENT_EXTERNALS_DIR`) at `build/.deps`, or at the directory given as its value, and keeps that directory in the actions cache: restored per job (without build type) from the newest entry, saved under a key hashed from the dependency pins, so a pin bump re-fetches only what changed.

**Artifact naming.** GTest results are uploaded as artifacts named `test-results-<job-name>`. If the reusable workflow is called more than once within the same workflow, artifact names will collide and produce an error. To avoid this, pass `upload-pattern` with a `*` placeholder — each call should have its own unique pattern. The `*` is replaced with the original artifact name, e.g. `my-call (*)` renames `test-results-windows-2022-x86_64-msvs-v143-release` into `my-call (test-results-windows-2022-x86_64-msvs-v143-release)`.

**CMake user presets.** Based on the matrix — specifically build type, compiler, and inherited preset names — the generate stage produces a `CMakeUserPresets.json` file with preset names matching job names. These presets are then used in CMake commands for configuration, building, and running tests. *Output directories*, *build types*, *compilers*, and *generators* are set in the generated presets to ensure consistent CMake invocations across the execution environment. Even if these parameters are defined in the parent preset, the generated user preset overrides them.

**Packaging.** The `cpack-presets` array is resolved per job — last-match-wins for `enable-staging`, `package`, and `package-preset`; `variables` are merged across matches. For each job with packaging enabled, the generate stage adds CPack `packagePresets` to `CMakeUserPresets.json`: a hidden base named after the job (carrying the configure preset, build type, `variables`, and any inherited `package-preset`), and up to two leaves inheriting it — `<job>-staging` (`TGZ` → `build/staging`, when `enable-staging`) and `<job>-package` (the `package` generator → `build/package`). The CI job then runs `cpack --preset <job>-staging` / `<job>-package`, uploading the results as `staging-<job>` / `package-<job>`. `variables` carry CPack settings such as component scoping — `CPACK_COMPONENTS_ALL` plus the per-generator `CPACK_*_COMPONENT_INSTALL` flag — so a single project can stage or package one component.

**Intel C/C++ compiler.** For `intel-cc` jobs, the workflow downloads the Intel oneAPI Base Toolkit web installer from the official Intel CDN (`https://registrationcenter-download.intel.com/`) — `.exe` for Windows, `.sh` (self-extracting archive) for Linux — and installs the C/C++ compiler component (`intel.oneapi.win.cpp-dpcpp-common` / `intel.oneapi.lin.dpcpp-cpp-compiler`). The compiler environment is then sourced via `setvars.bat`/`setvars.sh` and propagated to subsequent steps through `GITHUB_ENV` and `GITHUB_PATH`.

#### Job Execution

Each CI matrix job runs the following steps:

```bash
# Checkout the caller project (`repository` at `ref`, if given)
git checkout <project-url>

# Setup cmake (via jwlawson/actions-setup-cmake@v2)
# Setup ninja (via seanmiddleditch/gha-setup-ninja@v6; only for Ninja generator jobs)

# Set the environment variables the job config carries, e.g. DEVELOPER_DIR on macOS
echo "<key>=<value>" >> "$GITHUB_ENV"

# Install packages: ubuntu
sudo apt-get install -y <apt-packages>

# Install packages: macos
brew install <brew-packages>

# Install packages: windows
choco upgrade -y <choco-packages>
winget install --id <winget-package> #; winget install --id <winget-another-package>; <etc>
vcpkg install --triplet <triplet> <vcpkg-packages>  # archives restored from / saved to the actions cache

# Setup Python (if use-python-version is passed via packages input)
# - hosted runners: actions/setup-python@v5
# - ubuntu:20.04 container: apt-get install python<ver>
# - newer Ubuntu containers: add-apt-repository ppa:deadsnakes/ppa + apt-get install python<ver>

# Install packages: all
python<ver> -m pip install <pip-packages>

# Run post-package command (if passed via packages input)
<run-command>

# Write generated CMake user presets
cat > CMakeUserPresets.json <<'EOF'
<generated-presets>
EOF

# Download + extract dependency stagings (if packages.artifacts is set)
# each entry's artifacts into its own dir, e.g. staging-deps/

# Configure (the FetchContent sources are restored before and saved after, if cache-externals via cmake-presets)
cmake --preset <job-name>

# Build
cmake --build --preset <job-name>

# Stage (if enable-staging via cpack-presets) -> staging-<job> artifact
cpack --preset <job-name>-staging

# Package (if package generator via cpack-presets) -> package-<job> artifact
cpack --preset <job-name>-package

# Test (if test preset is passed via cmake-presets input)
# Prefixed with `sudo -E` if run-tests-priv is enabled for the job
ctest --preset <job-name>
```

### Usage

#### Basic

The recommended approach is to create minimal configure and test presets in your module's `CMakePresets.json`:

```json
{
    "version": 4,
    "configurePresets": [
        {
            "name": "module",
            "hidden": true,
            "cacheVariables": {
                "MY_MODULE_ENABLE_TESTS": "ON"
            }
        }
    ],
    "testPresets": [
        {
            "name": "module-test",
            "hidden": true,
            "configurePreset": "module"
        }
    ]
}
```

Then call the workflow without specifying `match-jobs`, implying the presets apply to all configurations:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      cmake-presets: >
        [
          {
            "configure-preset": "module",
            "test-preset": "module-test"
          }
        ]
```

If some tests require elevated privileges (e.g. binding to privileged ports on macOS), enable `run-tests-priv` for matching jobs:

```yaml
      cmake-presets: >
        [
          {
            "configure-preset": "module",
            "test-preset": "module-test"
          },
          {
            "match-jobs": ["macos-*"],
            "run-tests-priv": true
          }
        ]
```

In this example, all jobs run tests normally, while macOS jobs run `ctest` with `sudo -E`.

#### Upstream Ref

To build against a specific openDAQ SDK git ref:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      opendaq-ref: 'main'
      cmake-presets: >
        [
          {
            "configure-preset": "module",
            "test-preset": "module-test"
          }
        ]
```

#### Another Repository or Commit

To build a commit other than the run's own, or another repository, give `ref` and `repository`:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      repository: 'openDAQ/my-module'
      ref: '5cfded5f006a11131743901e3befa276d6efe14b'
      cmake-presets: >
        [
          {
            "configure-preset": "module"
          }
        ]
```

#### Include Jobs

To run only Ubuntu jobs:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      include-jobs: '["ubuntu-*"]'
      cmake-presets: >
        [
          {
            "configure-preset": "module",
            "test-preset": "module-test"
          }
        ]
```

`include-jobs` and `exclude-jobs` can be combined — include filters first, then exclude is applied to what passed:

```yaml
      include-jobs: '["ubuntu-*"]'
      exclude-jobs: '["*-clang-*"]'
```

In this example, only Ubuntu jobs are kept, with all Clang variants excluded.

#### Exclude Jobs

To exclude all debug jobs and all macOS ARM jobs:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      exclude-jobs: '["*-debug", "macos-*-armv8-*"]'
      cmake-presets: >
        [
          {
            "configure-preset": "module",
            "test-preset": "module-test"
          }
        ]
```

#### Exclude Tests

To enable tests for all jobs but skip them on macOS. The first entry implicitly applies `configure-preset` to all jobs, while the second explicitly clears `test-preset` for macOS, so tests will not run on those jobs:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      cmake-presets: >
        [
          {
            "configure-preset": "module",
            "test-preset": "module-test"
          },
          {
            "match-jobs": ["macos-*"],
            "test-preset": ""
          }
        ]
```

#### Additional Packages

To install extra packages on specific platforms:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      packages: >
        [
          {
            "match-jobs": ["ubuntu-*"],
            "apt-install": ["libpcap-dev"]
          }
        ]
```

When multiple entries match the same job, packages are chained. For example:

```yaml
      packages: >
        [
          {
            "match-jobs": ["ubuntu-*"],
            "apt-install": ["libpcap-dev"]
          },
          {
            "match-jobs": ["ubuntu-20.04-*"],
            "apt-install": ["mosquitto"]
          }
        ]
```

In this case, Ubuntu 20.04 runners will execute:
```shell
apt install libpcap-dev mosquitto
```
while Ubuntu 24.04 runners will only install:
```shell
apt install libpcap-dev
```

**Important:** The reusable workflow chains only packages, but not the `run` field value, as explained below.

#### Post-Package Command

To run a command after package installation, e.g. starting a service:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      packages: >
        [
          {
            "match-jobs": ["ubuntu-*"],
            "apt-install": ["mosquitto"],
            "run": "mosquitto -d"
          },
          {
            "match-jobs": ["macos-*"],
            "brew-install": ["mosquitto"],
            "run": "$(brew --prefix mosquitto)/sbin/mosquitto -d"
          },
          {
            "match-jobs": ["windows-*"],
            "winget-install": ["EclipseFoundation.Mosquitto"],
            "run": "Start-Process 'C:\\Program Files\\mosquitto\\mosquitto.exe' -WindowStyle Hidden"
          }
        ]
```

The result is expanded as follows:

```bash
# All Ubuntu runners:
apt install mosquitto
mosquitto -d
```

```bash
# All macOS runners:
brew install mosquitto
$(brew --prefix mosquitto)/sbin/mosquitto -d
```

```powershell
# All Windows runners:
winget install --id EclipseFoundation.Mosquitto
Start-Process 'C:\Program Files\mosquitto\mosquitto.exe' -WindowStyle Hidden
```

Although packages are chained when multiple entries match, the `run` field applies a last-match-wins strategy — the order of entries matters. Consider the following input:

```yml
    with:
      packages: >
        [
          {
            "match-jobs": ["ubuntu-*"],
            "run": "./common-linux-config.sh"
          },
          {
            "match-jobs": ["ubuntu-20.04-*"],
            "run": "./special-linux-config.sh"
          }
        ]
```

The result is expanded as follows:

```bash
# Ubuntu 24.04 runners will execute:
./common-linux-config.sh
```

```bash
# Ubuntu 20.04 runners will execute:
./special-linux-config.sh
```

Since the order matters, it is possible to skip `run` for specific configurations by setting it to an empty string:

```yml
      packages: >
        [
          {
            "match-jobs": ["ubuntu-*"],
            "run": "./common-linux-config.sh"
          },
          {
            "match-jobs": ["ubuntu-20.04-*"],
            "run": ""
          }
        ]
```

In this case, the input will expand only into:

```bash
# Only Ubuntu 24.04 runners will execute:
./common-linux-config.sh

# while Ubuntu 20.04 runners will skip the command
```

**⚠️ Important:** There is a limitation that follows from the `run` exclusion approach and the last-match-wins strategy: the latest match overrides the previous one if the entries order is reversed.

❌ Consider the following mistake:
```yml
      packages: >
        [
          {
            "match-jobs": ["ubuntu-20.04-*"],
            "run": "./special-linux-config.sh"
          },
          {
            "match-jobs": ["ubuntu-*"],
            "run": "./common-linux-config.sh"
          }
        ]
```

The result will differ from the caller's intent:

```bash
# Caller expects Ubuntu 20.04 to execute
# ./special-linux-config.sh
#
# But instead all Ubuntu runners will execute:
./common-linux-config.sh
```

#### Python Version

To request a specific Python interpreter for the job and install pip packages into it:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      packages: >
        [
          {
            "use-python-version": "3.14",
            "pip-install": ["numpy"]
          }
        ]
      cmake-presets: >
        [
          {
            "configure-preset": "module-python-3.14",
            "test-preset": "module-test"
          }
        ]
```

The workflow installs Python 3.14 on the runner (via `actions/setup-python@v5` on hosted runners or via `apt`/`deadsnakes` in Ubuntu containers) and uses it for `pip install`. On `windows-*-x86-*` jobs, a 32-bit Python build is installed.

**Notes:**
- The `ubuntu-20.04` runner supports only Python 3.8 (via stock `apt`; `deadsnakes` PPA is not available for this image).
- The module should expose a configure preset (e.g. `module-python-3.14`) that sets the appropriate CMake variables to use the requested Python version.

#### Build Stagings and Installers

To package the build, use `cpack-presets`. Enable a TGZ staging tarball with `enable-staging`, and/or a native installer with `package` (a cpack generator). Use `variables` to scope the output to a CPack component, and set the package name through `cmake-presets` `cache-variables` (`OPENDAQ_PACKAGE_NAME_OVERRIDE`):

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      cmake-presets: >
        [
          {
            "configure-preset": "module",
            "cache-variables": { "OPENDAQ_PACKAGE_NAME_OVERRIDE": "my-module" }
          }
        ]
      cpack-presets: >
        [
          {
            "match-jobs": ["*"],
            "enable-staging": true,
            "variables": {
              "CPACK_COMPONENTS_ALL": "module",
              "CPACK_ARCHIVE_COMPONENT_INSTALL": "ON"
            }
          },
          { "match-jobs": ["ubuntu-*"],  "package": "DEB",          "variables": { "CPACK_DEB_COMPONENT_INSTALL": "ON" } },
          { "match-jobs": ["windows-*"], "package": "NSIS" },
          { "match-jobs": ["macos-*"],   "package": "productbuild", "variables": { "CPACK_PRODUCTBUILD_COMPONENT_INSTALL": "ON" } }
        ]
      packages: >
        [
          { "match-jobs": ["windows-*"], "choco-install": ["nsis"] }
        ]
```

Every job uploads a `staging-<job>` artifact (the TGZ tarball); each platform also uploads a native installer `package-<job>` — `.deb` on Ubuntu, `.exe` (NSIS) on Windows, `.pkg` (productbuild) on macOS. The package name (`my-module-<version>-<triplet>`) comes from `OPENDAQ_PACKAGE_NAME_OVERRIDE`. NSIS needs `makensis` on the runner, installed here via `packages` `choco-install`.

#### Consume Stagings

To build against a dependency staging (e.g. core, produced by another job or workflow), download and extract it with the `packages` `artifacts` field and point the configure preset at it via `CMAKE_PREFIX_PATH`:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      packages: >
        [
          { "match-jobs": ["ubuntu-*"],  "artifacts": [{ "name": "core-staging-ubuntu-*",  "dir": "staging-deps" }] },
          { "match-jobs": ["windows-*"], "artifacts": [{ "name": "core-staging-windows-*", "dir": "staging-deps" }] },
          { "match-jobs": ["macos-*"],   "artifacts": [{ "name": "core-staging-macos-*",   "dir": "staging-deps" }] }
        ]
      cmake-presets: >
        [
          {
            "configure-preset": "module",
            "cache-variables": { "CMAKE_PREFIX_PATH": "${sourceDir}/staging-deps" }
          }
        ]
```

Each entry's `name` is a `download-artifact` glob; every matching artifact is downloaded and extracted into `dir` before configure. With `CMAKE_PREFIX_PATH` pointing at that directory, the project resolves the staged dependency via `find_package` instead of rebuilding it.

Scope the glob with `match-jobs` so each job pulls **only** the staging matching its platform — a broad `"core-staging-*"` would match every platform's artifact and extract them into the same directory, leaving `find_package` with the wrong triplet.

Several stagings go into several directories: each entry's `dir` gets the artifacts its `name` matches, and no others:

```yaml
      packages: >
        [
          {
            "match-jobs": ["ubuntu-*"],
            "artifacts": [
              { "name": "core-staging-ubuntu-*",      "dir": "prefix/core" },
              { "name": "my-module-staging-ubuntu-*", "dir": "prefix/my-module" }
            ]
          }
        ]
```

#### Rename Artifacts

To call the reusable workflow multiple times within the same workflow, use `upload-pattern` to avoid artifact name collisions:

```yaml
jobs:
  ci-unit:
    name: Unit Tests
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      upload-pattern: 'unit-*'
      cmake-presets: >
        [
          {
            "configure-preset": "module",
            "test-preset": "module-unit-test"
          }
        ]

  ci-integration:
    name: Integration Tests
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      upload-pattern: 'integration-*'
      cmake-presets: >
        [
          {
            "configure-preset": "module",
            "test-preset": "module-integration-test"
          }
        ]
```

#### Job Timeout

The default job timeout is 120 minutes. To override it for all jobs:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      timeout: '[{"timeout-minutes": 240}]'
```

To set different timeouts per platform:

```yaml
jobs:
  ci:
    name: My Module
    uses: openDAQ/openDAQ-CI/.github/workflows/reusable.yml@main
    with:
      timeout: >
        [
          {
            "timeout-minutes": 180
          },
          {
            "match-jobs": ["windows-*"],
            "timeout-minutes": 240
          }
        ]
```

In this example, all jobs get a 180-minute timeout, except Windows jobs which get 240 minutes.

**⚠️ Important:** The last-match-wins strategy applies to `timeout` the same way as to `run`. The order of entries matters — the latest match overrides the previous one if the entries order is reversed.

❌ Consider the following mistake:
```yml
with:
  timeout: >
    [
      {
        "match-jobs": ["windows-*"],
        "timeout-minutes": 240
      },
      {
        "timeout-minutes": 180 
      }
    ]
```

The caller expects Windows runners to have 240-minute timeout. But instead all runners including Windows will get 180-minute timeout.

## Stage Workflow

The `stage.yml` workflow builds a project's stagings and publishes them to an OCI registry (ghcr), where other projects find them by what they were built from: a module pulls the core's staging instead of building the core.

### Inputs

```yaml
- uses: openDAQ/openDAQ-CI/.github/workflows/stage.yml@main
  with:
    # Passed to reusable.yml as they are, see its inputs:
    #   repository, ref, include-jobs, cmake-presets, cpack-presets, packages,
    #   upload-pattern, timeout
    # ref is also the revision the published stagings record.

    # Exclude matrix jobs by name; reusable's exclude-jobs, and the pull's too:
    # a staging-pull entry whose match-jobs are all excluded is not pulled.
    # Format: JSON array of strings
    # Pattern: wildcard
    # Optional: [] empty, no jobs excluded
    # Example: '["manylinux*", "windows-*-x86-*"]'
    exclude-jobs: ''

    # Stagings to pull from the registry before the build, one artifact per entry.
    # Format: JSON array of objects
    # Fields:
    #   match-jobs — job names list the entry is for (optional)
    #   artifact   — the artifact name to upload (required)
    #   packages   — the packages to pull into it (required), each:
    #                path        — the package, in full
    #                annotations — globs; every matching package is pulled
    #                optional    — true: resolving to nothing is a warning (optional)
    # Optional: [] empty, no pull
    staging-pull: ''

    # Stagings to publish to the registry after the build, one OCI index per entry.
    # Format: JSON array of objects
    # Fields:
    #   path         — the package, in full (required)
    #   artifacts    — globs of the run's artifacts; each match becomes a package (required)
    #   tags         — extra tags of the index (optional); run-<id>-<attempt> is automatic
    #   idx-identity — annotations the index is tagged idx-<sha256> of (optional)
    #   pkg-identity — annotations each package is tagged pkg-<sha256> of (optional)
    # Optional: [] empty, no push
    # See: Overview / Staging Structure, Tags and Identity
    staging-push: ''

    # Build only: nothing is published, whatever staging-push is.
    # Format: boolean
    # Optional: false
    skip-staging-push: false
```

### Overview

#### Pipeline

```
staging-pull ──► reusable ──► staging-push
(if staging-pull)  build,       (if staging-push,
                   stage, test   not skip-staging-push)
```

Each side is gated by its input: no `staging-pull`, no pull; no `staging-push` or `skip-staging-push`, no push, and the stagings stay artifacts of the run.

#### Staging Structure

A `staging-push` entry publishes one OCI index per run at its `path`; the index lists one package per artifact matched, a package per platform. Each package is a manifest whose layer is the tarball, its annotations taken from the `staging-meta.json` in it (`com.opendaq.*`); the index carries the commit built and the commits of its dependencies.

A `staging-pull` entry's artifact holds the payloads it pulled and a `manifest.json` listing them. An entry of one package also gets its `staging-meta.json` back, beside the payload, rebuilt from the package's `com.opendaq.*` annotations: the one its stage uploaded, but for empty values, which the push leaves out, and every value a string but `schema`.

```
ghcr.io/<org>/staging/my-module                               ← path
  └─ index    run-<id>-<attempt>, idx-<sha256>
     │        org.opencontainers.image.revision=<commit>
     │        com.opendaq.dependencies.opendaq.revision=<commit>
     ├─ package   pkg-<sha256>
     │            title=my-module-1.0.0-x86_64-linux-gcc-11-release.tar.gz
     │            com.opendaq.package.triplet=x86_64-linux-gcc-11-release
     │            org.opencontainers.image.revision, com.opendaq.dependencies.*  (as the index)
     └─ package   pkg-<sha256>
                  title=my-module-1.0.0-armv8-macos-apple-clang-21-release.tar.gz
                  ...
```

An index and its packages are published in one copy, and each package is tagged `pkg-<sha256>` after it (see [Tags and Identity](#tags-and-identity)), so a set is never seen in part. `staging-cleanup.yml` prunes through the index: a stale index's packages, then the index. An index past its retention is kept when it is a release: its `org.opencontainers.image.revision` is a commit of the calling repository that a tag `vX.Y.Z` points at, lying on `release/X.Y`, and so is its `com.opendaq.dependencies.opendaq.revision`, if it has one, in the core repository.

#### Tags and Identity

Every index is tagged `run-<run id>-<run attempt>`, by the run that published it, and with the entry's `tags`, if any.

An entry's `idx-identity` tags the index `idx-<sha256>`, and its `pkg-identity` tags each package `pkg-<sha256>`. The hash is sha256 of the annotations named, as lines `key=value`, sorted bytewise and joined by `\n` (no newline at the end); an annotation missing fails the push. The index is identified by what it was built from, the commit and its dependencies' commits; a package by the same and its triplet. A consumer computes the tag of what it needs and pulls it, without listing the registry:

```bash
identity() { printf '%s\n' "$@" | LC_ALL=C sort | awk 'NR > 1 { printf "\n" } { printf "%s", $0 }' | shasum -a 256 | cut -d' ' -f1; }

REVISION=a94532cf583624e6c28d3626a2b56cf5d8378966   # the commit staged
OPENDAQ=1a82fa899b78e23ddcf61975eb9255b22e713808    # the core it is built against
TRIPLET=x86_64-linux-gcc-11-release

IDX="idx-$(identity org.opencontainers.image.revision=$REVISION \
                    com.opendaq.dependencies.opendaq.revision=$OPENDAQ)"
PKG="pkg-$(identity org.opencontainers.image.revision=$REVISION \
                    com.opendaq.dependencies.opendaq.revision=$OPENDAQ \
                    com.opendaq.package.triplet=$TRIPLET)"

oras manifest fetch ghcr.io/<org>/staging/my-module:$IDX   # the index, every platform
oras pull ghcr.io/<org>/staging/my-module:$PKG             # the package of one platform
```

## License

This project is licensed under the [Apache License 2.0](LICENSE).
