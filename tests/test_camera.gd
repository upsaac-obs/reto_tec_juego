# Creación y desarrollo: Dylan Isaac Mancilla López
extends TestCase
## FollowCamera: la vista va fija a lateral_offset (-32 px, a la altura del carril
## izquierdo de una calle de 2 carriles) del centro de la ruta. No sube ni baja al
## cambiar de carril ni cambia con el lane_shift (nivel 5) o el número de carriles
## (nivel 8). Se mide el centro real de la vista (get_screen_center_position), el que
## ya pasó por los límites del mapa: si un limit_* recorta el eje vertical, la prueba
## lo dice en vez de esconderlo.

## Cuánto puede moverse la vista (px) respecto a lateral_offset.
const TOLERANCE := 0.5
## Qué tan lejos del carril esperado puede quedar el auto al terminar un cambio (px).
const LANE_TOLERANCE := 0.5
## Alto del viewport (px) en 1280×720 y en una pantalla más cuadrada (1024×768 con
## aspect expand). El ancho del viewport siempre es 1280.
const WINDOWS := [[Vector2i(1280, 720), 720.0], [Vector2i(1024, 768), 960.0]]
## Puntos de la ruta (fracción de su largo) donde se revisan los límites del mapa.
const LIMIT_SPOTS := [0.0, 0.25, 0.5, 0.75, 1.0]

var level: Node
var car: PlayerCar
var route: DrivingRoute
var camera: FollowCamera
## Lo que se mide mientras corre un caso: mayor desvío de la vista respecto a
## lateral_offset y rango de v_offset que recorrió el auto.
var worst_deviation := 0.0
var worst_where := ""
var car_min := INF
var car_max := -INF


func open_level(path: String) -> void:
	level = await open_scene(path)
	car = level.get_node("Route/PlayerCar") as PlayerCar
	car.seatbelt_on = true
	route = level.get_node("Route") as DrivingRoute
	camera = level.get_node("FollowCamera") as FollowCamera
	await settle()


func close_level() -> void:
	release_inputs()
	await close_scene(level)


## Deja pasar unos pasos de física: el auto, la cámara y el recorte de la vista.
func settle(steps := 4) -> void:
	for i in steps:
		await get_tree().physics_frame


## Qué tan a un lado del centro de la ruta (px; negativo = izquierda del avance) está
## el centro de la vista, a la altura del auto. Es el centro real: ya con los límites.
func view_lateral() -> float:
	var base := route.global_transform * route.curve.sample_baked_with_rotation(car.progress)
	return (camera.get_screen_center_position() - base.origin).dot(base.y.normalized())


## Anota un cuadro del caso en curso.
func sample(where: String) -> void:
	var deviation := absf(view_lateral() - camera.lateral_offset)
	if deviation > worst_deviation:
		worst_deviation = deviation
		worst_where = "%s (vista %.1f, auto v_offset %.1f)" % [where, view_lateral(), car.v_offset]
	car_min = minf(car_min, car.v_offset)
	car_max = maxf(car_max, car.v_offset)


func reset_case() -> void:
	worst_deviation = 0.0
	worst_where = ""
	car_min = INF
	car_max = -INF


## Cambia de carril con la flecha y mide la vista en cada cuadro del cambio (la
## direccional, el movimiento del auto y el rato después).
func change_lane(action: StringName, label: String) -> void:
	await tap(action)
	var elapsed := 0.0
	while elapsed < car.signal_time + car.lane_change_time + 0.3:
		await get_tree().physics_frame
		elapsed += get_physics_process_delta_time()
		sample("%s, a los %.2f s del cambio" % [label, elapsed])


## Pone al auto en ese punto y carril con la API del auto (no con progress) y mide.
func place(progress: float, lane: int, label: String) -> void:
	car.lane_index = lane
	car.restart_at(progress)
	await settle()
	sample(label)


func check_case(label: String) -> void:
	check(worst_deviation <= TOLERANCE,
		"%s: la vista queda a %.0f px del centro de la ruta en todos los carriles (peor desvío %.2f px: %s)"
		% [label, camera.lateral_offset, worst_deviation, worst_where])


func run() -> void:
	var window := get_tree().root
	var previous_size := window.size
	window.size = WINDOWS[0][0]
	await frames(2)

	# Los tres niveles distintos: 2 carriles, un tramo de 1 carril con lane_shift y 4 carriles.
	await lanes_level_01()
	await lanes_level_05()
	await lanes_level_08()

	# Los límites del mapa no recortan el eje vertical en ningún nivel, ni en 16:9 ni en
	# una pantalla más cuadrada (el viewport es más alto y es donde más se nota).
	await check_vertical_limits()

	window.size = previous_size
	await frames(2)


## Nivel 1: dos carriles. Del izquierdo al derecho y de vuelta.
func lanes_level_01() -> void:
	await open_level("res://levels/level_01.tscn")
	reset_case()
	check(camera.lateral_offset == -32.0, "lateral_offset vale -32 de fábrica")
	sample("al abrir el nivel")
	await change_lane(&"car_right", "carril 0 → 1")
	check(car.lane_index == 1 and absf(car.v_offset - 32.0) <= LANE_TOLERANCE, "nivel 1: el auto pasó al carril derecho (v_offset %.1f)" % car.v_offset)
	await change_lane(&"car_left", "carril 1 → 0")
	check(car.lane_index == 0 and absf(car.v_offset + 32.0) <= LANE_TOLERANCE, "nivel 1: el auto volvió al carril izquierdo (v_offset %.1f)" % car.v_offset)
	check(car_max - car_min >= 64.0 - LANE_TOLERANCE, "nivel 1: el auto sí recorrió los dos carriles (%.0f px de rango)" % (car_max - car_min))
	check_case("nivel 1 (2 carriles)")
	await close_level()


## Nivel 5: dos carriles, el tramo de un carril con lane_shift = -32 y otra vez dos.
func lanes_level_05() -> void:
	await open_level("res://levels/level_05.tscn")
	reset_case()
	var one_lane := level.get_node("Route/OneLane") as StreetSection
	var two_lanes := level.get_node("Route/TwoLanes") as StreetSection
	var one_start := route.progress_of(one_lane)
	var one_end := route.progress_of(two_lanes)
	check(one_lane.lane_count == 1 and one_lane.lane_shift == -32.0, "nivel 5: OneLane es de un carril con lane_shift = -32")
	# Calle de dos carriles, con cambios de carril de verdad.
	car.restart_at(120.0)
	await settle()
	sample("nivel 5, al inicio")
	await change_lane(&"car_right", "nivel 5, carril 0 → 1")
	check(car.lane_index == 1 and absf(car.v_offset - 32.0) <= LANE_TOLERANCE, "nivel 5: el auto pasó al carril derecho (v_offset %.1f)" % car.v_offset)
	await change_lane(&"car_left", "nivel 5, carril 1 → 0")
	# El tramo de un carril (v_offset = -32 por el lane_shift), llegando de cualquiera de los dos.
	await place(one_start + 150.0, 0, "tramo de 1 carril, desde el carril 0")
	check(is_equal_approx(car.v_offset, -32.0), "nivel 5: en el tramo de 1 carril el auto va en -32 (v_offset %.1f)" % car.v_offset)
	await place(one_start + 150.0, 1, "tramo de 1 carril, desde el carril 1")
	check(is_equal_approx(car.v_offset, -32.0), "nivel 5: pedir el carril 1 en el tramo de 1 carril lo deja en -32 (v_offset %.1f)" % car.v_offset)
	await place(one_start - 160.0, 1, "justo antes del tramo, carril 1")
	await place(one_start + 20.0, 0, "entrando al tramo")
	await place(one_end - 80.0, 0, "saliendo del tramo")
	await place(one_end + 80.0, 1, "después del tramo, carril 1")
	check(is_equal_approx(car.v_offset, 32.0), "nivel 5: después del tramo vuelve a haber dos carriles (v_offset %.1f)" % car.v_offset)
	check(car_max - car_min >= 64.0 - LANE_TOLERANCE, "nivel 5: el auto sí recorrió los dos carriles (%.0f px de rango)" % (car_max - car_min))
	check_case("nivel 5 (con tramo de 1 carril)")
	await close_level()


## Nivel 8: avenida de 4 carriles (v_offset -96, -32, 32 y 96), de punta a punta y de regreso.
func lanes_level_08() -> void:
	await open_level("res://levels/level_08.tscn")
	reset_case()
	sample("nivel 8, al abrir")
	# Arranca en un carril de en medio: primero hasta el de la derecha, luego hasta el de la izquierda.
	check(route.lane_count_at(car.progress) == 4, "nivel 8: la calle tiene 4 carriles")
	while car.lane_index < 3:
		var lane := car.lane_index + 1
		await change_lane(&"car_right", "nivel 8, carril %d → %d" % [lane - 1, lane])
		check(car.lane_index == lane and absf(car.v_offset - route.lane_offset(lane, 4)) <= LANE_TOLERANCE, "nivel 8: el auto está en el carril %d (v_offset %.1f)" % [lane, car.v_offset])
	while car.lane_index > 0:
		var lane := car.lane_index - 1
		await change_lane(&"car_left", "nivel 8, carril %d → %d" % [lane + 1, lane])
		check(car.lane_index == lane and absf(car.v_offset - route.lane_offset(lane, 4)) <= LANE_TOLERANCE, "nivel 8: el auto está en el carril %d (v_offset %.1f)" % [lane, car.v_offset])
	check(car_max - car_min >= 192.0 - LANE_TOLERANCE, "nivel 8: el auto sí recorrió los 4 carriles (%.0f px de rango)" % (car_max - car_min))
	check_case("nivel 8 (4 carriles)")
	await close_level()


## En cada nivel, a lo largo de la ruta y con las dos formas de pantalla, el centro de la
## vista tiene que quedar a lateral_offset de la ruta: si no, un límite del mapa recorta.
func check_vertical_limits() -> void:
	var window := get_tree().root
	var paths: Array[String] = []
	for file in DirAccess.get_files_at("res://levels"):
		if file.begins_with("level_") and file.ends_with(".tscn"):
			paths.append("res://levels/" + file)
	paths.sort()
	check(paths.size() >= 9, "se encontraron los niveles para revisar los límites (%d)" % paths.size())
	for window_data: Array in WINDOWS:
		var window_size: Vector2i = window_data[0]
		window.size = window_size
		await frames(2)
		check(window.get_visible_rect().size == Vector2(1280.0, window_data[1]), "%d×%d: el viewport mide %s" % [window_size.x, window_size.y, window.get_visible_rect().size])
		for path in paths:
			await open_level(path)
			var clipped: Array[String] = []
			for spot: float in LIMIT_SPOTS:
				car.restart_at(route.get_length() * spot)
				await settle()
				var lateral := view_lateral()
				if absf(lateral - camera.lateral_offset) > TOLERANCE:
					clipped.append("progreso %.0f: vista a %.1f px de la ruta, en vez de %.0f" % [car.progress, lateral, camera.lateral_offset])
			var ground := level.get_node("Ground") as TileMapLayer
			var map_height := ground.get_used_rect().size.y * ground.tile_set.tile_size.y
			check(clipped.is_empty(), "%s en %d×%d (viewport de alto %.0f): ningún límite del mapa recorta el eje vertical (limit_top %d, limit_bottom %d, alto del mapa %d px)%s"
				% [path.get_file(), window_size.x, window_size.y, window_data[1], camera.limit_top, camera.limit_bottom,
					map_height, "" if clipped.is_empty() else ": en %d de %d puntos, el primero %s" % [clipped.size(), LIMIT_SPOTS.size(), clipped[0]]])
			await close_level()
