import logging

from caught_you_looking.cli import config_overrides_from_args, parse_args
from caught_you_looking.config import DEFAULT_LOG_LEVEL
from caught_you_looking.config_loader import resolve_config
from caught_you_looking.paths import get_config_path

logger = logging.getLogger(__name__)


def main() -> int:
    args = parse_args()

    try:
        if args.list_profiles or args.list_cameras:
            configure_logging(getattr(args, "log_level", DEFAULT_LOG_LEVEL))

            if args.list_profiles:
                from .cli import print_profiles

                print_profiles()
            else:
                from .cli import print_cameras

                print_cameras()

            return 0

        try:
            config = resolve_config(
                get_config_path(),
                config_overrides_from_args(args),
            )
        except Exception as exc:  # noqa: BLE001
            configure_logging(DEFAULT_LOG_LEVEL)
            logger.error("Failed to load configuration: %s", exc)
            return 1

        configure_logging(config.log_level)

        from .application import run

        run(config)

    except KeyboardInterrupt:
        logger.info("Interrupted by user.")
        return 0

    except Exception as exc:
        logger.error("%s", exc)
        logger.debug("Exception details:", exc_info=True)
        return 1

    return 0


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


if __name__ == "__main__":
    raise SystemExit(main())
