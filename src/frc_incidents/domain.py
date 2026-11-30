"""Entidades de dominio e invariantes del Lab 1.

Una entidad de dominio representa información relevante para el negocio. Las
validaciones viven aquí para que se apliquen igual desde el CSV, el CLI o un
test. En un sistema bancario real, esta capa evita que un dato imposible avance
hasta una clasificación o un informe operativo.
"""

import math
from dataclasses import dataclass


class DomainValidationError(ValueError):
    """Indica que un dato de dominio no cumple las reglas mínimas."""


@dataclass(frozen=True)
class Incident:
    """Incidencia FRC validada que puede entrar en el clasificador.

    ``frozen=True`` impide cambiar sus campos después de crearla. Así, la misma
    incidencia no puede tener un importe al clasificar y otro al priorizar.
    """

    incident_id: str
    description: str
    amount_eur: float
    urgent: bool

    def __post_init__(self) -> None:
        if not isinstance(self.incident_id, str) or not self.incident_id.strip():
            raise DomainValidationError("incident_id no puede estar vacío")
        if not isinstance(self.description, str) or len(self.description.strip()) < 10:
            raise DomainValidationError("description debe tener al menos 10 caracteres")
        if isinstance(self.amount_eur, bool) or not isinstance(self.amount_eur, (int, float)) or math.isnan(self.amount_eur):
            raise DomainValidationError("amount_eur debe ser un número válido")
        if self.amount_eur < 0:
            raise DomainValidationError("amount_eur no puede ser negativo")
        if not isinstance(self.urgent, bool):
            raise DomainValidationError("urgent debe ser booleano")


@dataclass(frozen=True)
class Prediction:
    """Salida explicada que se entrega para revisión humana."""

    incident_id: str
    category: str
    confidence: float
    priority: str
    explanation: str

    def __post_init__(self) -> None:
        if not isinstance(self.incident_id, str) or not self.incident_id.strip():
            raise DomainValidationError("incident_id no puede estar vacío")
        if not isinstance(self.category, str) or not self.category.strip():
            raise DomainValidationError("category no puede estar vacía")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not (0.0 <= self.confidence <= 1.0):
            raise DomainValidationError("confidence debe estar entre 0 y 1")
        if self.priority not in {"LOW", "MEDIUM", "HIGH"}:
            raise DomainValidationError("priority debe ser LOW, MEDIUM o HIGH")
        if not isinstance(self.explanation, str) or not self.explanation.strip():
            raise DomainValidationError("explanation no puede estar vacía")
