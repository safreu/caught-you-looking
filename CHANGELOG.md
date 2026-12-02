# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0]

### Added

- Automatic discovery of available camera devices.
- Explicit camera selection using `--camera`.
- Camera listing using `--list-cameras`.
- Persistent camera identification across device index changes, where supported by the system.
- Camera information in calibration profiles.
- Validation of camera and monitor compatibility when loading calibration profiles.
- Configurable camera frame rate using `--fps`.
- Persistent TOML configuration following the XDG Base Directory Specification.
- Command-line overrides for persistent configuration settings.
- Explicit disabling of the camera preview using `--no-preview`.
- Warnings when the requested camera frame rate cannot be configured.
- Comprehensive automated tests for configuration, calibration, camera management, tracking and Hyprland integration.

### Changed

- Reduced the default camera frame rate to 15 FPS to decrease resource consumption.
- Reduced the default dwell time from 0.6 to 0.3 seconds to improve responsiveness.
- Improved command-line startup performance through deferred imports.
- Improved internal application structure and separation of responsibilities.
- Improved validation of configuration values and calibration profiles.
- Improved diagnostic logging and error messages.
- Updated documentation to reflect camera selection, persistent configuration and the new command-line options.

### Fixed

- Fixed immediate monitor focus switching when the dwell time is set to zero.
- Improved Hyprland event listener startup, shutdown and failure handling.
- Improved camera and preview resource cleanup when exceptions occur.
- Improved handling of filesystem errors when loading calibration profiles and locating the face landmark model.
- Prevented malformed calibration profiles from being used during tracking.
- Fixed handling of numeric configuration values outside the representable floating-point range.

### Breaking changes

- Calibration profiles created with v0.1.0 are no longer compatible because they do not contain camera information. Existing profiles must be recalibrated using `--recalibrate`.

## [0.1.0]

### Added

- Initial public release.
- Automatic monitor focusing based on head orientation.
- Head pose estimation using MediaPipe's Face Landmarker.
- Individual calibration for each monitor.
- Persistent, named calibration profiles.
- Configurable dwell time and head pose smoothing.
- Event-based synchronization with external Hyprland monitor focus changes.
- Optional live camera preview.
- Automatic download of the required face landmark model.
- Local processing of webcam frames.
- Command-line interface and configurable logging.
- Distribution through PyPI.

[Unreleased]: https://github.com/safreu/caught-you-looking/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/safreu/caught-you-looking/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/safreu/caught-you-looking/releases/tag/v0.1.0
