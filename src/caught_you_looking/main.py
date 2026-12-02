import logging

from .cli import config_from_args, parse_args

logger = logging.getLogger(__name__)


# TODO: Look into gaze tracking as sometimes just head position is not enough
def main() -> int:

    args = parse_args()
    configure_logging(args.log_level)

    try:
        if args.list_profiles:
            from .cli import print_profiles

            print_profiles()
            return 0

        if args.list_cameras:
            from .cli import print_cameras

            print_cameras()
            return 0

        from .application import run

        config = config_from_args(args)
        run(config)

    except KeyboardInterrupt:
        logger.info("Tracking interrupted by user.")
        return 0

    except Exception as e:
        logger.error("%s", e)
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
