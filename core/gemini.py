"""Cliente de Gemini: dos llamadas estructuradas (hardware y firmware)."""

from __future__ import annotations

import json
import re
import time
from typing import List, Optional, Type, TypeVar

from pydantic import BaseModel

from . import prompts
from .schemas import FirmwarePlan, ProjectPlan

T = TypeVar("T", bound=BaseModel)

MODELOS_SUGERIDOS = [
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]


class GeminiError(RuntimeError):
    """Error con mensaje ya traducido a lenguaje humano."""


# --------------------------------------------------------------------------- #
# Utilidades internas
# --------------------------------------------------------------------------- #
def _clean_key(api_key: str) -> str:
    key = (api_key or "").strip().strip('"').strip("'")
    if not key:
        raise GeminiError("Falta la API key de Gemini. Pégala en la barra lateral.")
    if len(key) < 25:
        raise GeminiError(
            "La API key parece incompleta (debe tener ~39 caracteres). "
            "Cópiala de nuevo desde https://aistudio.google.com/apikey"
        )
    return key


def _client(api_key: str):
    try:
        from google import genai
    except ImportError as exc:  # pragma: no cover
        raise GeminiError(
            "Falta el paquete google-genai. Instálalo con: pip install google-genai"
        ) from exc
    return genai.Client(api_key=_clean_key(api_key))


def _friendly(exc: Exception) -> str:
    raw = str(exc)
    low = raw.lower()

    if "api key" in low or "api_key_invalid" in low or "unauthenticated" in low:
        return (
            "Gemini rechazó la API key. Verifica que esté activa y sin espacios en "
            "https://aistudio.google.com/apikey"
        )
    if "resource_exhausted" in low or "quota" in low or "429" in low:
        return (
            "Se agotó la cuota gratuita de Gemini por ahora (límite de peticiones por "
            "minuto). Espera 1-2 minutos y vuelve a intentar, o usa el modelo "
            "'gemini-2.5-flash-lite'."
        )
    if "not found" in low or "404" in low or "is not supported" in low:
        return (
            "El modelo seleccionado no está disponible para tu cuenta. "
            "Prueba con 'gemini-2.5-flash'."
        )
    if "safety" in low or "blocked" in low:
        return "La respuesta fue bloqueada por los filtros de seguridad de Gemini. Reformula la idea."
    if "deadline" in low or "timeout" in low or "timed out" in low:
        return "Gemini tardó demasiado en responder. Inténtalo otra vez."
    if "503" in low or "unavailable" in low:
        return "Los servidores de Gemini están saturados. Reintenta en unos segundos."
    return f"Error al hablar con Gemini: {raw[:400]}"


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    # Recorta a las llaves externas si el modelo añadió texto extra
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    return text.strip()


def _truncated(resp) -> bool:
    try:
        reason = str(resp.candidates[0].finish_reason)
        return "MAX_TOKENS" in reason
    except Exception:
        return False


def _generate_structured(
    api_key: str,
    model: str,
    system: str,
    user: str,
    schema: Type[T],
    *,
    temperature: float = 0.4,
    max_tokens: int = 24576,
    retries: int = 2,
) -> T:
    from google.genai import types

    client = _client(api_key)
    last: Optional[Exception] = None
    use_schema = True

    for attempt in range(retries + 1):
        try:
            kwargs = dict(
                system_instruction=system,
                response_mime_type="application/json",
                temperature=temperature,
                max_output_tokens=max_tokens,
            )
            contents = user
            if use_schema:
                kwargs["response_schema"] = schema
            else:
                # Modo de respaldo: se describe el esquema en el propio prompt.
                contents = (
                    f"{user}\n\nResponde SOLO con un JSON válido que cumpla exactamente "
                    f"este esquema:\n{json.dumps(schema.model_json_schema(), ensure_ascii=False)}"
                )

            resp = client.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(**kwargs),
            )
            if _truncated(resp):
                raise GeminiError(
                    "La respuesta quedó truncada por longitud. Reduce el alcance del "
                    "proyecto o usa 'gemini-2.5-pro'."
                )

            parsed = getattr(resp, "parsed", None)
            if isinstance(parsed, schema):
                return parsed

            text = (resp.text or "").strip()
            if not text:
                raise GeminiError("Gemini devolvió una respuesta vacía. Reintenta.")

            try:
                return schema.model_validate_json(_strip_fences(text))
            except Exception:
                return schema.model_validate(json.loads(_strip_fences(text)))

        except GeminiError:
            raise
        except Exception as exc:  # noqa: BLE001
            last = exc
            msg = str(exc).lower()
            if "api key" in msg or "api_key_invalid" in msg or "unauthenticated" in msg:
                raise GeminiError(_friendly(exc)) from exc
            # Si el esquema estructurado no le gusta al modelo, se reintenta sin él.
            if use_schema and ("schema" in msg or "invalid_argument" in msg or "400" in msg):
                use_schema = False
                continue
            recoverable = any(t in msg for t in ("429", "quota", "503", "unavailable", "deadline"))
            if attempt < retries:
                time.sleep(2 + attempt * 3 if recoverable else 1.5)
                continue
            raise GeminiError(_friendly(exc)) from exc

    raise GeminiError(_friendly(last or Exception("error desconocido")))


# --------------------------------------------------------------------------- #
# API pública
# --------------------------------------------------------------------------- #
def design_project(
    api_key: str,
    model: str,
    idea: str,
    *,
    board_preference: str = "Auto (recomienda la mejor relación precio/capacidad)",
    budget: str = "Sin límite definido",
    skill: str = "Principiante",
    constraints: str = "",
    temperature: float = 0.45,
) -> ProjectPlan:
    """Fase 1: idea -> placa, componentes, esquemático, librerías y guía de carga."""
    if not idea or len(idea.strip()) < 8:
        raise GeminiError("Describe tu proyecto con un poco más de detalle (mínimo una frase).")

    user = prompts.build_design_prompt(
        idea,
        board_preference=board_preference,
        budget=budget,
        skill=skill,
        constraints=constraints,
    )
    return _generate_structured(
        api_key,
        model,
        prompts.ARCHITECT_SYSTEM,
        user,
        ProjectPlan,
        temperature=temperature,
        max_tokens=24576,
    )


def generate_firmware(
    api_key: str,
    model: str,
    plan: ProjectPlan,
    *,
    comments_language: str = "Español",
    temperature: float = 0.25,
) -> FirmwarePlan:
    """Fase 2: diseño -> código Arduino completo."""
    user = prompts.build_firmware_prompt(plan, comments_language=comments_language)
    return _generate_structured(
        api_key,
        model,
        prompts.FIRMWARE_SYSTEM,
        user,
        FirmwarePlan,
        temperature=temperature,
        max_tokens=32768,
    )


def list_models(api_key: str) -> List[str]:
    """Devuelve los modelos disponibles que generan contenido."""
    client = _client(api_key)
    names: List[str] = []
    try:
        for m in client.models.list():
            name = getattr(m, "name", "") or ""
            actions = getattr(m, "supported_actions", None) or getattr(m, "supported_generation_methods", None) or []
            if name.startswith("models/"):
                name = name.split("/", 1)[1]
            if "gemini" not in name:
                continue
            if actions and "generateContent" not in actions:
                continue
            names.append(name)
    except Exception as exc:  # noqa: BLE001
        raise GeminiError(_friendly(exc)) from exc
    return sorted(set(names))


def ping(api_key: str, model: str) -> str:
    """Prueba mínima de conectividad. Devuelve el texto de respuesta."""
    from google.genai import types

    client = _client(api_key)
    try:
        resp = client.models.generate_content(
            model=model,
            contents="Responde solo con la palabra: listo",
            config=types.GenerateContentConfig(temperature=0, max_output_tokens=20),
        )
        return (resp.text or "").strip()
    except Exception as exc:  # noqa: BLE001
        raise GeminiError(_friendly(exc)) from exc
