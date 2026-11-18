import re
import time
from contextlib import contextmanager

from dotenv import load_dotenv
from opentelemetry import trace

load_dotenv()

from langfuse import Langfuse
from langfuse.types import (
    MaskOtelSpansParams,
    MaskOtelSpansResult,
    OtelSpanPatch,
)
from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor

EMAIL_PATTERN = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
SECRET_PATTERN = re.compile(r"\b(?:sk|pk)-(?:proj-|lf-)?[A-Za-z0-9_-]{12,}\b")


def mask_otel_spans(*, params: MaskOtelSpansParams) -> MaskOtelSpansResult | None:
    patches = {}

    for identifier, span in params.spans.items():
        replacements = {}

        for key, value in span.attributes.items():
            if not isinstance(value, str):
                continue

            masked_value = EMAIL_PATTERN.sub("[EMAIL_REDACTED]", value)
            masked_value = SECRET_PATTERN.sub("[SECRET_REDACTED]", masked_value)

            if masked_value != value:
                replacements[key] = masked_value

        if replacements:
            patches[identifier] = OtelSpanPatch(set_attributes=replacements)

    if not patches:
        return None

    return MaskOtelSpansResult(span_patches=patches)


langfuse = Langfuse(mask_otel_spans=mask_otel_spans)

OpenAIAgentsInstrumentor().instrument()


class _Observation:
    def __init__(self, span):
        self.span = span
        self.metadata = {}

    def update(self, *, metadata=None, **kwargs):
        if metadata:
            self.metadata.update(metadata)
        if self.span is None:
            return
        if metadata is not None:
            kwargs["metadata"] = dict(self.metadata)
        if kwargs:
            self.span.update(**kwargs)


def _has_parent_span() -> bool:
    context = trace.get_current_span().get_span_context()
    return context.is_valid


@contextmanager
def observation(name: str, as_type: str = "span", metadata: dict | None = None, **kwargs):
    started = time.perf_counter()
    if not _has_parent_span():
        current = _Observation(None)
        try:
            yield current
        finally:
            current.metadata["duration_ms"] = round((time.perf_counter() - started) * 1000, 3)
        return

    with langfuse.start_as_current_observation(
        name=name,
        as_type=as_type,
        metadata=metadata,
        **kwargs,
    ) as span:
        current = _Observation(span)
        if metadata:
            current.metadata.update(metadata)
        try:
            yield current
        finally:
            current.metadata["duration_ms"] = round((time.perf_counter() - started) * 1000, 3)
            span.update(metadata=dict(current.metadata))
