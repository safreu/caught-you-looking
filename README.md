# Caught You Looking

[![CI](https://github.com/safreu/caught-you-looking/actions/workflows/ci.yml/badge.svg)](https://github.com/safreu/caught-you-looking/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/caught-you-looking)](https://pypi.org/project/caught-you-looking/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/pypi/pyversions/caught-you-looking)](https://pypi.org/project/caught-you-looking/)

Caught You Looking (`cyl`) is a lightweight utility for Hyprland that automatically focuses monitors based on your head orientation. It uses a webcam and computer vision to determine which monitor you are looking towards, allowing you to switch monitor focus without using your mouse or keyboard.

## Table of contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Updating](#updating)
- [Usage](#usage)
  - [Calibration](#calibration)
  - [Calibration profiles](#calibration-profiles)
  - [Camera selection](#camera-selection)
  - [Camera preview](#camera-preview)
- [Configuration](#configuration)
  - [Configuration file](#configuration-file)
  - [Command-line arguments](#command-line-arguments)
  - [Configuration precedence](#configuration-precedence)
  - [Logging](#logging)
- [How it works](#how-it-works)
- [Data storage](#data-storage)
- [Development](#development)
- [Limitations](#limitations)
- [License](#license)

## Features

- Automatic monitor focusing based on head orientation.
- Individual calibration for each monitor.
- Persistent, named calibration profiles for different monitor and camera setups.
- Automatic camera discovery and configurable camera selection.
- Persistent camera identification across device index changes.
- Configurable camera frame rate, dwell time and head pose smoothing.
- Event-based synchronization with manual Hyprland focus changes.
- Persistent TOML configuration with command-line overrides.
- Optional live camera preview.
- Local processing of webcam frames.
- Automatic download of the required face landmark model.

## Requirements

- Linux with Hyprland
- Python 3.14 or newer
- A webcam
- An internet connection for the initial model download

## Installation

### Using uv (recommended)

```sh
uv tool install caught-you-looking
```

### Using pipx

```sh
pipx install caught-you-looking
```

### From GitHub

To install directly from the GitHub repository:

```sh
uv tool install git+https://github.com/safreu/caught-you-looking.git
```

### From source

```sh
git clone https://github.com/safreu/caught-you-looking.git
cd caught-you-looking
uv sync
uv run cyl
```

## Updating

To update an existing installation using uv:

```sh
uv tool upgrade caught-you-looking
```

Or using pipx:

```sh
pipx upgrade caught-you-looking
```

### Updating from v0.1.0

Starting with v0.2.0, calibration profiles include information about the camera used during calibration.

Existing calibration profiles created with v0.1.0 must be recalibrated:

```sh
cyl --recalibrate
```

For named profiles, specify the corresponding profile:

```sh
cyl --profile home --recalibrate
```

## Usage

Start the application:

```sh
cyl
```

On the first launch, the required face landmark model is downloaded and you are guided through the calibration process.

Once calibration is complete, the application automatically focuses the monitor you are looking towards.

Stop the application using `Ctrl+C`.

### Calibration

During calibration, look towards each monitor as instructed. The application collects multiple head pose samples to determine the representative head orientation for each monitor.

Calibration results are saved and reused on subsequent launches.

To recalibrate your monitors:

```sh
cyl --recalibrate
```

To increase the calibration sampling duration:

```sh
cyl --recalibrate --duration 5
```

Recalibration is recommended whenever the physical arrangement of your monitors or the position of your camera changes.

### Calibration profiles

Different monitor and camera setups can be managed using named calibration profiles.

```sh
cyl --profile home
cyl --profile office
```

If the selected profile does not exist, a new calibration is performed.

To list available profiles:

```sh
cyl --list-profiles
```

To recalibrate an existing profile:

```sh
cyl --profile home --recalibrate
```

Each calibration profile contains the calibrated monitor orientations and information about the camera used during calibration.

When loading an existing profile, the application verifies that the connected monitors and selected camera match the calibration. If they do not match, select another profile or recalibrate the existing one.

### Camera selection

Available camera devices are discovered automatically.

To list available cameras:

```sh
cyl --list-cameras
```

Example output:

```text
0: Integrated Camera (/dev/video0)
2: USB Webcam (/dev/video2)
```

To select a specific camera by its device index:

```sh
cyl --camera 2
```

When creating a new calibration profile without explicitly selecting a camera, the first available camera is used.

When loading an existing profile, the application automatically selects the camera associated with that profile.

Persistent camera identifiers are used whenever available, allowing the application to recognize a previously calibrated camera even if its device index changes.

To use a different camera with an existing profile, recalibrate the profile:

```sh
cyl --profile home --camera 2 --recalibrate
```

If the previously calibrated camera is unavailable, the application does not automatically fall back to another camera.

### Camera preview

To display the captured webcam video while tracking:

```sh
cyl --preview
```

To explicitly disable the preview:

```sh
cyl --no-preview
```

The camera preview is disabled by default.

## Configuration

Caught You Looking supports persistent configuration through a TOML file as well as command-line arguments.

### Configuration file

By default, the configuration file is located at:

```text
~/.config/cyl/config.toml
```

If `XDG_CONFIG_HOME` is set to an absolute path, its location is used instead of `~/.config`.

The configuration file is optional and is not created automatically. If no configuration file exists, the application uses its built-in defaults.

To create a configuration file at the default location:

```sh
mkdir -p ~/.config/cyl
```

The following example contains all supported configuration settings and their default values:

```toml
profile = "default"

[camera]
fps = 15
preview = false

[tracking]
window_size = 5
dwell_time = 0.3

[calibration]
duration = 2.0

[hyprland]
socket_timeout = 2.0

[logging]
level = "INFO"
```

Individual settings and sections may be omitted. Omitted settings retain their default values.

For example, to permanently enable the camera preview and increase the dwell time, the following configuration is sufficient:

```toml
[camera]
preview = true

[tracking]
dwell_time = 0.6
```

Unknown configuration settings and invalid values are rejected.

Camera selection, forced recalibration and listing commands are intentionally not supported as persistent configuration settings.

### Command-line arguments

| Argument | Default | Description |
| --- | --- | --- |
| `--profile` | `default` | Calibration profile to use. |
| `--camera` | Automatic | Camera device index. |
| `--recalibrate` | `false` | Force recalibration of the selected profile. |
| `--duration` | `2.0` | Calibration sampling duration in seconds per monitor. |
| `--fps` | `15` | Target camera frame rate. |
| `--dwell-time` | `0.3` | Required time in seconds before switching monitor focus. |
| `--window-size` | `5` | Number of head pose samples used for smoothing. |
| `--socket-timeout` | `2.0` | Hyprland socket connection timeout in seconds. |
| `--preview` | `false` | Display a live camera preview. |
| `--no-preview` | — | Disable the live camera preview. |
| `--log-level` | `INFO` | Minimum logging level. |
| `--list-profiles` | `false` | List available calibration profiles and exit. |
| `--list-cameras` | `false` | List available camera devices and exit. |
| `--help` | — | Display available command-line arguments and exit. |

For example, to increase the dwell time and smoothing window:

```sh
cyl --dwell-time 0.8 --window-size 10
```

To change the target camera frame rate:

```sh
cyl --fps 30
```

The requested frame rate depends on the capabilities of the selected camera. If the requested frame rate cannot be configured, a warning is displayed and the application continues using the camera.

For a complete overview of available arguments:

```sh
cyl --help
```

### Configuration precedence

Configuration values are resolved in the following order, from highest to lowest priority:

1. Explicitly provided command-line arguments.
2. Values defined in the TOML configuration file.
3. Built-in default values.

For example, if the configuration file contains:

```toml
[camera]
fps = 15
preview = true
```

The following command overrides both settings for the current launch:

```sh
cyl --fps 30 --no-preview
```

Command-line overrides do not modify the configuration file.

The configuration file is validated before its values are merged with command-line overrides. Invalid configuration values must therefore be corrected even if the corresponding setting is overridden on the command line.

The listing commands and `--help` operate independently of the configuration file.

### Logging

By default, CYL displays informational messages, warnings and errors. The logging verbosity can be configured using `--log-level` or the `[logging]` section of the configuration file.

Enable detailed diagnostic output:

```sh
cyl --log-level DEBUG
```

Display only warnings and errors:

```sh
cyl --log-level WARNING
```

To permanently enable detailed diagnostic output:

```toml
[logging]
level = "DEBUG"
```

Supported logging levels are `DEBUG`, `INFO`, `WARNING`, `ERROR`, and `CRITICAL`.

## How it works

Caught You Looking uses MediaPipe's Face Landmarker to estimate the orientation of the user's head from webcam frames.

During calibration, representative head poses are recorded for each connected monitor. During tracking, the current head pose is smoothed and compared against these calibrated orientations.

A monitor is focused only when it remains the closest matching monitor for the configured dwell time. This reduces unintended focus changes caused by brief head movements.

If no head pose can be detected, the current tracking samples and pending focus change are discarded.

The application also listens to Hyprland's event socket to synchronize its internal tracking state with external monitor focus changes.

## Data storage

Application data and configuration are stored according to the XDG Base Directory Specification.

By default, the following directory structure is used:

```text
~/.config/cyl/
└── config.toml

~/.local/share/cyl/
├── calibrations/
│   ├── default.json
│   └── ...
└── models/
    └── face_landmarker.task
```

| Environment variable | Default location | Purpose |
| --- | --- | --- |
| `XDG_CONFIG_HOME` | `~/.config` | Application configuration. |
| `XDG_DATA_HOME` | `~/.local/share` | Calibration profiles and face landmark model. |

If the corresponding environment variable is unset, empty or does not contain an absolute path, the default location is used.

The face landmark model is downloaded automatically if it is not already available locally. Once the model has been downloaded, an internet connection is no longer required for normal operation.

Webcam frames are processed locally and are not uploaded or stored by the application.

## Development

Clone the repository and install the development dependencies:

```sh
git clone https://github.com/safreu/caught-you-looking.git
cd caught-you-looking
uv sync --dev
```

### Running tests

```sh
uv run pytest
```

### Test coverage

```sh
uv run pytest --cov
```

### Linting

```sh
uv run ruff check .
```

### Formatting

```sh
uv run ruff format .
```

To check formatting without modifying files:

```sh
uv run ruff format --check .
```

## Limitations

Caught You Looking currently estimates head orientation rather than eye gaze. Its accuracy depends on webcam positioning, lighting conditions, calibration quality and the physical arrangement of the monitors.

Additional limitations include:

- Only Hyprland is currently supported.
- Changes to the connected monitor setup require restarting the application with a compatible calibration profile or recalibrating.
- Changes to the physical position of the camera or monitors may require recalibration.
- Camera disconnection and reconnection during tracking are not handled automatically.
- Persistent camera identification depends on the device identifiers available on the system.
- The application currently runs as a foreground process. Dedicated background service management is not yet provided.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
