# Caught You Looking

[![CI](https://github.com/safreu/caught-you-looking/actions/workflows/ci.yml/badge.svg)](https://github.com/safreu/caught-you-looking/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/caught-you-looking)](https://pypi.org/project/caught-you-looking/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/pypi/pyversions/caught-you-looking)](https://pypi.org/project/caught-you-looking/)

Caught You Looking (`cyl`) is a lightweight utility for Hyprland that automatically focuses monitors based on your head orientation. It uses a webcam and computer vision to determine which monitor you are looking towards, allowing you to switch monitor focus without using your mouse or keyboard.

## Features

- Automatic monitor focusing based on head orientation.
- Individual calibration for each monitor.
- Persistent, named calibration profiles for different monitor setups.
- Configurable dwell time and head pose smoothing.
- Event-based synchronization with manual Hyprland focus changes.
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

To install the latest development version:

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

### Calibration profiles

Different monitor setups can be managed using named calibration profiles.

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

### Camera preview

To display the captured webcam video while tracking:

```sh
cyl --preview
```

### Configuration

| Argument | Default | Description |
| --- | --- | --- |
| `--profile` | `default` | Calibration profile to use. |
| `--recalibrate` | `false` | Force recalibration of the selected profile. |
| `--duration` | `2.0` | Calibration sampling duration in seconds per monitor. |
| `--dwell-time` | `0.6` | Required time in seconds before switching monitor focus. |
| `--window-size` | `5` | Number of head pose samples used for smoothing. |
| `--socket-timeout` | `2.0` | Hyprland socket connection timeout in seconds. |
| `--preview` | `false` | Display a live camera preview. |
| `--list-profiles` | `false` | List available calibration profiles and exit. |

For example, to increase the dwell time and smoothing window:

```sh
cyl --dwell-time 0.8 --window-size 10
```

For a complete overview of available arguments:

```sh
cyl --help
```

### Logging

By default, CYL displays informational messages and warnings. The logging verbosity can be configured using `--log-level`.

Enable detailed diagnostic output:

```bash
cyl --log-level DEBUG
```

Display only warnings and errors:

```bash
cyl --log-level WARNING
```

Supported logging levels are `DEBUG`, `INFO`, `WARNING`, `ERROR`, and `CRITICAL`.

## How it works

Caught You Looking uses MediaPipe's Face Landmarker to estimate the orientation of the user's head from webcam frames.

During calibration, representative head poses are recorded for each connected monitor. During tracking, the current head pose is smoothed and compared against these calibrated orientations.

A monitor is focused only when it remains the closest matching monitor for the configured dwell time. This reduces unintended focus changes caused by brief head movements.

The application also listens to Hyprland's event socket to synchronize its internal tracking state with external monitor focus changes.

## Data storage

Application data is stored according to the XDG Base Directory Specification.

By default, the following directory structure is used:

```text
~/.local/share/cyl/
├── calibrations/
│   ├── default.json
│   └── ...
└── models/
    └── face_landmarker.task
```

If `XDG_DATA_HOME` is configured, its location is used instead of `~/.local/share`.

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

## Limitations

Caught You Looking currently estimates head orientation rather than eye gaze. Its accuracy depends on webcam positioning, lighting conditions, calibration quality and the physical arrangement of the monitors.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
