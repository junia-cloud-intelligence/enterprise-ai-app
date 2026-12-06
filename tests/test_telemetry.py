import pytest

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
    InMemorySpanExporter,
)
from opentelemetry.trace import StatusCode

from backend.services import telemetry


@pytest.fixture
def span_exporter(monkeypatch):
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))

    monkeypatch.setattr(
        telemetry.trace,
        "get_tracer",
        provider.get_tracer,
    )

    yield exporter

    provider.shutdown()


def test_successful_stage_creates_span(span_exporter):
    with telemetry.stage("test.success") as span:
        span.set_attribute("test.result_count", 3)

    spans = span_exporter.get_finished_spans()

    assert len(spans) == 1
    assert spans[0].name == "test.success"
    assert spans[0].attributes["test.result_count"] == 3


def test_failed_stage_records_error_type_only(span_exporter):
    secret_message = "DO_NOT_RECORD_THIS_SECRET"

    with pytest.raises(RuntimeError):
        with telemetry.stage("test.failure"):
            raise RuntimeError(secret_message)

    spans = span_exporter.get_finished_spans()

    assert len(spans) == 1
    span = spans[0]

    assert span.name == "test.failure"
    assert span.status.status_code == StatusCode.ERROR
    assert span.attributes["error.type"] == "RuntimeError"
    assert secret_message not in str(span.attributes)
    assert len(span.events) == 0


def test_stage_preserves_original_exception(span_exporter):
    with pytest.raises(ValueError, match="synthetic failure"):
        with telemetry.stage("test.exception"):
            raise ValueError("synthetic failure")

    spans = span_exporter.get_finished_spans()

    assert spans[0].attributes["error.type"] == "ValueError"
