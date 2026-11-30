# Evidencias de mi práctica

## Identificación

- **Nombre/equipo:** David Moreno Vituri
- **Fecha y Python usado:** 30/11/2026 · Python 3.12 (`.venv` aislado de 64 bits: Python 3.12.10)
- **Declaración de datos:** Todos los datos utilizados (`data/training.csv` y `data/incidents.csv`) son exclusivamente sintéticos; el sistema no contiene secretos ni ejecuta acciones bancarias materiales.

## Comprobaciones reales

| Comando o escenario | Resultado obtenido | Archivo o prueba que lo demuestra |
|---|---|---|
| `.\.venv\Scripts\python.exe -m pytest -q` | `18 passed, 1 warning in 0.07s` (12 pruebas base + 6 casos límite/negativos añadidos) | `tests/test_lab.py` |
| `.\.venv\Scripts\python.exe -m frc_incidents.cli --training data/training.csv --input data/incidents.csv --output output/predictions.json` | `Procesadas 3 incidencias sintéticas -> output/predictions.json` (genera array JSON UTF-8 con 3 objetos válidos y sus 5 claves) | `src/frc_incidents/cli.py` y `output/predictions.json` |
| Carga de dataset incluido con `IncidentCsvRepository().load('data/incidents.csv')` | Lista de `3` instancias inmutables `Incident` con conversión estricta de `float` y `bool` | `src/frc_incidents/repositories.py` |
| Prueba de límites de prioridad (`999.99`, `1000`, `9999.99`, `10000`, y `urgent=True` con `5.0` EUR) | `LOW`, `MEDIUM`, `MEDIUM`, `HIGH`, `HIGH` respectivamente (`5 passed`) | `tests/test_lab.py::test_priority_policy_boundaries` |

## Casos positivos y negativos

- **Caso positivo (extremo a extremo):**
  - *Entrada:* `Incident("INC-2", "Transferencia internacional sospechosa", 12000.0, True)`
  - *Resultado observado:* Objeto `Prediction` con categoría sugerida por Naive Bayes (`transfer_risk`), confianza en `[0, 1]`, `priority="HIGH"` y `explanation` indicando categoría, confianza, prioridad `HIGH`, importe y urgencia.
  - *Explicación:* Supera las invariantes de `Incident`, el clasificador evalúa solo el texto y `PriorityPolicy` asigna `HIGH` por urgencia e importe $\ge 10.000$ EUR.
- **Caso negativo 1 (dominio - importe negativo, ID vacío o descripción corta):**
  - *Entrada:* `Incident("INC-X", "Descripción válida", -1, False)` / `Incident("   ", "Descripción suficientemente larga", 100.0, False)` / `Incident("INC-X", "Corta", 100.0, False)`
  - *Resultado observado:* Lanza `DomainValidationError` antes de entrar al servicio o clasificador.
  - *Explicación:* `Incident.__post_init__` actúa como frontera de dominio e impide estados inválidos (`amount_eur < 0`, `incident_id` vacío tras `strip()` o descripción con menos de 10 caracteres).
- **Caso negativo 2 (adaptador CSV - booleano inválido):**
  - *Entrada:* Fila CSV con `urgent = "yes"`.
  - *Resultado observado:* Lanza `ValueError("urgent debe ser true o false")`.
  - *Explicación:* `_as_bool` evita usar `bool(cadena)` (que devolvería `True` para `"false"` o `"yes"`) y exige explícitamente `"true"` o `"false"`.
- **Caso negativo 3 (contrato de salida `Prediction`):**
  - *Entrada:* `Prediction("INC-X", "transfer_risk", 1.1, "HIGH", "Explicación")` o con prioridad `"URGENT"`.
  - *Resultado observado:* Lanza `DomainValidationError` indicando fallo en `confidence` o `priority`.
  - *Explicación:* Garantiza que ninguna predicción exportada tenga probabilidades fuera de `[0, 1]` ni prioridades ajenas a `{"LOW", "MEDIUM", "HIGH"}`.

## Decisiones y limitaciones

- **Decisión 1 y motivo (Separación entre `category` probabilística y `priority` determinista):** La categoría (`card_fraud`, `transfer_risk`, `kyc_review`) la infiere el modelo Naive Bayes a partir del texto mediante el protocolo `Classifier`, mientras que la prioridad (`LOW`, `MEDIUM`, `HIGH`) se calcula en `PriorityPolicy` con reglas explícitas de negocio sobre `urgent` y `amount_eur`. Así evitamos que un modelo estadístico oculte criterios operativos auditables en banca.
- **Decisión 2 y motivo (Inmutabilidad e invariantes en `__post_init__` + inyección de dependencias):** Mantener `@dataclass(frozen=True)` en `Incident` y `Prediction` asegura que una incidencia validada no pueda mutar su importe o urgencia entre la clasificación y la priorización. Además, inyectar `Classifier` (vía `Protocol`) y `PriorityPolicy` en `IncidentClassificationService` desacopla la lógica de negocio del algoritmo concreto y del formato CSV/JSON.
- **Limitación y papel humano:** El clasificador Naive Bayes proporcionado trabaja con una bolsa de palabras simple entrenada sobre un conjunto sintético muy reducido (sensible a vocabulario no visto y sin comprensión contextual profunda). El sistema es estrictamente una herramienta de apoyo para ordenar la bandeja de trabajo: **no toma decisiones automáticas ni ejecuta bloqueos u operaciones bancarias**, recayendo siempre la revisión y decisión final en un analista humano de FRC.

## Ayuda consultada y comprensión

- **Ayuda consultada y verificación:** Se utilizó asistencia guiada de IA (Gemini) como acompañamiento para resolver problemas de versión de entorno en Windows (`Python 3.15` vs requisito `<3.13,>=3.11` con `Python 3.12`), repasar la sintaxis de `__post_init__` y contrastar la cobertura de pruebas frente a la rúbrica. Cada bloque fue verificado ejecutando `pytest` (18 tests en verde) y comprobando manualmente la salida del CLI en `output/predictions.json`.
- **Recorrido de una entrada con mis propias palabras:**
  1. El comando `cli.py` recibe las rutas por consola y pide a `TrainingCsvRepository` cargar `data/training.csv` para entrenar una instancia de `ProvidedNaiveBayesClassifier` mediante `.fit()`.
  2. `IncidentCsvRepository.load()` abre `data/incidents.csv` en UTF-8 con `csv.DictReader`, convierte `amount_eur` a `float` y `urgent` a `bool` con `_as_bool()`, e instancia objetos `Incident`.
  3. Al crearse cada `Incident`, su `__post_init__` valida que el ID no esté vacío, la descripción tenga al menos 10 caracteres y el importe no sea negativo (ni booleano/NaN). Si algo falla, corta el flujo con `DomainValidationError`.
  4. `IncidentClassificationService.classify_all()` recorre las incidencias: para cada una pide `(category, confidence)` a `classifier.predict(incident.description)`, calcula `priority` con `PriorityPolicy.calculate(incident)` (donde `urgent` o `>= 10.000` da `HIGH`, `>= 1.000` da `MEDIUM` y `< 1.000` da `LOW`) y construye un objeto `Prediction` inmutable con una frase explicativa trazable (validando a su vez confianza en `[0, 1]` y prioridad válida).
  5. Finalmente, `JsonPredictionWriter.write()` crea la carpeta de destino si no existe, transforma las dataclasses con `asdict()` y guarda el JSON indentado para que un analista humano lo revise.

## Autoevaluación

| Área / Subcriterio de `RUBRICA.md` | Puntos solicitados | Evidencia localizable |
|---|---:|---|
| **Dominio:** `Incident` y `Prediction` son dataclasses congeladas | 4 / 4 | `src/frc_incidents/domain.py` (`@dataclass(frozen=True)`) |
| **Dominio:** Rechaza ID vacío y descripción < 10 caracteres | 4 / 4 | `domain.py` y `tests/test_lab.py::test_incident_rejects_empty_id_and_short_description` |
| **Dominio:** Rechaza importe negativo | 4 / 4 | `domain.py` y `tests/test_lab.py::test_incident_rejects_negative_amount` |
| **Dominio:** Rechaza confianza fuera de `[0,1]` y prioridad desconocida | 3 / 3 | `domain.py` y `tests/test_lab.py::test_prediction_rejects_invalid_confidence_and_priority` |
| **Lectura CSV:** Carga tres `Incident` tipados desde `incidents.csv` | 5 / 5 | `src/frc_incidents/repositories.py` y `test_cli_processes_all_incidents` |
| **Lectura CSV:** Valida `urgent` y convierte `false` a `False` sin `bool(cadena)` | 5 / 5 | `repositories.py` (`_as_bool`) y `test_csv_repository_rejects_invalid_urgent` |
| **Lectura CSV:** Carga pares de entrenamiento y conserva validaciones de dominio | 5 / 5 | `repositories.py` (`TrainingCsvRepository.load` + `Incident(...)`) |
| **Clasificador:** Usa `fit` y `predict` sin reimplementar Naive Bayes | 5 / 5 | `classifier.py` intacto, integrado en `service.py` y `cli.py` |
| **Clasificador:** Conserva categoría no vacía y confianza válida | 5 / 5 | `tests/test_lab.py::test_classifier_tokenizes_and_predicts` |
| **Política:** Urgencia o importe $\ge 10.000$ da `HIGH` | 5 / 5 | `src/frc_incidents/service.py` (`PriorityPolicy.calculate`) |
| **Política:** Entre `1.000` y `< 10.000` sin urgencia da `MEDIUM`; `< 1.000` da `LOW` | 5 / 5 | `service.py` y `tests/test_lab.py::test_priority_policy` |
| **Política:** Demuestra `999,99` / `1.000` / `9.999,99` / `10.000` y urgente con importe bajo | 5 / 5 | `tests/test_lab.py::test_priority_policy_boundaries` |
| **Servicio:** Recibe dependencias y delega categoría y prioridad | 5 / 5 | `service.py` (`IncidentClassificationService.__init__` y `classify`) |
| **Servicio:** Conserva identificador, orden y número de entradas | 5 / 5 | `service.py` (`classify_all`) y `test_cli_processes_all_incidents` |
| **Servicio:** Cada predicción incluye explicación coherente con sus campos | 5 / 5 | `service.py` (`classify`) y `test_service_returns_explained_prediction` |
| **Exportación y CLI:** CLI procesa los 3 registros desde las rutas indicadas | 5 / 5 | Ejecución real del CLI y `test_cli_processes_all_incidents` |
| **Exportación y CLI:** JSON UTF-8 válido con todos los campos y carpeta creada | 5 / 5 | `service.py` (`JsonPredictionWriter`) y `test_json_writer_exports_valid_json` |
| **Pruebas:** La suite proporcionada pasa sin desactivar aserciones | 5 / 5 | `pytest -q` -> `18 passed` (los 12 casos originales intactos) |
| **Pruebas:** Evidencia de límites y del rechazo de `urgent` inválido | 5 / 5 | `test_priority_policy_boundaries` y `test_csv_repository_rejects_invalid_urgent` |
| **Comprensión:** Explica categoría frente a prioridad y una invariante | 4 / 4 | Secciones *Casos positivos/negativos* y *Decisiones* de este documento |
| **Comprensión:** Registra comandos, resultados reales y ayuda consultada | 3 / 3 | Secciones *Comprobaciones reales* y *Ayuda consultada* de este documento |
| **Comprensión:** Declara datos sintéticos, limitación y decisión humana | 3 / 3 | Secciones *Identificación* y *Decisiones y limitaciones* de este documento |
| **TOTAL SOLICITADO** | **100 / 100** | Sin errores críticos aplicables |