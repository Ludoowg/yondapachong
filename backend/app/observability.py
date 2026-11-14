import re
from typing import Optional

from dotenv import load_dotenv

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


def mask_otel_spans(*, params: MaskOtelSpansParams) -> Optional[MaskOtelSpansResult]:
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
