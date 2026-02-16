"""
Minimal OpenTelemetry setup for dev/test
Start here, add complexity later
"""
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter  # For dev: see traces in console
)
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import (
    PeriodicExportingMetricReader,
    ConsoleMetricExporter  # For dev: see metrics in console
)
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from azure.monitor.opentelemetry.exporter import (
    AzureMonitorTraceExporter,
    AzureMonitorMetricExporter
)
import logging
import os

logger = logging.getLogger(__name__)


def configure_telemetry(app, environment: str = "dev"):
    """
    Configure OpenTelemetry - dual output for dev
    Console + Azure Monitor
    """
    
    # Get connection string from environment
    connection_string = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
    
    # === TRACES ===
    trace_provider = TracerProvider(
        resource=_create_resource(environment)
    )
    trace.set_tracer_provider(trace_provider)
    
    # Dev: Console output (see traces immediately)
    if environment == "dev":
        console_exporter = ConsoleSpanExporter()
        trace_provider.add_span_processor(
            BatchSpanProcessor(console_exporter)
        )
        logger.info("✅ Console trace exporter enabled (dev mode)")
    
    # Azure Monitor (works in dev too)
    if connection_string:
        azure_exporter = AzureMonitorTraceExporter.from_connection_string(
            connection_string
        )
        trace_provider.add_span_processor(
            BatchSpanProcessor(azure_exporter)
        )
        logger.info(f"✅ Azure Monitor trace exporter enabled: {connection_string[:20]}...")
    else:
        logger.warning("⚠️ APPLICATIONINSIGHTS_CONNECTION_STRING not set - Azure export disabled")
    
    # === METRICS ===
    metric_readers = []
    
    # Dev: Console output
    if environment == "dev":
        console_reader = PeriodicExportingMetricReader(
            ConsoleMetricExporter(),
            export_interval_millis=10000  # Every 10s in dev
        )
        metric_readers.append(console_reader)
    
    # Azure Monitor
    if connection_string:
        azure_reader = PeriodicExportingMetricReader(
            AzureMonitorMetricExporter.from_connection_string(connection_string),
            export_interval_millis=60000  # Every 60s
        )
        metric_readers.append(azure_reader)
    
    meter_provider = MeterProvider(
        metric_readers=metric_readers,
        resource=_create_resource(environment)
    )
    metrics.set_meter_provider(meter_provider)
    
    # === AUTO-INSTRUMENTATION ===
    FastAPIInstrumentor.instrument_app(app)
    HTTPXClientInstrumentor().instrument()
    
    logger.info(f"✅ OpenTelemetry configured for environment: {environment}")
    return trace_provider, meter_provider


def _create_resource(environment: str):
    """Create resource with environment attributes"""
    from opentelemetry.sdk.resources import Resource
    
    return Resource.create({
        "service.name": "insurance-underwriting-api",
        "service.version": "1.0.0",
        "deployment.environment": environment,
        "service.namespace": "nlg-ai-foundry"
    })


def get_tracer(name: str):
    """Get a tracer for manual instrumentation"""
    return trace.get_tracer(name)


def get_meter(name: str):
    """Get a meter for custom metrics"""
    return metrics.get_meter(name)


# Health check helper
def get_telemetry_health():
    """Check if telemetry is configured correctly"""
    return {
        "trace_provider": trace.get_tracer_provider() is not None,
        "meter_provider": metrics.get_meter_provider() is not None,
        "connection_string_set": bool(os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"))
    }