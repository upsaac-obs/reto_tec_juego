# Creación y desarrollo: Dylan Isaac Mancilla López
extends TestCase
## AudioManager: buses, efectos, bucles y música (los .wav/.ogg de tools/gen_*.py).


func run() -> void:
	check(AudioServer.get_bus_index(AudioManager.BUS_MUSIC) != -1, "existe el bus de música")
	check(AudioServer.get_bus_index(AudioManager.BUS_SFX) != -1, "existe el bus de efectos")
	var voice_bus := AudioServer.get_bus_index(AudioManager.BUS_VOICE)
	check(voice_bus != -1 and AudioServer.get_bus_effect(voice_bus, 0) is AudioEffectHardLimiter, "existe el bus de voz, con limitador")
	check(AudioServer.get_bus_volume_db(voice_bus) > AudioServer.get_bus_volume_db(AudioServer.get_bus_index(AudioManager.BUS_MUSIC)) + 20.0, "la voz va muy por encima de la música")
	check(Feedback._voice.bus == AudioManager.BUS_VOICE, "el copiloto habla por el bus de voz")

	var missing: PackedStringArray = []
	for sfx in ["brake", "horn", "celebration", "fault", "phone_ring", "phone_vibrate",
			"lights_on", "door_open", "bus_stop", "coin", "good"]:
		if not ResourceLoader.exists(AudioManager.SFX_PATH % sfx):
			missing.append(sfx)
	check(missing.is_empty(), "existen todos los efectos %s" % missing)

	var no_loop: PackedStringArray = []
	for loop_name: StringName in AudioManager.LOOPS:
		var wav := load(AudioManager.SFX_PATH % AudioManager.LOOPS[loop_name]) as AudioStreamWAV
		if wav == null or wav.loop_mode != AudioStreamWAV.LOOP_FORWARD:
			no_loop.append(loop_name)
	check(no_loop.is_empty(), "los .wav de bucle se importan en bucle %s" % no_loop)

	for path in AudioManager.MUSIC_LEVELS:
		var music := load(path) as AudioStreamOggVorbis
		check(music != null and music.loop, "%s se importa en bucle" % path.get_file())
	var picks: Array[String] = []
	for i in 12:
		picks.append(AudioManager.pick_level_music())
	var repeated := false
	for i in range(1, picks.size()):
		repeated = repeated or picks[i] == picks[i - 1]
	check(not repeated, "la música del nivel no repite la misma dos veces seguidas")
	var distinct := {}
	for pick in picks:
		distinct[pick] = true
	check(distinct.size() >= 3, "la música del nivel va cambiando entre varias canciones")
	check(ResourceLoader.exists(AudioManager.MUSIC_CREDITS), "existe la música de los créditos")

	AudioManager.play_sfx(&"horn")
	AudioManager.start_loop(&"engine")
	AudioManager.start_loop(&"engine")
	check(AudioManager.is_loop_playing(&"engine"), "el motor suena en bucle")
	AudioManager.set_loop_pitch(&"engine", 1.4)
	AudioManager.stop_loop(&"engine")
	check(not AudioManager.is_loop_playing(&"engine"), "stop_loop lo para")
	AudioManager.start_loop(&"rain")
	AudioManager.start_loop(&"turn_signal")
	AudioManager.stop_all_loops()
	check(not AudioManager.is_loop_playing(&"rain") and not AudioManager.is_loop_playing(&"turn_signal"),
			"stop_all_loops para todos")

	AudioManager.play_music()
	check(AudioManager.is_music_playing(), "play_music empieza la música")
	AudioManager.set_music_enabled(false)
	check(AudioServer.is_bus_mute(AudioServer.get_bus_index(AudioManager.BUS_MUSIC)), "set_music_enabled(false) apaga la música")
	AudioManager.set_music_enabled(true)
	AudioManager.stop_music()
	await wait(AudioManager.music_fade + 0.2)
	check(not AudioManager.is_music_playing(), "stop_music la para con fundido")

	# Voces del copiloto: si falta alguna solo se avisa (otras ramas agregan
	# claves a textos.csv; se generan con python3 tools/gen_voces.py).
	var f := FileAccess.open("res://i18n/textos.csv", FileAccess.READ)
	var sin_voz: PackedStringArray = []
	f.get_csv_line()
	while not f.eof_reached():
		var row := f.get_csv_line()
		if row.size() > 0 and row[0] != "" and not ResourceLoader.exists("res://assets/audio/voz/%s.ogg" % row[0]):
			sin_voz.append(row[0])
	if not sin_voz.is_empty():
		print("  AVISO claves sin voz (corre tools/gen_voces.py): %s" % ", ".join(sin_voz))
	check(ResourceLoader.exists("res://assets/audio/voz/FALTA_ALTO.ogg"), "hay voces generadas")
