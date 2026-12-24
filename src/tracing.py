"""OpenTelemetry tracing configuration for the diabetes agent."""

import os

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SimpleSpanProcessor,
)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
    OTLPSpanExporter,
)

SERVICE_NAME = os.getenv("OTEL_SERVICE_NAME", "diabetes-agent")

resource = Resource.create(
    {
        "service.name": SERVICE_NAME,
        "service.version": "1.0.0",
    }
)

provider = TracerProvider(resource=resource)

# Keep console tracing enabled by default.
if os.getenv("OTEL_CONSOLE_EXPORTER", "true").lower() == "true":
    provider.add_span_processor(
        SimpleSpanProcessor(ConsoleSpanExporter())
    )

# Enable OTLP export when an endpoint is configured.
if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
    provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter())
    )

trace.set_tracer_provider(provider)

tracer = trace.get_tracer("diabetes-agent")


def get_tracer():
    """Return the tracer used by the agent."""
    return tracer
