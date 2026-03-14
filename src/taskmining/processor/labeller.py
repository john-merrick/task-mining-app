from __future__ import annotations

import logging

import httpx

from taskmining.config import settings

logger = logging.getLogger(__name__)

LABEL_PROMPT = """Here is a sequence of application interactions from a desktop user session.
Applications used: {applications}
Window titles: {window_titles}
Duration: {duration_minutes:.1f} minutes
Number of interactions: {step_count}

In one short phrase (5-10 words), describe the business task the user was performing. Reply with ONLY the task description, nothing else."""


def label_episode(
    applications: list[str],
    window_titles: list[str],
    duration_minutes: float,
    step_count: int,
) -> str | None:
    prompt = LABEL_PROMPT.format(
        applications=", ".join(dict.fromkeys(applications)),
        window_titles=", ".join(list(dict.fromkeys(window_titles))[:10]),
        duration_minutes=duration_minutes,
        step_count=step_count,
    )

    try:
        response = httpx.post(
            f"{settings.ollama_base_url}/api/generate",
            json={
                "model": settings.ollama_model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.3, "num_predict": 50},
            },
            timeout=30.0,
        )
        response.raise_for_status()
        result = response.json().get("response", "").strip()

        if result and len(result) < 200:
            return result
        logger.warning("LLM returned invalid label: %s", result[:100])
        return None

    except httpx.ConnectError:
        logger.warning("Ollama not available at %s — skipping labelling", settings.ollama_base_url)
        return None
    except httpx.TimeoutException:
        logger.warning("Ollama request timed out")
        return None
    except Exception:
        logger.warning("LLM labelling failed", exc_info=True)
        return None


def label_episodes_batch(
    episodes_data: list[dict],
) -> list[str | None]:
    return [
        label_episode(
            ep["applications"],
            ep["window_titles"],
            ep["duration_minutes"],
            ep["step_count"],
        )
        for ep in episodes_data
    ]
