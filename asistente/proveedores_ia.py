# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""Lista de servicios de inteligencia artificial (preparación para la versión 0.3).

En la 0.2.3 solo se elige el servicio, el modelo y la clave (que se guarda
cifrada con credenciales.py). La conexión real y los niveles de permiso se
programan en la versión 0.3: todavía no se envía nada a ningún servicio.

Los precios cambian seguido: los textos de "costo" son orientativos, de
diciembre de 2026 (ver version-0.2.3.md).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Proveedor:
    clave: str
    nombre: str
    descripcion: str
    costo: str
    direccion: str = ""        # dirección base de la API
    formato: str = "openai"    # openai, anthropic, gemini o local
    necesita_clave: bool = True
    pagina_claves: str = ""    # dónde se crea la clave


PROVEEDORES = [
    Proveedor("ninguna", "Ninguna", "No conectar ninguna inteligencia artificial.", "", necesita_clave=False),
    Proveedor("deepseek", "DeepSeek (China)",
              "Modelos DeepSeek. Usa el mismo formato que OpenAI.",
              "De pago por uso, muy barato.",
              "https://api.deepseek.com", pagina_claves="https://platform.deepseek.com/api_keys"),
    Proveedor("huggingface", "Hugging Face (Inference Providers)",
              "Acceso a cientos de modelos abiertos.",
              "Cuenta gratuita con créditos mensuales muy pequeños (unos 0,10 dólares). "
              "Cuenta PRO de 9 dólares al mes con 2 dólares de crédito, y pago por uso.",
              "https://router.huggingface.co/v1", pagina_claves="https://huggingface.co/settings/tokens"),
    Proveedor("openrouter", "OpenRouter",
              "Un solo servicio para muchos modelos de distintas empresas.",
              "Algunos modelos gratuitos con límites; el resto, pago por uso.",
              "https://openrouter.ai/api/v1", pagina_claves="https://openrouter.ai/keys"),
    Proveedor("groq", "Groq", "Modelos abiertos, muy rápidos.",
              "Nivel gratuito con límites; pago por uso.",
              "https://api.groq.com/openai/v1", pagina_claves="https://console.groq.com/keys"),
    Proveedor("gemini", "Google Gemini", "Modelos Gemini de Google.",
              "Nivel gratuito con límites; pago por uso.",
              "https://generativelanguage.googleapis.com/v1beta", formato="gemini",
              pagina_claves="https://aistudio.google.com/apikey"),
    Proveedor("mistral", "Mistral (Francia)", "Modelos de Mistral AI.",
              "Nivel gratuito para probar; pago por uso.",
              "https://api.mistral.ai/v1", pagina_claves="https://console.mistral.ai/api-keys"),
    Proveedor("claude", "Anthropic (Claude)", "Modelos Claude de Anthropic.",
              "De pago por uso.",
              "https://api.anthropic.com/v1", formato="anthropic",
              pagina_claves="https://console.anthropic.com/settings/keys"),
    Proveedor("openai", "OpenAI", "Modelos de OpenAI.", "De pago por uso.",
              "https://api.openai.com/v1", pagina_claves="https://platform.openai.com/api-keys"),
    Proveedor("compatible", "Otro servicio compatible con el formato de OpenAI",
              "Cualquier servicio que use el formato de OpenAI: escribe su dirección.",
              "Depende del servicio."),
    Proveedor("ollama", "Ollama (modelo local en este equipo)",
              "Modelos abiertos que corren en tu computador, sin internet. En este equipo serían lentos.",
              "Gratis.", "http://localhost:11434/v1", formato="local", necesita_clave=False),
    Proveedor("lmstudio", "LM Studio (modelo local en este equipo)",
              "Modelos abiertos que corren en tu computador, sin internet. En este equipo serían lentos.",
              "Gratis.", "http://localhost:1234/v1", formato="local", necesita_clave=False),
]

POR_CLAVE = {p.clave: p for p in PROVEEDORES}
# Valores de versiones anteriores que se siguen aceptando.
EQUIVALENTES = {"local": "ollama"}


def proveedor(clave):
    return POR_CLAVE.get(EQUIVALENTES.get(clave, clave), PROVEEDORES[0])


def opciones():
    """valor -> texto, para la configuración (incluye los valores antiguos)."""
    textos = {p.clave: p.nombre for p in PROVEEDORES}
    textos["local"] = "Modelo local en este equipo"
    return textos
