# Fase 4A — CV maestro y asistente de candidaturas

Validación local del 25 de noviembre de 2026. Trabajo sin commit ni push. El alcance termina en preparar y copiar una candidatura; el envío se realiza manualmente en el portal original.

## Auditoría y preservación

- Rama inicial `main`; `HEAD` y la referencia local `origin/main` en `dfef137`, cierre de Sprint 3A. Se inspeccionaron ramas, estado y diferencias locales. No se actualizó la referencia remota durante este trabajo.
- Sprint 3B ya estaba implementado sin publicar: 20 archivos modificados y cinco nuevos al comenzar esta fase. Se reutilizaron tracker, migración `0004_application_tracker`, reglas de clasificación y pruebas. Su cierre histórico permanece en `SPRINT_3B_VALIDATION.md`.
- Se leyeron README, ROADMAP, ARCHITECTURE, validaciones anteriores, migraciones, configuración y tests antes de implementar.
- Sin reset, descarte de cambios, commit, push, cambios en otros repositorios ni envío de candidaturas. La configuración privada `.env` se conservó.
- Migración aditiva `0005_master_cv` aplicada a desarrollo y comprobada con `alembic check`. Antes y después se compararon cantidad y huella agregada de cada fila de las seis tablas de usuario preexistentes. Resultado idéntico: 939 ofertas, un perfil, 935 scores, cero preferencias, cero candidaturas y cero eventos. Las dos tablas nuevas quedaron vacías en desarrollo.
- La regresión específica crea una candidatura, notas, borrador de Sprint 3B e historial bajo `0004`, migra a `head` y compara íntegramente los registros. También siguen pasando las preservaciones de Sprints 1, 2 y 3A.

## Funcionalidades utilizables

### CV privado

Desde **Mi perfil → CV maestro privado** se importa un PDF explícitamente. Se almacena en `master_cv` como `BYTEA`, junto con texto, hechos propuestos, revisión, huella y fechas. El volumen PostgreSQL es local; no se crean archivos del CV en el repositorio ni se conserva el nombre del archivo. No hay endpoint de descarga del PDF.

La extracción local usa pypdf 7.1.1 en un proceso hijo con timeout de doce segundos. Acepta hasta 5 MiB, 20 páginas y 50.000 caracteres, exige texto suficiente por página y aplica presupuestos de objetos, filtros y descompresión. Rechaza documentos inválidos, cifrados, sin capa de texto suficiente y con acciones/contenido activo detectado. Los errores del parser no se vuelcan a logs; la respuesta de error es controlada.

Propone nombre, tecnologías y líneas de educación, proyectos, experiencia e idiomas bajo encabezados habituales. Todos los datos comienzan pendientes. La vista previa muestra el texto y permite comparar el perfil confirmado, corregir entradas, agregar o quitar datos, especificar origen académico/personal, remuneración y nivel de idioma, y guardar confirmaciones individuales. La procedencia original y la fecha se conservan. El perfil anterior no se sobrescribe ni se necesita modificar un PDF para usar el tracker o las plantillas del perfil.

Reemplazar o eliminar borra el documento anterior, texto, hechos y las versiones de candidatura vinculadas a esa revisión, incluidas las editadas o aprobadas. La interfaz explica este alcance; eliminar requiere una segunda acción de confirmación. Se preservan perfil, ofertas, seguimiento, notas y borradores originales de Sprint 3B. Las versiones creadas sin CV también permanecen. Las pruebas verifican ausencia de las filas derivadas.

### Compatibilidad y preparación

Dentro de **Mis postulaciones → Preparar candidatura**, el asistente muestra requisitos con evidencia de perfil o CV:

- **Acreditado:** competencia confirmada que coincide con la requerida.
- **Parcialmente cubierto:** tecnología mencionada en un proyecto confirmado, experiencia remunerada insuficiente o nivel de inglés inferior al requerido.
- **Por confirmar:** mención pendiente, requisito ambiguo o datos contradictorios.
- **Sin evidencia:** falta una declaración confirmada pertinente.

La comparación reutiliza el componente técnico del matching existente, sin modificar sus scores persistidos. Los proyectos se presentan por separado; sus fechas, números o menciones del CV no se transforman en años profesionales. Los años IT remunerados provienen exclusivamente del perfil declarado. Niveles de inglés confirmados diferentes se señalan como conflicto; no se elige el mayor ni se permite aprobar una versión hasta revisarlo. Los restantes excluyentes conservan revisión manual.

Las plantillas `confirmed-templates-v1` proponen presentación, proyectos relacionados y respuestas frecuentes sobre competencias, antecedentes e inglés usando hechos confirmados. Se puede editar el texto, guardar hasta 50 versiones por candidatura, aprobar explícitamente una versión guardada, copiar y abrir la oferta original. Editar elimina la aprobación anterior. Los cambios del perfil, CV o aviso invalidan la evidencia de una versión; su texto permanece visible y se necesita una versión nueva para aprobar contra la evidencia actual. No se valida semánticamente lo que el usuario escribe manualmente.

El contrato puro `prepare → PreparationRead` separa las propuestas de su persistencia y admite otro proveedor futuro. Esta fase utiliza únicamente reglas y plantillas locales.

## Controles de privacidad y concurrencia

- La API verifica cliente loopback, host local y origen permitido antes de ejecutar rutas. El frontend rechaza una configuración de API externa antes de enviar datos. Los comandos documentados usan `127.0.0.1`.
- Respuestas privadas con `Cache-Control: no-store` y `X-Content-Type-Options: nosniff`. Sin PDF, texto ni datos del candidato en logs de extracción.
- Sin servicios externos de extracción o generación, OCR, LLMs, tokens ni credenciales de portales. No se navegan ni envían formularios automáticamente.
- Upload de bytes PDF, sin rutas o nombres de archivo del cliente utilizados para almacenamiento. Formato, tamaño y contenido se validan en backend.
- Reemplazo, revisión, borrado y escritura de versiones comparten un advisory lock PostgreSQL. `If-Match`, revisión, huella de evidencia y `expected_updated_at` evitan reemplazos o ediciones silenciosas desde pestañas desactualizadas.
- `.env`, `.local/`, `private/`, `data/`, `uploads/`, dumps y artefactos generados están ignorados por Git. Fixtures y capturas de esta fase contienen solamente datos ficticios.
- El borrado es lógico en las tablas activas, comprobado por tests. No constituye borrado forense de páginas, WAL, backups ni copias que el usuario haya creado o pegado en otros campos. PostgreSQL y sus respaldos requieren acceso privado local. No hay autenticación multiusuario ni despliegue público.

## Resultados ejecutados

| Control | Resultado final |
| --- | --- |
| Backend completo, PostgreSQL real aislado | **174 passed**, 26,53 s |
| Frontend completo, Vitest/jsdom | **35 passed**, seis archivos |
| Ruff `check backend scripts` | Aprobado |
| Ruff `format --check backend scripts` | 55 archivos con formato correcto |
| TypeScript strict (`npm run lint`) | Aprobado |
| Prettier (`npm run format:check`) | Aprobado |
| Build producción | Aprobado; JS 282,01 kB / 84,35 kB gzip |
| `pip check` | Sin conflictos |
| `pip-audit` del entorno instalado | Cero vulnerabilidades conocidas; paquete local no publicado omitido por el auditor |
| `npm audit` | Cero vulnerabilidades conocidas |
| Alembic `upgrade → downgrade → upgrade → check` en esquema temporal | Aprobado por integración |
| Alembic desarrollo `upgrade head` y `check` | Revisión `0005_master_cv`, sin operaciones pendientes |
| `git diff --check` | Aprobado |

Las auditorías expresan el estado de sus bases consultadas en esta sesión, no una garantía de ausencia de vulnerabilidades futuras.

Cobertura nueva: extracción y vista previa, tecnologías de Data, confirmación explícita y procedencia, preservación del perfil, PDFs inválidos/encriptados/activos/bombas de descompresión, límites de tamaño y timeout, revisiones desactualizadas, rechazo de evidencia adulterada, origen/host/cliente externos, datos contradictorios, separación de proyectos y años, múltiples versiones, idempotencia, aprobación, edición, conflictos, persistencia y eliminación de derivados. Se ejecutaron también todas las regresiones de Sprint 3B.

### Entorno y comandos reproducibles

Python del virtualenv y Node portable 24.22.2 de `.local/`. Los puertos 8000, 5173 y 5433 estaban ocupados por otros proyectos: se conservaron. La validación usó API 8013, Vite 5174 y PostgreSQL de pruebas 5543, con proyecto Compose `jobhunter-ai-sprint3b-validation`. Los datos visuales se aislaron en otro esquema de pruebas, nunca en desarrollo.

Desde la raíz, para reproducir integración sin tocar los puertos de otros proyectos:

```powershell
$env:TEST_POSTGRES_PORT = '5543'
docker compose -p jobhunter-ai-sprint3b-validation --profile test up -d --wait db-test
```

La URL de pruebas debe apuntar al puerto 5543. Esta sesión la derivó en memoria de la configuración existente, sin imprimir credenciales ni cambiar `.env`. También aisló temporales dentro de `.local/`:

```powershell
@'
import os
from pathlib import Path
from uuid import uuid4
from dotenv import dotenv_values
from sqlalchemy.engine import make_url
import pytest
temporary = Path.cwd() / '.local' / ('phase4a-tests-' + uuid4().hex)
temporary.mkdir(parents=True)
os.environ['TEMP'] = str(temporary)
os.environ['TMP'] = str(temporary)
os.environ['TEST_DATABASE_URL'] = make_url(
    dotenv_values('.env')['TEST_DATABASE_URL']
).set(port=5543).render_as_string(hide_password=False)
raise SystemExit(pytest.main([
    'backend', '-q', '-p', 'no:cacheprovider',
    '--basetemp', str(temporary / 'pytest'), '--tb=short',
]))
'@ | .\.venv\Scripts\python.exe -B -X utf8 -

.\.venv\Scripts\python.exe -m ruff check backend scripts
.\.venv\Scripts\python.exe -m ruff format --check backend scripts
.\.venv\Scripts\python.exe -m pip check
```

Frontend, desde la raíz:

```powershell
$env:Path = "$PWD\.local\node-v24.22.2-win-x64;$env:Path"
cd frontend
npm.cmd test -- --configLoader native --pool threads
npm.cmd run lint
npm.cmd run format:check
npm.cmd run build -- --configLoader native
npm.cmd audit
```

Se usaron `configLoader native` y pool de threads para evitar restricciones de creación de procesos de la herramienta en Windows. Las operaciones que necesitaron acceso a Docker, PostgreSQL, temporales o auditorías de red se ejecutaron con permisos aprobados. No se deshabilitaron controles de permisos.

Al cerrar se detuvieron la API/Vite de demostración y el contenedor de pruebas propio. Se eliminó únicamente el esquema ficticio de revisión visual. La base de desarrollo quedó en `0005_master_cv`, con sus cantidades anteriores y sin CVs ni versiones ficticias.

## Revisión visual

Se utilizó un PDF generado de una persona ficticia, un perfil mínimo y una vacante ficticia. Con el navegador sobre Vite y FastAPI reales se verificaron:

1. Vista de CV importado con sus ocho datos inicialmente pendientes, texto y comparación con perfil.
2. Confirmación individual de nombre, Python y proyecto; clasificación del proyecto como académico y guardado desde la interfaz.
3. Python acreditado, SQL parcialmente respaldado por proyecto, cero años IT remunerados frente a un año requerido e inglés básico frente al intermedio requerido.
4. Preparación, edición, guardado, revisión humana, aprobación y copia de una versión. Segunda versión y persistencia de ambas tras recargar.
5. Escritorio y viewport móvil 390 × 844; sin desborde horizontal observado.

Capturas locales ignoradas por Git: `.local/phase4a-desktop.jpg` y `.local/phase4a-mobile.jpg`. No contienen datos reales.

**Limitación:** el selector de archivos de la herramienta de navegador falló con `unknown or expired node_repl continuation`. No se completó visualmente la selección del PDF desde el sistema operativo. Se importó el mismo PDF ficticio mediante HTTP real para continuar los pasos independientes. El contrato del upload está cubierto por tests de frontend con `File` y por integración backend con extracción real, pero esa interacción del selector requiere comprobación manual. No se sustituyó por una afirmación de validación visual completa del upload.

## Prueba manual con el CV del usuario

1. Instalar dependencias y aplicar migraciones con los comandos de README. Para esta copia usar los puertos alternativos 8013/5174 indicados allí; la base de desarrollo conserva sus datos.
2. Entrar en **Mi perfil → CV maestro privado**, elegir el PDF y pulsar **Importar PDF**. Comprobar vista previa, procedencia y comparación con el perfil. Un PDF rechazado debe dejar intacto el anterior.
3. Corregir lecturas aproximadas, clasificar proyectos/trabajos/idiomas y confirmar solamente datos verdaderos. Guardar revisión y recargar; comprobar persistencia y que el perfil original conserve sus declaraciones.
4. Guardar una oferta como candidata. Abrir **Preparar candidatura**, leer el aviso y **Requisitos con evidencia**. Revisar especialmente inglés, experiencia y requisitos sin evidencia.
5. Preparar una presentación, editarla, guardar una versión, revisar el texto y aprobar. Copiarla y guardar otra versión. Recargar y comprobar ambas. Editar una aprobada debe dejarla pendiente de aprobación.
6. Abrir **Oferta original** solamente cuando se quiera continuar manualmente. Registrar estado, fecha, notas y próxima acción en el tracker; guardar una candidata no registra una postulación realizada.
7. Opcional, con un CV de prueba: eliminarlo mediante las dos acciones de confirmación y comprobar que desaparecen su texto y versiones vinculadas, conservándose seguimiento y notas. Reemplazar tiene el mismo alcance de eliminación de derivados.

## Límites y trabajo posterior

La extracción es heurística y exige revisión; no interpreta de forma fiable todos los diseños, tablas o columnas y no tiene OCR. El vocabulario de tecnologías y los encabezados son acotados; pueden agregarse datos manualmente en la revisión. La comparación del perfil y CV es visible, pero no fusiona automáticamente entidades ni resuelve contradicciones semánticas generales. La detección automática de conflicto implementada se centra en niveles de inglés.

Las plantillas generan propuestas respaldadas por confirmaciones, no una verificación externa del CV ni de las afirmaciones manuales. Los demás requisitos de la oferta necesitan revisión humana. La extensión a otros generadores queda preparada en el contrato, sin proveedor externo implementado. No se avanzó a envíos automáticos, navegación de portales, generación de PDFs personalizados ni otra fase.
