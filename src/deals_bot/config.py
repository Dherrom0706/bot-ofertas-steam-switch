"""Lectura mínima de un archivo .env local, sin dependencias.

Las variables del entorno real mandan sobre el archivo. El .env vive
fuera de Git: ahí van las claves personales y nunca deben subirse.
"""

from __future__ import annotations

import os
from pathlib import Path


def load_env(path: Path) -> dict[str, str]:
    """Lee pares CLAVE=valor de un .env; si no existe, diccionario vacío."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.strip()
        value = value.strip().strip('"').strip("'")
        if name:
            values[name] = value
    return values


def get_setting(name: str, env_file: Path) -> str:
    """Valor desde el entorno real o, si falta, desde el .env local."""
    return os.environ.get(name) or load_env(env_file).get(name, "")
