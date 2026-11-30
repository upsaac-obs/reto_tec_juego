# RutaKids — instrucciones para Claude Code

Juego móvil 2D (Android e iOS) hecho en Godot 4 para Fundación ADO. Niñas y niños de 4 a 13 años manejan un auto visto desde arriba por una ciudad basada en Puebla. Cada nivel enseña un punto del decálogo de movilidad. El diseño completo está en `docs/diseno/RutaKids_diseno_del_juego.pdf` y las tareas están en `PLAN.md`.

> **Arquitectura en evaluación:** ver `docs/tecnico/arquitectura.md` (app nativa + Godot solo para niveles, puente `RutaBridge`). Mientras dura el spike, no hagas menús, SaveData, kiosco ni pantalla de tutores en Godot. Los niveles terminan con `BridgeClient.exit_level()`, nunca cambiando de escena directo.

## Reglas que nunca se rompen

- Nada de internet: sin peticiones HTTP, sin SDKs de anuncios ni de analíticas, sin servicios en línea (REQ-5).
- Nada de datos personales: no se piden nombres, correos, ubicación ni identificadores. Solo se guardan estrellas, puntos y ajustes en `user://save.cfg` (REQ-6).
- Nada violento: el auto nunca atropella a nadie. Si va a tocar a un peatón, frena solo antes (falta grave).
- No se usa el logo, el camión ni la terminal de ADO. Sí se usa su paleta de colores.
- Todo texto visible sale de `i18n/textos.csv` con `tr("CLAVE")`. Nunca se escribe texto directo en scripts ni en escenas.

## Cómo trabajar

- Haz una tarea de `PLAN.md` por sesión, en una rama `feature/<nombre-corto>`.
- Antes de empezar, lee la tarea y su criterio de terminado. Si algo no está claro, pregunta en vez de inventar reglas del juego.
- Al terminar, explica cómo probarla en el editor de Godot (qué escena abrir y qué hacer), porque el equipo la prueba a mano antes de aceptarla.
- Mientras programas, corre solo lo que tocaste: `tests/run_tests.sh --only=<tema>` (parte del nombre del archivo `tests/test_*.gd`) o `--fast` (salta las pruebas marcadas `SLOW`). Las opciones están en el README, sección "Flujo de pruebas".
- Antes de entregar, corre `tests/run_tests.sh` completo (pruebas automáticas sin abrir el editor, en paralelo, unos 12 s; deja el log con el commit en `tests/resultados/`). Todas deben pasar. Si agregas una regla o un nivel, agrega su prueba en `tests/test_*.gd`; si esa prueba juega un nivel completo o tarda más de ~10 s, ponle `const SLOW := true` debajo del `extends`.
- Marca la tarea en `PLAN.md` solo cuando el equipo confirme que funciona.
- No cambies las decisiones técnicas de abajo sin preguntar.

## Decisiones técnicas

- Godot 4, la misma versión estable para todo el equipo. GDScript con tipos estáticos.
- Render: Compatibility (OpenGL). Es el que mejor corre en gama baja.
- Pantalla horizontal. Viewport base 1280 × 720, stretch mode `viewport`, aspect `expand`. Se duplicó de 640 × 360 para usar los sprites de Pixel Engine a su tamaño original (salen de ~100 px y al reducirlos se pierde el detalle).
- Filtro de texturas por defecto: Linear (el valor de Godot; el arte v2 es vectorial, `docs/diseno/arte_v2/`).
- Tiles de 64 × 64 px en `TileMapLayer`. Un carril mide 64 px. Los sprites de Pixel Engine se usan a 1:1, sin reducir ni escalar.
- Audio: `.ogg` para música y voces, `.wav` para efectos cortos.
- Exportar Android con arm64 y armv7 para cubrir celulares viejos. iOS se exporta desde las Mac de Diego o Dylan.

## Convenciones de código

- Archivos y carpetas en `snake_case`. `class_name` en `PascalCase`. Nodos en `PascalCase`.
- Señales en pasado: `infraction_reported`, `level_finished`.
- Nombres de código en inglés; textos, comentarios y commits en español.
- Valores ajustables como `@export`, no como números sueltos dentro del código.
- Nada de `get_node` con rutas largas entre escenas: usa señales, grupos o los autoloads.

## Estructura

```text
res://
  autoload/        game_state.gd, save_data.gd, audio_manager.gd, feedback.gd
  scenes/ui/       main_menu, level_select, age_select, hud, pause_menu, habit_card, tutor_screen
  scenes/level/    level.tscn, player_car.tscn, rule_manager.gd
  scenes/rules/    stop_zone, crosswalk, traffic_light, speed_zone, bike_lane,
                   look_mark, dark_zone, phone_event, bus_stop, ambulance_event, lane_merge
  scenes/actors/   pedestrian, npc_car, cyclist
  levels/          level_00.tscn … level_10.tscn
  data/            level_00.tres … level_10.tres
  resources/       level_data.gd
  i18n/            textos.csv
  assets/          sprites/, tiles/, ui/, audio/sfx/, audio/voz/, audio/musica/
  docs/            diseno.md
```

## Cómo funciona un nivel

1. `scenes/level/level.tscn` es la escena base: ya trae `Ground` (TileMapLayer), `Rules`, `Route` con `PlayerCar`, `FollowCamera`, `RuleManager`, `Hud` y `HabitCard` conectados. Un nivel nuevo se crea con *Escena → Nueva escena heredada* desde `level.tscn`; ahí se pinta `Ground`, se le da a `Route` su propia curva (Nuevo Curve2D) y se ponen las piezas dentro de `Rules`. Después se apunta `scene_path` en su `data/level_XX.tres`. Ejemplo: `levels/test_street.tscn`.
2. El auto (`PlayerCar`) sigue la ruta (`DrivingRoute`, un `Path2D`) con un `PathFollow2D`. `progress` avanza con la velocidad. Cambiar de carril es animar `v_offset` con un tween; cada calle define sus carriles con `StreetSection` (`lane_shift`, en px, mueve de lado los carriles de esa sección: negativo = izquierda; el nivel 5 lo usa para que su tramo de un carril vaya sobre el carril izquierdo dibujado). Los giros están en la ruta y se marcan con `TurnPoint`: el niño elige girar tocando la flecha que marca el piso; si no la toca, el auto se detiene antes del cruce y espera (las otras flechas no hacen nada ahí). El auto pone la direccional 1 segundo antes de cada giro y cada cambio de carril. Para mover el auto a un punto de control usa `restart_at()`, no cambies `progress` directo.
3. Cada pieza de regla es un `Area2D` que detecta al auto (grupo `player`), revisa su estado (velocidad, luces, cinturón) y llama al `RuleManager`. Cada pieza reporta como máximo una falta por pasada.
4. `RuleManager` cuenta faltas y puntos, guarda el último punto de control y calcula las estrellas al llegar a la meta.
5. `Feedback` (autoload con `process_mode = ALWAYS`) muestra al copiloto con el texto y reproduce `assets/audio/voz/<CLAVE>.ogg` si existe. Todo mensaje dura lo que su voz más `message_time` (1 s; sin voz, solo `message_time`) (`message_duration(clave)`). `show_infraction()` además pausa el juego ese mismo tiempo, sin tope; con `show_infraction(clave, true)` un toque en la pantalla quita la pausa después de `skip_pause_delay` (0.5 s) y la voz y la burbuja siguen (`skip_pause()`; el toque se consume y no llega al HUD). El `RuleManager` lo pide solo si esa misma falta (`rule_id`) ya ocurrió antes en el nivel; la primera vez se espera completa. `show_good_action()` suena alegre y muestra "+10" sin pausar; `show_info()` solo habla. Emite `voice_played(clave, duración)` al sonar una voz. El `RuleManager` lo llama solo; las piezas de reglas no lo usan directo.
6. Ganchos para niveles nuevos (no edites `player_car.gd`, `hud.*`, `traffic_light.gd`, `feedback.gd`, `parking_spot.gd`, `door_exit.gd` ni `tests/test_levels.gd`; usa esto):
   - **Luces (nivel 7):** el botón de luces del HUD aparece si en la escena del nivel pones `show_lights_button = true` en su nodo `Hud`. El auto tiene `headlights_on`, `set_headlights(on: bool)` y la señal `headlights_changed(on: bool)` (solo cuando cambian); la acción es `car_lights` (tecla L). `restart_at()` no las apaga. `DarkZone` las apaga al salir del tramo (`auto_lights_off`). Una pieza que pide luces se mete al grupo `needs_headlights` y expone `is_car_inside() -> bool` (o `wants_lights() -> bool`): el botón parpadea mientras el auto está dentro con las luces apagadas.
   - **Dejar avanzar:** `PlayerCar.is_pushing_forward` es true si en grande pisa el pedal verde o en peque no frena y el auto se mueve. Úsalo en reglas de decisión (el amarillo ya lo usa): peque y grande tienen las mismas reglas. `is_accelerating` es solo física.
   - **Cajón reutilizable (nivel 6):** `ParkingSpot.release()` suelta al auto estacionado (emite `released`, no lo vuelve a atrapar en esa pasada); `release_after_park = true` lo hace solo tras `release_delay`. `parked_message_key` cambia o quita (vacía) el mensaje al estacionarse; `show_finish_line = false` quita los cuadros de meta. `DoorExit.spot` es su cajón; con `finish_level_on_open = false` abrir bien suelta el auto en vez de terminar el nivel (emite `door_opened`).
   - **Engrane:** mantenerlo `tutor_hold_time` (3 s) llama `BridgeClient.request_tutor()`; el HUD emite `tutor_requested`.
   - **Avenida (nivel 8):** `LevelBuilder.new(nombre, tiles, carril, semilla, casas_hasta, 4, ciclovía)` pinta 4 carriles (ver el inicio de `tools/level_builder.gd`).
   - **Decorado de la ciudad:** `CityDresser` (en `level.tscn`) viste el nivel al cargarlo con `data/themes/theme_XX.tres` (`LevelTheme`, mismo número que el nivel): cambia las casas provisionales del tilemap por manzanas de `casas.png` y `edificios.png`, pone azoteas o pasto detrás, árboles en la banqueta, el ícono del destino sobre el sprite de `Decor` que diga el tema y el tinte de la hora del día. Lo que pongas en `Decor` (destinos, túnel) queda reservado y no se tapa. Nada del decorado tiene colisiones ni grupos, no pisa los carriles y deja libres `calm_radius` px alrededor de cada pieza de `Rules` (`tests/test_decor.gd`). Para apagarlo en un nivel: `enabled = false` en su tema. También pone objetos en la banqueta (farol, banca, bote, elotes, fruta: `sidewalk_prop_every` y `prop_kinds`) y gente caminando por las banquetas (`SidewalkWalkers`, `sidewalk_walkers` en el tema; 0 = nadie): solo adorna, nunca pisa la calle y da la vuelta antes de los cruces y de las piezas con peatones. El túnel del nivel 7 es `TunnelDecor` en `Decor` (portales de `tools/art/tunel_v3.py` en `start_x`/`end_x`, encima del auto). Capturas para revisar el arte: `godot --path . res://tools/capturas.tscn -- --out=<carpeta>` (con ventana). Plan completo: `docs/diseno/plan_visual.md`.
   - **Prueba del conductor cuidadoso:** `tests/test_levels.gd` recorre solo los niveles con `scene_path`. Una pieza nueva que obligue a esperar expone `careful_stop_x() -> float` y `must_wait() -> bool`; una que pida carril, `careful_lane() -> int` y `careful_range() -> Vector2` (x inicial y final).

API del RuleManager:

```gdscript
signal infraction_reported(rule_id: StringName, grave: bool)
signal good_action_reported(action_id: StringName, points: int)
signal level_finished(stars: int)

func report_infraction(rule_id: StringName, message_key: String, grave := false) -> void
func report_good_action(action_id: StringName, message_key: String, points := 10) -> void
func set_checkpoint(progress: float) -> void
func finish_level() -> void
```

Estrellas: 0 faltas = 3, 1 o 2 faltas = 2, 3 o más = 1. La falta grave cuenta como falta y regresa al último punto de control.

## Modos

- `GameState.mode`: `"peque"` (4 a 7 años: el auto acelera solo al 70% del límite, solo freno y flechas, menos tráfico) o `"grande"` (8 a 13: dos pedales, más tráfico, reloj, celular y luces).
- `GameState.kiosk`: todos los niveles abiertos, no se guarda nada, se oculta Salir y tras 60 segundos sin tocar la pantalla se vuelve al inicio.
- La pantalla de tutores se abre manteniendo presionado el engrane 3 segundos.

## Paleta de colores

Oficiales: rojo ADO `#DD2835` (bordes y barra), morado oscuro `#3F1B4E` (fondo de botones), amarillo dorado `#FFC700` (detalles y Jugar), blanco `#FFFFFF` (texto), cielo `#4A235A` → `#9C4B79` → `#E86F56` (gradiente de arriba a abajo), asfalto `#534A5E`.

Extra (propuesta): contorno `#1E0F26`, llantas y sombras `#2A2230`, banqueta de cantera `#C9BDB4` con juntas `#968A85` (el lila `#B8A6CC` queda como acento), nubes y luces `#F8C99B`, verde `#3FA34D`, verde oscuro `#2B6B3F`, vidrios `#7FC8E8`, piel `#F2C29B` `#C68B59` `#8A5A3B`. Ciudad (plan visual): pasto suave `#5E9A5A`, ladrillo `#B5523B`, talavera `#2E4DA0`, ocre `#E3A548`, rosa mexicano `#E0457B`, verde hoja `#7CC56B`. Nada decorativo más saturado que un peatón.

Define estos colores una sola vez en un tema de Godot (`assets/ui/theme.tres`) y en constantes de `game_state.gd`. No escribas colores sueltos en las escenas.

## Rendimiento (gama baja)

- La app debe abrir en menos de 3 segundos (HU-01).
- Sprites en atlas de máximo 2048 × 2048. Nada de fondos gigantes de una sola imagen.
- Sin shaders pesados ni partículas en exceso. Objetivo de 60 fps y nunca abajo de 30.

## Pixel Engine

Solo hay 100 créditos. Antes de generar algo, revisa el orden y las reglas de la sección de assets en `PLAN.md` y avisa cuántos créditos va a costar. Fondo liso, vista desde arriba, paleta de ADO en `palette`, y el primer sprite aprobado como `source_job_id` para los demás. Descarga cada resultado a `assets/sprites/` en el momento, porque los enlaces caducan.
