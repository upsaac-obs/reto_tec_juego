# Creación y desarrollo: Dylan Isaac Mancilla López
extends TestCase
## Cola del copiloto: un mensaje no corta al que está hablando; espera su turno.
## Una falta o un show_info con interrupt sí cortan.


func run() -> void:
	var level := await open_scene("res://levels/test_street.tscn")
	var bubble: CopilotBubble = Feedback._bubble
	var label := bubble.get_node("%MessageLabel") as Label
	var voice: AudioStreamPlayer = Feedback._voice
	Feedback.clear()

	Feedback.show_info("PONTE_CINTURON")
	await frames(1)
	Feedback.show_info("CINTURON_LISTO")
	await frames(1)
	check(label.text == tr("PONTE_CINTURON") and Feedback._current_key == "PONTE_CINTURON",
		"el segundo mensaje no corta al primero")
	check(Feedback._queue.size() == 1, "el segundo espera en la cola")
	Feedback.show_info("CINTURON_LISTO")
	Feedback.show_info("PONTE_CINTURON")
	check(Feedback._queue.size() == 1, "no se forma dos veces la misma clave ni la que está sonando")
	await wait(Feedback.message_duration("PONTE_CINTURON") + 0.1)
	check(label.text == tr("CINTURON_LISTO") and Feedback._current_key == "CINTURON_LISTO",
		"al terminar el primero sigue el de la cola")
	check(voice.playing or Feedback._voice_for("CINTURON_LISTO") == null, "y suena su voz")
	await wait(Feedback.message_duration("CINTURON_LISTO") + 0.1)
	check(not Feedback.is_speaking(), "con la cola vacía el copiloto se calla")

	# Tope: con más de max_queued esperando se va el más viejo.
	Feedback.show_info("PONTE_CINTURON")
	for key in ["CINTURON_LISTO", "BIEN_ALTO", "BIEN_PEATON"]:
		Feedback.show_info(key)
	var queued: Array = []
	for q: Array in Feedback._queue:
		queued.append(q[0])
	check(queued == ["BIEN_ALTO", "BIEN_PEATON"], "la cola guarda los %d más nuevos (%s)" % [Feedback.max_queued, str(queued)])

	# Una falta corta al que habla y pausa; después sigue la cola.
	var hold := Feedback.message_duration("FALTA_ALTO")
	Feedback.show_infraction("FALTA_ALTO")
	await frames(1)
	check(label.text == tr("FALTA_ALTO") and get_tree().paused, "la falta interrumpe y pausa")
	await wait(hold + 0.1)
	check(Feedback._current_key == "BIEN_ALTO", "después de la falta sigue la cola")

	# show_info con interrupt corta al que habla.
	Feedback.show_info("CELULAR_TAPA", true)
	await frames(1)
	check(Feedback._current_key == "CELULAR_TAPA", "interrupt corta al mensaje actual")

	# El +10 y el sonido salen al momento aunque la frase espere.
	var points := bubble.get_node("%PointsPopup") as Label
	Feedback.show_good_action("BIEN_PEATON", 10)
	await frames(1)
	check(points.visible and points.text == "+10", "el +10 sale aunque la frase espere turno")

	Feedback.clear()
	check(not Feedback.is_speaking(), "clear vacía la cola")

	# La música baja mientras habla el copiloto y regresa al terminar.
	var bus := AudioServer.get_bus_index(AudioManager.BUS_MUSIC)
	await wait(AudioManager.duck_release + 0.3)
	Feedback.show_info("PONTE_CINTURON")
	await wait(0.4)
	check(AudioServer.get_bus_volume_db(bus) < AudioManager.music_volume_db - 5.0, "la música baja cuando habla el copiloto")
	await wait(Feedback.message_duration("PONTE_CINTURON") + AudioManager.duck_release + 0.2)
	check(absf(AudioServer.get_bus_volume_db(bus) - AudioManager.music_volume_db) < 0.5, "y regresa a su volumen al terminar")
	await close_scene(level)
