# ORQENTIVA Technologies · Memoria técnica y guía de defensa

**15 de diciembre de 2026** · Caso práctico con dos barberías ficticias en Costa Rica.

[Presentación de nueve diapositivas](ORQENTIVA-TFM.html). Descarga el HTML y ábrelo en el navegador. Las flechas cambian de diapositiva y N muestra las notas para ensayar. Imprime en horizontal para guardar una copia en PDF.

## Problema y objetivo

Una barbería recibe preguntas sobre cancelaciones mientras coordina citas por mensajes. Si se mezclan políticas de dos locales o se promete un turno ocupado, el cliente obtiene información incorrecta. El objetivo del MVP es que cada negocio gestione su propia agenda y publique sus condiciones, y que el visitante pueda consultar una fuente y confirmar una cita disponible. La evaluación mide comportamiento técnico. No hay datos comerciales para estimar ventas ni ahorro de tiempo.

## Arquitectura y decisiones

| Responsabilidad | Implementación | Razón |
| --- | --- | --- |
| Acceso y roles | React, FastAPI, sesiones revocables y Argon2 en [auth](../app/auth.py) | El servidor comprueba el rol y el negocio incluso si se omite la interfaz. |
| Administración | [Panel global](../frontend/src/components/AdminDashboard.tsx) y [panel de negocio](../frontend/src/components/ClientDashboard.tsx) | El administrador configura negocios y cuentas. El negocio administra su equipo, documentos y disponibilidad. |
| Reservas | [LangGraph](../app/services/chat.py), [API pública](../app/routes/public_booking.py) y [agenda](../app/services/agenda.py) | El grafo prepara una propuesta. La API vuelve a comprobar el turno al confirmar. |
| Conocimiento | [Recuperación](../app/services/knowledge.py), [vectores](../app/embeddings.py) y [generación](../app/llm.py) | Las fuentes proceden de documentos publicados del negocio seleccionado. |
| Persistencia | SQLAlchemy, migraciones Alembic, PostgreSQL y SQLite para la demo | La demo es reproducible. Las comprobaciones de concurrencia requieren PostgreSQL. |

### Dos recorridos que conviene distinguir

**«Quiero un corte con Ana mañana a las 10».** El servicio carga el catálogo. LangGraph ejecuta `understand`, `interpret` y, si ya puede consultar turnos, `availability`. El LLM opcional propone campos y las reglas validan el resultado. Si falta información, el chat pregunta. El navegador mantiene el borrador. Solo después de confirmar envía la propuesta a `POST /book/{business_id}`. La API comprueba disponibilidad, usa una clave de idempotencia para reintentos y devuelve 409 si ya se ocupó el horario.

**«¿Con cuánta anticipación puedo cancelar?».** La consulta se dirige al servicio de conocimiento antes de invocar el grafo de reservas. Con embeddings disponibles se combinan los resultados por palabras y por similitud semántica mediante fusión por rango recíproco. Con LLM se validan los identificadores de las citas y las cifras de la respuesta. Sin LLM se muestran coincidencias literales de la búsqueda por palabras. Si faltan fuentes suficientes, se deriva al negocio. Una cita válida por sí sola no garantiza que la interpretación sea correcta.

## Cambios de esta revisión

- El paso de contacto en modo reserva valida el teléfono o correo localmente, incluso si la dirección contiene una palabra como «pago». Esto no anonimiza mensajes libres escritos en otros pasos. La extracción registra nombres de campos validados y omite sus valores.
- La fusión conserva párrafos de texto distinto aunque coincidan título y posición. Las coincidencias idénticas se combinan.
- El formulario distingue un fallo al consultar horarios de una agenda sin turnos. El resumen final incluye servicio, fecha, hora de Costa Rica y profesional. Se ajustaron los controles estrechos y la paleta azul.
- [Pruebas de regresión](../tests/test_tfm_regressions.py) y [recorrido de navegador](../scripts/check_booking_ui.py).

## Guion de defensa de cinco minutos

| Tiempo | Demostración | Evidencia que debe verse |
| --- | --- | --- |
| 0:00–0:40 | Explicar el riesgo de mezclar dos negocios. | Alfa y Beta con reglas distintas. |
| 0:40–1:30 | Entrar como administrador y después como Alfa en otra sesión. | Cambian las operaciones disponibles. Mostrar el catálogo de Alfa. |
| 1:30–2:25 | Abrir `#reservar/alfa` y `#reservar/beta` y preguntar por cancelaciones. | Fuente con 24 horas en Alfa y 48 en Beta. Señalar el título y el párrafo. |
| 2:25–3:40 | Solicitar un corte con Ana para mañana, completar los datos ficticios y revisar la propuesta. | Antes de confirmar, la agenda sigue libre. Tras confirmar, se ve la cita en Alfa. |
| 3:40–4:25 | Intentar el mismo turno desde una segunda ventana que ya lo tuviera seleccionado. | La API rechaza el conflicto y permite escoger otro turno. |
| 4:25–5:00 | Mostrar resultados de pruebas y explicar los límites. | Separar pruebas simuladas, navegador y base de datos. |

Para preparar la demo, seguir la [guía de ejecución](../README.md#demostración-aislada-para-el-evaluador). Usar datos ficticios y una base nueva. El guion propone acciones para la exposición, incluidas algunas manuales.

## Evidencia de la revisión inicial

| Comprobación | Resultado | Registro |
| --- | --- | --- |
| Python 3.13 | 260 pruebas aprobadas, incluidas 4 regresiones nuevas | [Tests · 4288320](https://github.com/Ciscojes/orqentiva-technologies/actions/runs/49682777622) |
| React y TypeScript | Compilación de producción y oxlint aprobados | [Frontend](https://github.com/Ciscojes/orqentiva-technologies/actions/runs/49682777622/job/153036204281) |
| PostgreSQL temporal | Migraciones, roles, concurrencia, aislamiento, reintentos, documentos y reversión aprobados | [Integración · 4075999](https://github.com/Ciscojes/orqentiva-technologies/actions/runs/49682608643) |
| Chrome de escritorio | 1440 × 900, Alfa, 24 horas, cita confirmada con Ana | [Recorrido](https://github.com/Ciscojes/orqentiva-technologies/actions/runs/49682608643) |
| Chrome con ancho móvil | 390 × 844, Beta, 48 horas, cita confirmada con Luis | [Recorrido](https://github.com/Ciscojes/orqentiva-technologies/actions/runs/49682608643) |

Se midió el ancho del documento en inicio, política, selección de turno, confirmación y los dos paneles para cada resolución. Las doce mediciones dieron cero píxeles de desbordamiento horizontal. El recorrido consulta políticas por chat y reserva por formulario. El flujo conversacional de propuesta y confirmación se comprueba por API. La vista móvil representa el tamaño de pantalla en Chrome de escritorio.

### Reproducción

La [automatización](../.github/workflows/tfm-ui.yml) prepara la demo desde cero en un entorno temporal, compila la interfaz y ejecuta FastAPI únicamente en 127.0.0.1. Requiere Chrome y Playwright. El script genera PNG locales en `evidence/`. No ejecutarlo contra una base habitual. La integración PostgreSQL crea su propio clúster y lo detiene al terminar.

## Validación complementaria del 15 de diciembre

Versión `3414283`. Datos ficticios y servicios temporales en la máquina de pruebas.

| Prueba | Resultado |
| --- | --- |
| [Python y frontend](https://github.com/Ciscojes/orqentiva-technologies/actions/runs/49692650067) | 261 pruebas aprobadas, compilación y lint correctos. |
| [Chrome y WebKit](https://github.com/Ciscojes/orqentiva-technologies/actions/runs/49692650061) | Seis vistas en dos tamaños por motor. Cero infracciones detectadas por las reglas seleccionadas de axe-core y cero desbordamientos horizontales. PostgreSQL temporal superó las pruebas. |
| [Safari 27.2 en macOS](https://github.com/Ciscojes/orqentiva-technologies/actions/runs/49692263191) | Portada, ancho, cambio al inglés y apertura del formulario de acceso. Esta prueba estática no inició sesión ni creó reservas. |
| [MiniLM y Qwen 2.5](https://github.com/Ciscojes/orqentiva-technologies/actions/runs/49692650078) | La búsqueda híbrida incluyó la fuente en 32 de 32 casos con contexto amplio y en 26 de 32 con cuatro párrafos. El modelo citó la fuente y respetó los dos plazos en pruebas separadas con párrafos conocidos. |

En la [primera extracción](https://github.com/Ciscojes/orqentiva-technologies/actions/runs/49692263033) Qwen 2.5 de 1.500 millones de parámetros propuso «Corte» como nombre del cliente. La validación ahora descarta nombres inferidos iguales a un servicio o profesional. El cliente puede indicar su nombre en el paso correspondiente. Al repetir la prueba el modelo conservó servicio, profesional y hora. Las reglas completaron la fecha. El ensayo en CPU permitió 90 segundos por llamada. La aplicación conserva 8 segundos. La prueba no mide latencia de producción ni valida al proveedor configurado en el equipo del usuario.

Axe detectó un contraste de 4,2 a 1 en el párrafo de presentación de la empresa. Se oscureció el texto. El recorrido comprueba el enlace para saltar al contenido y el uso de Enter y Escape en el menú estrecho. La revisión automática no certifica conformidad completa con WCAG.

### Protocolo pendiente en dispositivos físicos

Usar una demo aislada con datos ficticios. Registrar modelo, versión del sistema, navegador, fecha y resultado de cada prueba.

1. En Safari de iPhone con VoiceOver y Chrome de Android con TalkBack, recorrer la cabecera, el menú, el chat y el formulario. Revisar orden de lectura y nombres de los controles.
2. Ampliar el texto al 200 %, girar el dispositivo y abrir el teclado. Comprobar la visibilidad del foco y del botón de confirmación.
3. Consultar las políticas de Alfa y Beta. El lector debe anunciar el párrafo y su fuente. Comprobar los plazos de 24 y 48 horas.
4. Reservar con datos ficticios y comprobar el anuncio de confirmación. Intentar el mismo turno desde una segunda sesión y elegir otra hora tras el conflicto.
5. Registrar incidencias sin datos personales ni credenciales. El piloto de WhatsApp y el despliegue permanecen fuera de la demostración.
