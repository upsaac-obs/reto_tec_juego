# Manual técnico de RutaKids

Para quien mantenga o amplíe el proyecto. Para compilar e instalar, ver el [manual de instalación](manual_instalacion.md).

---

## 1. Reglas del proyecto (no se rompen)

- **Nada de internet:** sin peticiones HTTP, sin SDKs de anuncios ni de analíticas (REQ-5). La app no declara permisos.
- **Nada de datos personales:** no se piden nombres, correos, ubicación ni identificadores. Solo se guardan estrellas, puntos, faltas y ajustes en el dispositivo (REQ-6).
- **Nada violento:** el auto nunca atropella a nadie. Si va a tocar a un peatón, frena solo antes (falta grave).
- **Marca:** se usa la paleta de ADO, pero no su logo, su camión ni su terminal.
- **Textos:** todo texto visible sale de `i18n/textos.csv`. En Godot se usa `tr("CLAVE")`; las apps nativas usan archivos generados desde el mismo CSV.

---

## 2. Arquitectura

```text
 App nativa (menús, guardado)                       Godot (solo niveles)
 ────────────────────────────                       ────────────────────
 start_level / pause_level / resume_level  ───────▶  BridgeClient (autoload)
 abort_level / set_muted                             abre data/level_XX.tres
                                                      │
 guarda estrellas, puntos, faltas          ◀───────  engine_ready, level_started,
 esconde la vista de Godot al salir                   level_finished, level_exited,
                                                      inactivity_timeout,
                                                      tutor_requested, bridge_error
```

- **Android:** Kotlin + Jetpack Compose. Godot entra como `godot-lib` y el puente es un plugin v2 (`RutaBridgePlugin.kt`).
- **iOS:** Swift + SwiftUI. Godot entra con SwiftGodotKit y el puente es `RutaBridge.swift`. El juego va en `main.pck`.
- `start_level` lleva el número de nivel, el modo y el vehículo del garaje.
- Godot arranca una sola vez en una escena vacía (`scenes/bridge/idle.tscn`) y avisa `engine_ready`. El nativo manda `start_level`. Al llegar a la meta, Godot manda `level_finished` y muestra la tarjeta del hábito. Al tocar Continuar manda `level_exited` y el nativo vuelve a su menú.
- Los niveles terminan con `BridgeClient.exit_level()`, nunca cambiando de escena directo.

El contrato completo (mensajes, campos, ciclo de vida y mediciones) está en [`tecnico/arquitectura.md`](tecnico/arquitectura.md).

### Decisiones técnicas

- Godot 4.7.2 en todo el equipo, GDScript con tipos estáticos, render *Compatibility* (OpenGL).
- Pantalla horizontal. Viewport base 1280 × 720, stretch `viewport`, aspect `expand`.
- Tiles de 64 × 64 px; un carril mide 64 px.
- Audio: `.ogg` para música y voces, `.wav` para efectos. En los menús nativos, `.m4a`.
- Android se exporta para arm64 y armv7.

---

## 3. Estructura del código

```text
autoload/        game_state.gd (modo y colores), save_data.gd, audio_manager.gd (música, efectos, buses),
                 feedback.gd (copiloto: cola de mensajes, voz, pausas), bridge_client.gd (puente)
scenes/level/    level.tscn (escena base), player_car, rule_manager, city_dresser (decorado), vehicles
scenes/rules/    una pieza por regla: stop_zone, crosswalk, traffic_light, speed_zone, bike_lane,
                 blind_crossing, patience_zone, yellow_crossing, phone_event, dark_zone,
                 cyclist_distance, bus_stop, parking_spot, door_exit, checkpoint…
scenes/actors/   pedestrian, npc_car, cyclist
scenes/ui/       hud, copilot_bubble, habit_card, credits, speedometer
scenes/bridge/   idle.tscn, fake_bridge.gd (editor), host_bridge.gd, level_test (nivel 99)
levels/          level_00.tscn … level_08.tscn (escenas heredadas de level.tscn)
data/            level_XX.tres (LevelData) y themes/theme_XX.tres (LevelTheme)
assets/          sprites/, tiles/, ui/, fonts/, audio/{sfx,voz,musica}/
i18n/            textos.csv (columna "es")
native/          apps de Android y de iOS
```

**Convenciones:** archivos en `snake_case`, `class_name` en `PascalCase`, señales en pasado (`level_finished`). Nombres de código en inglés; textos, comentarios y commits en español. Los valores ajustables van como `@export`. Nada de `get_node` con rutas largas entre escenas: se usan señales, grupos o los autoloads.

---

## 4. Cómo funciona un nivel

1. **Escena base:** `scenes/level/level.tscn` trae `Ground` (TileMapLayer), `Rules`, `Route` con `PlayerCar`, `FollowCamera`, `RuleManager`, `Hud` y `HabitCard` conectados.
2. **El auto** sigue la ruta (`DrivingRoute`, un `Path2D`) con un `PathFollow2D`. Cambiar de carril anima `v_offset`. Los giros se marcan con `TurnPoint`: si el niño no toca la flecha, el auto se detiene antes del cruce. Para mover el auto a un punto de control se usa `restart_at()`.
3. **Cada pieza de regla** es un `Area2D` que detecta al auto (grupo `player`), revisa su estado (velocidad, luces, cinturón) y llama al `RuleManager`. Cada pieza reporta como máximo una falta por pasada.
4. **RuleManager** cuenta faltas y puntos, guarda el último punto de control y calcula las estrellas: 0 faltas = 3, 1 o 2 = 2, 3 o más = 1. La falta grave cuenta como falta y regresa al último punto de control.

   ```gdscript
   signal infraction_reported(rule_id: StringName, grave: bool)
   signal good_action_reported(action_id: StringName, points: int)
   signal level_finished(stars: int)

   func report_infraction(rule_id: StringName, message_key: String, grave := false) -> void
   func report_good_action(action_id: StringName, message_key: String, points := 10) -> void
   func set_checkpoint(progress: float) -> void
   func finish_level() -> void
   ```

5. **Feedback** (autoload) muestra al copiloto con el texto y reproduce `assets/audio/voz/<CLAVE>.ogg`. Los mensajes hacen **fila** (máximo 2 en espera, sin repetidos) para que no se encimen. `show_infraction()` pausa el juego lo que dura la voz; si esa falta ya ocurrió antes en el nivel, un toque salta la pausa. Mientras habla, la música baja (*ducking*).
6. **Decorado:** `CityDresser` viste la ciudad al cargar el nivel según `data/themes/theme_XX.tres`: casas, azoteas, árboles, objetos de banqueta, gente caminando y el tinte de la hora del día. Nada del decorado tiene colisiones, no pisa los carriles y deja libre el espacio alrededor de cada pieza de regla.

### Modos

- `GameState.mode`: `"peque"` (el auto avanza solo al 70 % del límite, solo freno y flechas, menos tráfico) o `"grande"` (dos pedales, más tráfico, reloj, celular y luces). Las reglas son las mismas: `PlayerCar.is_pushing_forward` vale en los dos modos.
- `GameState.kiosk`: todos los niveles abiertos, no se guarda nada y a los 60 s sin tocar se vuelve al inicio.

---

## 5. Agregar o cambiar un nivel

1. *Escena → Nueva escena heredada* desde `scenes/level/level.tscn`. Pinta `Ground`, dale a `Route` su propia curva (nuevo `Curve2D`) y pon las piezas dentro de `Rules`. Los niveles 5 a 8 se arman por script con `tools/level_builder.gd` (ver `tools/niveles/README.md`).
2. Crea `data/level_XX.tres` (`LevelData`) y apunta su `scene_path`. Para el decorado, `data/themes/theme_XX.tres`.
3. Agrega los textos nuevos a `i18n/textos.csv` y genera sus voces (sección 7).
4. Una pieza nueva que obligue a esperar expone `careful_stop_x()` y `must_wait()`; una que pida carril, `careful_lane()` y `careful_range()`. Así la prueba del "conductor cuidadoso" (`tests/test_levels.gd`) sabe recorrerla sin faltas.
5. Agrega su prueba en `tests/test_*.gd` y corre la suite.

**Ganchos que ya existen** (para no editar `player_car.gd`, `hud.*`, `feedback.gd` ni `tests/test_levels.gd`):

- **Luces:** `show_lights_button = true` en el `Hud` del nivel; el auto expone `headlights_on`, `set_headlights()` y la señal `headlights_changed`. Una pieza que pide luces entra al grupo `needs_headlights`.
- **Cajón reutilizable:** `ParkingSpot.release()` y `release_after_park`; `DoorExit.finish_level_on_open = false` suelta el auto en vez de terminar el nivel.
- **Avenida de 4 carriles:** `LevelBuilder.new(nombre, tiles, carril, semilla, casas_hasta, 4, ciclovía)`.
- **Tráfico:** `BlindCrossing` y `YellowCrossing` generan autos en la calle que cruza (y se detienen antes de tocar al jugador); `levels/level_06_traffic.gd` y `levels/level_08_traffic.gd` son el tráfico de esos niveles.

---

## 6. Pruebas

Las pruebas corren Godot sin ventana y juegan los niveles de verdad.

```bash
tests/run_tests.sh                                        # todo, en paralelo (~30 s)
tests/run_tests.sh --only=yellow                          # solo test_yellow_crossing.gd
tests/run_tests.sh --only=yellow,phone                    # dos temas a la vez
tests/run_tests.sh --fast                                 # todo menos las pruebas SLOW
tests/run_tests.sh --only=levels --level=3 --mode=peque   # un nivel en un modo
tests/run_tests.sh -j 1                                   # en serie
```

- La suite completa debe terminar con **`0 fallan`** antes de juntar cualquier cambio. Cada corrida deja su log en `tests/resultados/` con la fecha y el commit.
- Si una prueba juega un nivel completo o tarda más de ~10 s, lleva `const SLOW := true` debajo del `extends`.
- `tests/test_levels.gd` hace que un "conductor cuidadoso" recorra cada nivel en los dos modos y lo termine con 3 estrellas y sin faltas.
- En macOS, el bash de fábrica (3.2) no tiene modo paralelo: la suite corre en serie (o instala bash 5 con `brew install bash`).

---

## 7. Herramientas (`tools/`)

| Herramienta | Qué hace |
| --- | --- |
| `export_all.sh` | Exporta el juego para las dos apps con la misma marca de versión (`--ios`, `--android`) |
| `gen_strings.py` | Genera los textos de las apps nativas desde `i18n/textos.csv` (`--check` revisa que estén al día) |
| `gen_voces.py` | Genera las voces del copiloto (`assets/audio/voz/<CLAVE>.ogg`) con ElevenLabs. Solo rehace las frases que cambiaron |
| `gen_sfx.py` | Genera los efectos de sonido cortos (`.wav`) |
| `menu_sounds.sh` | Genera los sonidos y la música de los menús nativos (`.m4a`) |
| `gen_music.py` | Sintetizador de música; hoy solo genera `menu_jingle.ogg` (la música de los niveles es CC0, ver licencias) |
| `level_builder.gd`, `niveles/` | Arman los niveles 5 a 8 por script |
| `make_inherited.py` | Convierte un nivel guardado como copia completa de `level.tscn` en escena heredada |
| `capturas.gd` | Capturas de los niveles para revisar el arte |
| `menu_map.py` | Mapa de la selección de niveles |
| `art/` | Integración del arte (`integrar_*.py`) y sprites dibujados por código (señales, túnel, tiles) |
| `autoria.py` | Pone la línea de autoría al inicio de cada archivo de código |

### Voces del copiloto

```bash
python3 tools/gen_voces.py                  # las frases que cambiaron
python3 tools/gen_voces.py --key FALTA_ALTO # una sola
python3 tools/gen_voces.py --force          # todas (~6,300 créditos de ElevenLabs)
```

La clave de ElevenLabs va en `.env` en la raíz (`ELEVENLABS_API_KEY=…`). Ese archivo está en `.gitignore` y excluido de la exportación: **nunca se sube**. Voz: *Gaby* (`n4GNpJP6Y2Nd09pDtetA`), modelo `eleven_v4`. El juego no usa internet: solo lleva los `.ogg`.

### Textos

1. Edita `i18n/textos.csv`.
2. `python3 tools/gen_strings.py` para las apps nativas.
3. `python3 tools/gen_voces.py` si el texto tiene voz.

### Música

La música de los niveles se elige al azar de `AudioManager.MUSIC_LEVELS`, sin repetir la anterior. Los créditos usan `MUSIC_CREDITS`. Si se agrega una canción, va en `assets/audio/musica/` con `loop=true` en su `.import`, y su autor y licencia van en los créditos (`CREDITOS_MUSICA_*`) y en [licencias.md](licencias.md).

---

## 8. Rendimiento (gama baja)

- La app debe abrir en menos de 3 segundos.
- Sprites en atlas de máximo 2048 × 2048. Máximo 320 sprites de decorado por nivel (lo revisa `tests/test_decor.gd`).
- Sin shaders pesados ni partículas en exceso. Objetivo de 60 fps y nunca abajo de 30. Medido en un Samsung Galaxy A15.

---

## 9. Paleta de colores

Oficiales: rojo ADO `#DD2835`, morado oscuro `#3F1B4E`, amarillo dorado `#FFC700`, blanco `#FFFFFF`, cielo `#4A235A` → `#9C4B79` → `#E86F56`, asfalto `#534A5E`. Están definidos una sola vez en `assets/ui/theme.tres` y en las constantes de `autoload/game_state.gd`. No se escriben colores sueltos en las escenas.
