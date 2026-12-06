from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from backend.config.settings import setting

_configured = False


def configure_monitoring():
    """Configure Azure Monitor only when a connection string is available."""
    global _configured

    connection = setting("APPLICATIONINSIGHTS_CONNECTION_STRING")

    if not connection or _configured:
        return

    from azure.monitor.opentelemetry import configure_azure_monitor

    configure_azure_monitor(connection_string=connection)
    _configured = True


@contextmanager
def stage(name: str):
    """Create a safe tracing span for one application stage."""
    tracer = trace.get_tracer("enterprise-ai")

    with tracer.start_as_current_span(
        name,
        record_exception=False,
        set_status_on_exception=False,
    ) as span:
        try:
            yield span
        except Exception as exc:
            # Record only the exception class, never its message or contents.
            span.set_attribute("error.type", type(exc).__name__)
            span.set_status(Status(StatusCode.ERROR))
            raise
