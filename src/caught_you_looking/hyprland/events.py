def parse_focused_monitor_event(event: str) -> str | None:
    event_name, separator, remaining = event.partition(">>")

    if not separator or event_name != "focusedmon":
        return None

    monitor_name, separator, _ = remaining.partition(",")

    if not separator or not monitor_name:
        return None

    return monitor_name
