# Validación de Sprint 3B

## Reanudación y cierre local del 25 de noviembre de 2026

Se encontró `main` en `dfef137`, con la referencia local `origin/main` en el mismo commit y una única rama local. Sprint 3B ya estaba en el árbol de trabajo, con archivos modificados y archivos nuevos sin seguimiento. Se reutilizó ese trabajo. Este cierre sigue pendiente de commit y publicación.

- La revisión agregó `argentina-v1.3`. Una exigencia de inglés intermedio requiere un nivel confirmado suficiente para priorizar. Inglés básico, pendiente, desconocido y ausencia de perfil quedan para revisión. La preparación muestra el nivel declarado de cada idioma confirmado.
- Se agregó un control de versión al guardar candidaturas. Si otra pestaña guardó una edición posterior, la API devuelve 409 y el formulario conserva el texto local. Reintentar un cambio que ya está aplicado conserva el historial.
- La validación final comprende **157 tests backend y 28 frontend**, Ruff, formato, TypeScript y build. La integración usa PostgreSQL 17 y comprueba migraciones desde cero, reversibilidad y preservación desde Sprint 3A. El entorno restringido requirió temporales de pytest dentro del repositorio y Vitest con `--configLoader native --pool threads`. Vite compiló con `--configLoader native`.
- Se comprobó `upgrade head` y `alembic check` en la base local, que ya tenía `0004_application_tracker`. Se compararon conteos y huellas de todas las filas, con igualdad para 939 ofertas, un perfil, 935 scores y tablas vacías de preferencias y candidaturas.
- Luego se ejecutó `scripts/setup_profile.py --reclassify-only` para aplicar las reglas actuales a las 939 ofertas locales. Otra comparación de huellas comprobó la preservación de sus campos originales y de todas las filas de perfil, preferencias, scores, candidaturas e historial. Cambiaron únicamente los campos derivados de clasificación.
- `npm audit` informó cero vulnerabilidades. `pip-audit` identificó CVE-2026-126360 en `opentelemetry-api` 1.45.1, dependencia de FastAPI. Se actualizó a 1.45.2 en el entorno virtual y en `backend/constraints.txt`. `pip check` y la repetición de la auditoría pasaron. El paquete propio `jobhunter-api` se omite de PyPI por ser local.
- Se verificó el flujo con React, FastAPI y PostgreSQL reales y datos ficticios. Incluyó guardar una oferta, coincidencia Python confirmada, SQL pendiente, inglés básico declarado frente a intermedio requerido, notas, borrador, estado, próxima acción, recarga e historial. Se probó el conflicto entre dos pestañas y se confirmó que conservaba tanto la nota guardada como el texto local rechazado. Se inspeccionaron escritorio y viewport de 390 × 844, sin desborde horizontal en este último. Las capturas quedan en `.local/sprint3b-20261125-desktop.jpg` y `.local/sprint3b-20261125-mobile.jpg`, ignoradas por Git.

### Fuentes y clasificación revalidadas

Get on Board respondió HTTP 200 en las dos páginas de `junior` (25 y 8 avisos) y la página de `trainee` (4 avisos), con 37 IDs únicos. Solo un aviso declaró Argentina en el campo de países, **Ejecutivo de Onboarding Junior**. La consulta actual no aportó una vacante de los roles técnicos objetivo en Argentina. Se dejó la integración aplazada. El proveedor también exige atribución, enlaces originales y actualización de datos al menos cada 24 horas. [Referencia oficial y condiciones de API](https://www.getonbrd.com/api-doc).

Las respuestas quedan en `.local/getonbrd-20261125-*.json`. Se consultaron únicamente los endpoints públicos de búsqueda. Los parámetros fueron `query=junior` o `query=trainee`, `per_page=25` y las páginas informadas por la API. Esta medición cubre esos resultados y esa fecha.

Se recalcularon los 935 registros históricos de los snapshots de Sprint 3A con `argentina-v1.3`, sin cargar el perfil privado. El total sigue en **83 para revisión y 852 despriorizados**, con cero prioridades argentinas y cero alternativas internacionales confirmadas. La muestra etiquetada de diez avisos y sus métricas de las versiones anteriores se conservan abajo como evidencia histórica.

### Puertos de validación

Los puertos habituales 8000, 5173 y 5433 estaban ocupados. Se inició un contenedor PostgreSQL de pruebas propio mediante `docker compose -p jobhunter-ai-sprint3b-validation`, con `TEST_POSTGRES_PORT=5543`, y la URL de pruebas se ajustó solo en los procesos de validación. La revisión visual usó API 8013 y frontend 5174. El README incluye comandos alternativos para ejecutar JobHunter con esos puertos de interfaz.

Los servidores de demostración se cerraron al terminar y se eliminó únicamente el esquema de datos ficticios creado para esta revisión. Las capturas y las respuestas públicas guardadas localmente siguen disponibles.

## Validación inicial del 4 de noviembre

4 de noviembre de 2026 · America/Buenos_Aires. Base de comparación `dfef137` (Sprint 3A).

## Tracker y perfil

- PostgreSQL 17 de pruebas en un esquema desechable. El ciclo `upgrade head → downgrade base → upgrade head` y `alembic check` pasaron. La prueba de preservación ejercitó el salto de Sprint 3A al nuevo head con datos de ofertas, perfil estructurado, preferencias y scores.
- En la base local de desarrollo se aplicó `0004_application_tracker`. El conteo y la huella de las filas fueron iguales antes y después para 939 ofertas, un perfil y 935 scores. La tabla de preferencias persistidas estaba vacía. `alembic check` pasó. Luego se aplicó `--reclassify-only` a las 939 ofertas con el perfil existente.
- Backend, **150 tests**. Alta, repetición, alias con URL canónica, aviso sin enlace, los siete estados, fecha editable, notas, próxima acción, borrador, errores, historial y preservación de la oferta y el perfil.
- Frontend, **27 tests**. Recorrido desde una oferta hasta registrar manualmente la postulación, plantilla con una competencia confirmada y otra pendiente, error de guardado con reintento, próxima acción, historial y filtro de estado.
- Pasaron Ruff, formato de Ruff, TypeScript, Prettier, build de Vite y `pip check`. `npm audit` informó cero vulnerabilidades. `pip-audit` detectó avisos para el `pip` del entorno virtual (25.0.1); se actualizó localmente a 26.3 y la repetición informó cero vulnerabilidades conocidas. `jobhunter-api` se omitió de la auditoría de PyPI porque es el paquete local.

### Prueba visual

Se usó Chromium integrado con React, FastAPI y PostgreSQL reales, en un esquema aislado con tres ofertas y un perfil ficticios. Se inspeccionaron en escritorio la preparación, el borrador y el historial. Se guardó una oferta desde su tarjeta, se verificó que Python confirmado aparecía en la plantilla y SQL pendiente quedaba sin acreditar, y se cambió a **Lista para postular** con una próxima acción. Tras recargar, el estado y la acción seguían visibles. La revisión del perfil mostró las dos entradas pendientes del ejemplo. La validación visual se acotó al navegador de escritorio y a pantallas locales con datos ficticios. El esquema temporal se eliminó al terminar.

## Clasificación de ofertas

Se tomaron diez registros públicos de los snapshots normalizados de Sprint 3A. La etiqueta manual es positiva cuando hay una pista técnica plausible para una primera experiencia en Argentina que vale la pena investigar, incluso si queda por aclarar inglés o seniority. Se exige ubicación argentina explícita en esta muestra. Se excluyen roles ajenos, otros países y barreras de dominio o experiencia claramente superiores a ese objetivo. La etiqueta mide utilidad para revisión manual.

Se ejecutó `assess` con los mismos textos, ubicaciones, modalidades y parámetros por defecto en ambas versiones, sin perfil personal. Para la métrica binaria, `review_needed`, `argentina_priority` e `international_alternative` predicen que la oferta entra en la bandeja de revisión; `deprioritized` predice que queda fuera. En la tabla, **R** significa revisión y **D**, despriorizada.

| Oferta del snapshot | Etiqueta manual y evidencia resumida | 3A → 3B |
| --- | --- | --- |
| [Sezzle · Marketing Growth Analytics & Operations Intern, Argentina](https://job-boards.greenhouse.io/sezzle/jobs/7977732003) | Sí. Pasantía con consultas SQL, análisis de cohortes y experimentos. Requiere revisar inglés. | D → R |
| [Mutt Data · Data Developer](https://jobs.lever.co/muttdata/50007942-3c59-493c-b2bc-cc269067c3e1) | Sí. Argentina, Python/SQL y experiencia en proyectos de datos/ML. Seniority e inglés por aclarar. | R → R |
| [RYZ Labs · Product Quality & Reliability](https://jobs.lever.co/RyzLabs/339d15f4-0877-4127-ac42-4593620998a9) | No. Rango de 2–4 años en aplicaciones de producción. | R → R |
| [Sezzle · Fraud Data Analyst](https://job-boards.greenhouse.io/sezzle/jobs/7985449003) | No. Antecedentes específicos de fraude y experiencia profesional en tecnologías. | R → R |
| [Sezzle · Junior Software Engineer with Accounting Experience](https://job-boards.greenhouse.io/sezzle/jobs/6668066003) | No. Pide trayectoria contable o de análisis financiero. | R → R |
| [RYZ Labs · AI-First Frontend Software Engineer](https://jobs.lever.co/RyzLabs/34d126be-b8fa-4291-8bc4-924031455850) | No. Desarrollo frontend con experiencia sólida. IA caracteriza el flujo de trabajo. | R → R |
| [Canonical · Graduate Software Engineer](https://job-boards.greenhouse.io/canonical/jobs/8249005) | No para este corte argentino. Graduate y remoto global, con cohorte e inglés profesional. | R → R |
| [Sezzle · AI Engineering Intern, Perú](https://job-boards.greenhouse.io/sezzle/jobs/7906563003) | No para Argentina. Puesto de IA de entrada con ubicación en Perú. | R → R |
| [Sezzle · Compliance Intern](https://job-boards.greenhouse.io/sezzle/jobs/8044506003) | No. Argentina y pasantía, fuera de los roles técnicos objetivo. | D → D |
| [Sezzle · Marketing Growth Analytics & Operations Intern, México](https://job-boards.greenhouse.io/sezzle/jobs/7977733003) | No para Argentina. Control geográfico para el mismo título de Growth Analytics. | D → D |

| Reglas | Verdaderos positivos | Falsos positivos | Falsos negativos | Verdaderos negativos | Precisión | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `argentina-v1.1` | 1 | 6 | 1 | 2 | 14% | 50% |
| `argentina-v1.2` | 2 | 6 | 0 | 2 | 25% | 100% |

Los seis falsos positivos de esta métrica permanecen en revisión por requisitos o geografía. El umbral de prioridad automática produjo cero positivos en ambos cortes. Los diez registros fueron seleccionados deliberadamente y las cifras describen esa muestra histórica, sin inferir cobertura actual ni tasas para todo el mercado. Al recalcular los mismos 935 avisos históricos sin perfil, Growth Analytics Argentina fue el único cambio de categoría. El total pasó de 82 a 83 para revisión y de 853 a 852 despriorizados, con cero prioritarios y cero alternativas internacionales confirmadas en ambas versiones. Los tests sintéticos cubren además IA como herramienta de trabajo frente a ingeniería de IA, y códigos B1/B2 fuera de contexto lingüístico.

## Fuentes adicionales

| Fuente | Verificación | Decisión |
| --- | --- | --- |
| Get on Board | El proveedor documenta búsqueda pública y lectura de empleos sin cuenta. La API pública respondió HTTP 200 a `junior` y `trainee`, con 25 resultados por consulta en primera página (45 IDs únicos entre ambas). Hubo un aviso con Argentina en `countries`, repetido en ambas consultas, de onboarding. También se observaron resultados técnicos junior en Chile. Las dos primeras páginas muestreadas cubren solo parte de las 5 y 3 páginas que informó la API. [Manual oficial](https://www.getonbrd.com/user-manual/get-on-board-s-api) · [Consulta junior](https://www.getonbrd.com/api/v0/search/jobs?query=junior&per_page=25) · [Consulta trainee](https://www.getonbrd.com/api/v0/search/jobs?query=trainee&per_page=25) | Integración aplazada. La muestra confirma acceso técnico pero todavía no aporta una vacante junior de los roles objetivo en Argentina. Para una integración periódica queda medir cobertura y verificar límites y condiciones de almacenamiento. |
| Jooble Argentina | Portal oficial regional y documentación de REST. Requiere una clave regional y tiene un límite para el plan gratuito. La evaluación llegó hasta la documentación pública, sin resultados autenticados. [Portal API Argentina](https://ar.jooble.org/api/about) · [Documentación oficial](https://jooblehelpcenter.freshdesk.com/es/support/solutions/articles/60001448238-documentaci%C3%B3n-de-la-rest-api) | Integración aplazada hasta poder validar cobertura y condiciones de uso. |

Las consultas fueron de solo lectura y usaron datos públicos de ofertas. El conjunto de conectores permanece en Greenhouse, Lever y Ashby. La preparación y las pruebas de candidaturas usaron exclusivamente el entorno local.
