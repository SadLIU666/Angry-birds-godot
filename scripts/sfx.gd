extends Node
## Procedurally synthesized SFX + BGM (no external audio files).
var players: Array[AudioStreamPlayer] = []
var cache := {}
var volume := 0.9
var bgm_player: AudioStreamPlayer

func _ready() -> void:
	for i in 16:
		var p := AudioStreamPlayer.new()
		add_child(p)
		players.append(p)
	bgm_player = AudioStreamPlayer.new()
	bgm_player.volume_db = -16.0
	add_child(bgm_player)
	bgm_player.stream = _make_bgm()
	bgm_player.play()

func set_volume(v: float) -> void:
	volume = v
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(v, 0.001)))
	AudioServer.set_bus_mute(0, v <= 0.01)

func play(name: String, pitch := 1.0, vol_db := 0.0) -> void:
	if volume <= 0.01:
		return
	if not cache.has(name):
		cache[name] = _synth(name)
	for p in players:
		if not p.playing:
			p.stream = cache[name]
			p.pitch_scale = pitch * randf_range(0.94, 1.06)
			p.volume_db = vol_db
			p.play()
			return

func _wav(samples: PackedByteArray, rate := 22050) -> AudioStreamWAV:
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_8_BITS
	w.mix_rate = rate
	w.data = samples
	return w

func _synth(name: String) -> AudioStreamWAV:
	var rate := 22050
	var dur := 0.3
	match name:
		"launch": dur = 0.45
		"explode": dur = 0.9
		"pig_die": dur = 0.5
		"win": dur = 1.2
		"lose": dur = 0.9
		"stretch": dur = 0.25
		"skill": dur = 0.4
		"freeze": dur = 0.5
		"zap": dur = 0.35
		"portal": dur = 0.5
		"spring": dur = 0.35
	var n := int(rate * dur)
	var data := PackedByteArray()
	data.resize(n)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(name)
	for i in n:
		var t := float(i) / rate
		var k := float(i) / n
		var env := 1.0 - k
		var s := 0.0
		match name:
			"launch":
				s = sin(TAU * (300.0 + 900.0 * k) * t) * env
			"stretch":
				s = sin(TAU * (120.0 + 160.0 * k) * t) * 0.5 * sin(PI * k)
			"explode":
				s = (rng.randf_range(-1, 1) * 0.8 + sin(TAU * 55.0 * t) * 0.7) * env * env
			"hit_wood":
				s = sin(TAU * 180.0 * t) * env * env + rng.randf_range(-0.3, 0.3) * env
			"hit_glass":
				s = sin(TAU * (2400.0 + rng.randf_range(-400, 400)) * t) * env * env
			"hit_stone":
				s = sin(TAU * 95.0 * t) * env * env + rng.randf_range(-0.2, 0.2) * env
			"pig_die":
				s = sin(TAU * (700.0 - 450.0 * k) * t) * env
			"pig_hurt":
				s = sin(TAU * (520.0 + 200.0 * sin(TAU * 9.0 * t)) * t) * env * 0.7
			"skill":
				s = sin(TAU * (600.0 + 800.0 * k) * t) * sin(PI * k)
			"freeze":
				s = sin(TAU * (1800.0 - 900.0 * k) * t) * env * 0.6
			"zap":
				s = sign(sin(TAU * 1400.0 * t)) * 0.35 * env + rng.randf_range(-0.4, 0.4) * env
			"portal":
				s = sin(TAU * (400.0 + 1200.0 * sin(PI * k)) * t) * sin(PI * k)
			"spring":
				s = sin(TAU * (200.0 + 700.0 * k * k) * t) * env
			"win":
				var notes := [523.25, 659.25, 783.99, 1046.5]
				var idx := mini(int(k * 4.0), 3)
				s = sin(TAU * notes[idx] * t) * 0.7 * (1.0 - k * 0.5)
			"lose":
				var notes2 := [392.0, 329.63, 261.63]
				var idx2 := mini(int(k * 3.0), 2)
				s = sin(TAU * notes2[idx2] * t) * 0.6 * env
			"click":
				s = sin(TAU * 900.0 * t) * env * env
			"star":
				s = sin(TAU * 1568.0 * t) * env
			_:
				s = sin(TAU * 440.0 * t) * env
		data[i] = int(clampf(s, -1.0, 1.0) * 110.0) + 128
	return _wav(data, rate)

func _make_bgm() -> AudioStreamWAV:
	# Cheerful plucked arpeggio loop, C major pentatonic.
	var rate := 22050
	var bpm := 112.0
	var beat := 60.0 / bpm
	var bars := 4
	var n := int(rate * beat * 4 * bars)
	var data := PackedByteArray()
	data.resize(n)
	var chords := [[261.63, 329.63, 392.0], [220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 246.94, 293.66]]
	for i in n:
		var t := float(i) / rate
		var bar := int(t / (beat * 4)) % bars
		var step := int(t / (beat * 0.5)) % 8
		var chord: Array = chords[bar]
		var freq: float = chord[step % 3] * (2.0 if step >= 6 else 1.0)
		var lt := fmod(t, beat * 0.5)
		var env := exp(-lt * 9.0)
		var s := sin(TAU * freq * t) * env * 0.5 + sin(TAU * chord[0] * 0.5 * t) * 0.16
		data[i] = int(clampf(s, -1.0, 1.0) * 90.0) + 128
	var w := _wav(data, rate)
	w.loop_mode = AudioStreamWAV.LOOP_FORWARD
	w.loop_begin = 0
	w.loop_end = n
	return w
