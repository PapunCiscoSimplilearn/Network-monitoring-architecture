import logging

import structlog
from structlog.stdlib import BoundLogger, LoggerFactory, ProcessorFormatter

_configured = False
_SENSITIVE_FIELDS = {"password", "token", "api_key", "authorization", "secret"}


def redact_sensitive_fields(
    logger: object, method_name: str, event_dict: dict[str, object]
) -> dict[str, object]:
    for key in event_dict:
        if key.lower() in _SENSITIVE_FIELDS:
            event_dict[key] = "***"
    return event_dict


def configure_logging() -> None:
    global _configured
    if _configured:
        return

    app_logger = logging.getLogger("netpulse")
    app_logger.setLevel(logging.INFO)
    app_logger.propagate = False

    if not any(
        getattr(handler, "_netpulse_handler", False)
        for handler in app_logger.handlers
    ):
        handler = logging.StreamHandler()
        handler.setLevel(logging.INFO)
        handler.setFormatter(
            ProcessorFormatter(processor=structlog.processors.JSONRenderer())
        )
        handler._netpulse_handler = True
        app_logger.addHandler(handler)

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            redact_sensitive_fields,
            ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=LoggerFactory(),
        wrapper_class=BoundLogger,
        cache_logger_on_first_use=True,
    )
    _configured = True