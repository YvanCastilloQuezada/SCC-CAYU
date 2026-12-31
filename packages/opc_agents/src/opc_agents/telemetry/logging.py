import logging
import structlog
import sys
from opentelemetry import trace

def setup_structured_logging(environment: str = "development"):
    processors = [
        structlog.contextvars.merge_contextvars, structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(), structlog.processors.format_exc_info,
        structlog.processors.TimeStamper(fmt="iso"),
        lambda logger, method_name, event_dict: event_dict.update(
            {"trace_id": format(trace.get_current_span().get_span_context().trace_id, '032x'),
             "span_id": format(trace.get_current_span().get_span_context().span_id, '016x')}
        ) if trace.get_current_span().get_span_context().trace_id != 0 else event_dict,
        structlog.processors.JSONRenderer() if environment == "production" else structlog.dev.ConsoleRenderer(colors=True)
    ]
    structlog.configure(processors=processors, wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
                        context_class=dict, logger_factory=structlog.PrintLoggerFactory(), cache_logger_on_first_use=True)
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=logging.INFO)
    structlog.stdlib.recreate_defaults(log_level=logging.INFO)

def get_logger(name: str): return structlog.get_logger(name)
