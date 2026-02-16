"""
Structured logging with trace correlation
"""
import logging
import sys
from datetime import datetime
from pythonjsonlogger import jsonlogger
from opentelemetry import trace


class DevFriendlyFormatter(logging.Formatter):
    """
    Human-readable for dev console, JSON for prod
    """
    def format(self, record):
        # Add trace context
        span = trace.get_current_span()
        if span and span.get_span_context().is_valid:
            ctx = span.get_span_context()
            record.trace_id = format(ctx.trace_id, '032x')
            record.span_id = format(ctx.span_id, '016x')
        else:
            record.trace_id = "no-trace"
            record.span_id = "no-span"
        
        return super().format(record)


class JsonFormatter(jsonlogger.JsonFormatter):
    """JSON formatter for production"""
    def add_fields(self, log_record, record, message_dict):
        super().add_fields(log_record, record, message_dict)
        
        log_record['timestamp'] = datetime.utcnow().isoformat()
        log_record['level'] = record.levelname
        log_record['logger'] = record.name
        
        # Add trace context
        span = trace.get_current_span()
        if span and span.get_span_context().is_valid:
            ctx = span.get_span_context()
            log_record['trace_id'] = format(ctx.trace_id, '032x')
            log_record['span_id'] = format(ctx.span_id, '016x')


def configure_logging(environment: str = "dev", log_level: str = "INFO"):
    """Configure logging based on environment"""
    
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level))
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    console_handler = logging.StreamHandler(sys.stdout)
    
    if environment == "dev":
        # Human-readable for development
        formatter = DevFriendlyFormatter(
            fmt='%(asctime)s [%(levelname)s] %(name)s [trace:%(trace_id)s] - %(message)s',
            datefmt='%H:%M:%S'
        )
    else:
        # JSON for production
        formatter = JsonFormatter(
            '%(timestamp)s %(level)s %(name)s %(message)s'
        )
    
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # Suppress noisy loggers
    logging.getLogger("azure").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("opentelemetry").setLevel(logging.WARNING)
    
    root_logger.info(f"✅ Logging configured for {environment} environment")