# Documentos de RutaKids

## Manuales (empieza aquí)

| Documento | Qué tiene |
| --- | --- |
| [manual_usuario.md](manual_usuario.md) | Cómo se juega: modos, controles, niveles, estrellas, garaje, Tutores y kiosco |
| [manual_instalacion.md](manual_instalacion.md) | Instalar en Android y en iOS, preparar una tablet de kiosco y compilar desde el código |
| [manual_tecnico.md](manual_tecnico.md) | Arquitectura, código, cómo agregar un nivel, pruebas y herramientas |
| [licencias.md](licencias.md) | Lo que se usó de terceros (voz, música, fuente, motor) y con qué permiso |

## Operación (`operacion/`)

| Documento | Qué tiene |
| --- | --- |
| [plan_migracion.md](operacion/plan_migracion.md) | Plan de migración: fases, actualizaciones, regreso y riesgos |
| [validacion_infraestructura.md](operacion/validacion_infraestructura.md) | Requisitos de la máquina y de los dispositivos, y el script `tools/validar_infraestructura.sh` |
| [monitoreo.md](operacion/monitoreo.md) | Monitoreo sin telemetría: pruebas, herramientas del dispositivo, registro de tablets |
| [calidad_servicio.md](operacion/calidad_servicio.md) | Objetivos de servicio, lista de aceptación del piloto, incidencias y brechas |

## Diseño (`diseno/`)

| Documento | Qué tiene |
| --- | --- |
| [RutaKids_diseno_del_juego.pdf](diseno/RutaKids_diseno_del_juego.pdf) | Documento de diseño original: propósito, reglas, decálogo y niveles |
| [niveles/](diseno/niveles/) | Diseño detallado de los niveles 5 a 8 y la revisión creativa |
| [plan_visual.md](diseno/plan_visual.md) | Cómo se viste la ciudad: decorado, hora del día y reglas de color |
| [arte_v2/](diseno/arte_v2/) | Guía de estilo del arte y los encargos de arte por lotes |

## Técnico (`tecnico/`)

| Documento | Qué tiene |
| --- | --- |
| [arquitectura.md](tecnico/arquitectura.md) | Arquitectura híbrida (app nativa + Godot), contrato completo del puente `RutaBridge`, ciclo de vida y mediciones |

Guías de compilación de cada app: [`native/android/README.md`](../native/android/README.md) y [`native/ios/README.md`](../native/ios/README.md).

## Pruebas (`pruebas/`)

| Documento | Qué tiene |
| --- | --- |
| [plan_de_pruebas_avance.pdf](pruebas/plan_de_pruebas_avance.pdf) | Plan de pruebas (IEEE 829): tipos de prueba, responsables y calendario |

Las pruebas automáticas están en `tests/` (ver el [manual técnico](manual_tecnico.md#pruebas)).

## Historial del proyecto (`proceso/`)

Material de trabajo que se conserva como registro, pero que **ya no describe el estado actual**. Ver [proceso/README.md](proceso/README.md).
