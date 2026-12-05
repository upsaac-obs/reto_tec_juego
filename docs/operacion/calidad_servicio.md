# Garantía de calidad de servicio (QoS)

"Servicio" aquí significa: **que el juego funcione cuando un niño lo toque**, en un celular de una familia o en una tablet de museo, sin internet y sin soporte en el momento.

## 1. Objetivos de nivel de servicio

| Atributo | Objetivo | Cómo se verifica |
| --- | --- | --- |
| Disponibilidad | 100 % sin conexión (no depende de red ni de servidores) | Prueba con modo avión; el APK no tiene `INTERNET` |
| Arranque | Menú en < 3 s | Medición en dispositivo (A15: 1.9 s) |
| Fluidez | 60 fps, nunca < 30 | `gfxinfo` en gama baja |
| Estabilidad | 0 cierres en 10 aperturas/cierres seguidos del nivel; memoria estable | Prueba de 10 ciclos (Android ✓, iOS pendiente) |
| Corrección | Los 9 niveles terminables con 3 estrellas por un conductor cuidadoso, en Peque y Grande | `tests/test_levels.gd` |
| Privacidad | 0 permisos, 0 datos personales | Revisión de manifest y `project.yml` |
| Tamaño | ≤ 150 MB instalado (≈ 78 MB solo arm64) | `ls -l` del APK |
| Compatibilidad | Android 7+, iOS/iPadOS 17+ | Piloto en equipos variados |
| Accesibilidad infantil | Voz y texto en cada falta; modo Peque sin acelerador | Pruebas de usabilidad con niñas y niños |
| Recuperación | Si se cierra la app, el resultado ya quedó guardado (se guarda en `level_finished`) | Prueba: matar la app en la tarjeta de hábito |
| Kiosco | A los 60 s sin tocar vuelve al inicio; no se puede salir | Prueba en tablet fija |

## 2. Controles de calidad por etapa

| Etapa | Control | Responsable |
| --- | --- | --- |
| Desarrollo | Tipado estático en GDScript, convenciones del [manual técnico](../manual_tecnico.md), un cambio = una prueba | Desarrollo |
| Integración | `tests/run_tests.sh` en `0 fallan` antes de juntar | Desarrollo |
| Pre-release | `tools/validar_infraestructura.sh --pruebas --apk …` | Quien compila |
| Piloto | Lista de la sección 3 en dispositivos reales | QA |
| Operación | Rutina de [monitoreo](monitoreo.md#5-rutina-de-revisión-de-tablets-de-kiosco) | Fundación |

## 3. Lista de aceptación del piloto

Se marca por **dispositivo**. Pasa solo si todo está en ✓.

**Instalación**
- [ ] Instala y abre siguiendo solo el [manual de instalación](../manual_instalacion.md).
- [ ] No pide ningún permiso.

**Funcionamiento** (en Peque y en Grande)
- [ ] Los 9 niveles se juegan y terminan; las estrellas se guardan.
- [ ] El copiloto habla y muestra el texto en cada falta; la pausa se puede saltar si ya ocurrió.
- [ ] El auto nunca atropella: frena solo antes de tocar a un peatón.
- [ ] Segundo plano a mitad de un nivel: se pausa y continúa.
- [ ] 10 niveles seguidos sin cierres.

**Garaje y Tutores**
- [ ] Cambio de vehículo y colores; Tutores abre con 3 s de presión.

**Kiosco**
- [ ] Todos los niveles abiertos, no guarda, sin *Salir*, vuelve al inicio a los 60 s.
- [ ] Pantalla fijada (Android) o Acceso Guiado (iPad).

**Rendimiento**
- [ ] Menú < 3 s, ≥ 30 fps en todo momento, memoria estable.

## 4. Gestión de incidencias

| Severidad | Ejemplo | Atención | Acción |
| --- | --- | --- | --- |
| **Crítica** | La app no abre / cierra sola / tablet de kiosco bloqueada | Mismo día | Reiniciar; reinstalar la última versión buena; avisar al equipo |
| **Alta** | Un nivel no se puede terminar; no suena la voz | 2 días hábiles | Reproducir con `--fake-level=N`, agregar prueba, corregir |
| **Media** | Texto con falta, tráfico excesivo | Siguiente versión | Corregir en `textos.csv` / datos del nivel y regenerar |
| **Baja** | Detalle visual | Cuando se pueda | Backlog |

Cada incidencia se anota con: dispositivo (etiqueta del registro), versión, nivel y modo, qué pasó, y si se reproduce. **Sin nombres ni datos de niños.**

## 5. Brechas conocidas hoy

| Brecha | Impacto en el servicio | Acción |
| --- | --- | --- |
| Sin mediciones ni 10 ciclos en iOS real | No se garantiza el objetivo de arranque y memoria en iOS | Medir en iPad real (Fase 1 del [plan](plan_migracion.md)) |
| Mediciones Android en build *debug* | Pueden ser peores que en release | Repetir con release firmado |
| Textos nativos desfasados del CSV | Créditos incompletos en el menú | `gen_strings.py` |
| Solo un modelo Android de gama baja probado | Otros equipos pueden variar | Probar en un segundo equipo |
| Guardado sin número de versión | Riesgo al cambiar su formato | Agregarlo antes de la v1.1 |
| Sin respaldo del progreso | Una tablet perdida pierde las estrellas | Aceptable en kiosco (no guarda); informar a familias |

## 6. Mejora continua

Tras cada versión: revisar el registro de incidencias, convertir cada falla corregida en una prueba automática y actualizar esta lista.
