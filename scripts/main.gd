extends Node2D
## 愤怒小鸟大作战 · Godot版 — main game controller.
const Levels = preload("res://scripts/levels.gd")
const Entity = preload("res://scripts/entity.gd")
const Sfx = preload("res://scripts/sfx.gd")

const GROUND_Y := 640.0
const SLING_POS := Vector2(240, 560)
const WORLD_W := 2400.0

var sfx: Node
var camera: Camera2D
var bg_far: Sprite2D
var bg_mid: Sprite2D
var world_node: Node2D
var fx_node: Node2D

var state := "menu"  # menu, levels, dex, playing, paused, result
var level_idx := 0
var level_data: Dictionary = {}
var birds_queue: Array = []
var current_bird: RigidBody2D = null
var bird_state := "idle"  # idle(loaded), aiming, flying, done
var skill_used := false
var pigs_alive := 0
var score := 0
var combo := 0
var combo_timer := 0.0
var wind := 0.0
var egg_saved := false
var egg_broken := false
var settle_timer := 0.0
var flight_timer := 0.0
var drag_start := Vector2.ZERO
var panning := false
var cam_target := Vector2(640, 360)
var shake := 0.0
var slowmo := 0.0
var portals: Array = []
var fans: Array = []
var antigravs: Array = []
var springs: Array = []
var platforms: Array = []
var heal_timer := 0.0
var test_mode := false
var test_shot_done := false

var save := {"unlocked": 1, "stars": {}, "best": {}, "volume": 0.9, "vibrate": true, "eggs": 0}

# UI refs
var ui: CanvasLayer
var hud: Control
var score_label: Label
var bird_label: Label
var wind_label: Label
var tip_label: Label
var menu_panel: Control
var level_panel: Control
var dex_panel: Control
var result_panel: Control
var pause_panel: Control

func _ready() -> void:
	add_to_group("game")
	randomize()
	_load_save()
	sfx = Sfx.new()
	add_child(sfx)
	sfx.set_volume(save.volume)
	camera = Camera2D.new()
	camera.position = cam_target
	add_child(camera)
	camera.make_current()
	bg_far = Sprite2D.new(); bg_far.z_index = -100; add_child(bg_far)
	bg_mid = Sprite2D.new(); bg_mid.z_index = -90; add_child(bg_mid)
	world_node = Node2D.new(); add_child(world_node)
	fx_node = Node2D.new(); fx_node.z_index = 50; add_child(fx_node)
	_build_ui()
	var args := OS.get_cmdline_user_args()
	if "--test" in args or "--test-all" in args:
		test_mode = true
		_run_test("--test-all" in args)
	else:
		_show_menu()
		_load_level(0, true)  # scenic backdrop behind menu

# ---------------- save ----------------
func _load_save() -> void:
	var cfg := ConfigFile.new()
	if cfg.load("user://save.cfg") == OK:
		for k in save.keys():
			save[k] = cfg.get_value("game", k, save[k])

func _write_save() -> void:
	var cfg := ConfigFile.new()
	for k in save.keys():
		cfg.set_value("game", k, save[k])
	cfg.save("user://save.cfg")

# ---------------- helpers ----------------
func _tex(path: String) -> Texture2D:
	if ResourceLoader.exists(path):
		return load(path)
	return null

func _sprite(path: String, size: Vector2) -> Sprite2D:
	var s := Sprite2D.new()
	var t := _tex(path)
	if t:
		s.texture = t
		s.scale = size / t.get_size()
	return s

func _phys(friction: float, bounce: float) -> PhysicsMaterial:
	var m := PhysicsMaterial.new()
	m.friction = friction
	m.bounce = bounce
	return m

const MATS := {
	"glass": {"hp": 55.0, "density": 0.55, "friction": 0.35, "score": 300, "sfx": "hit_glass"},
	"wood": {"hp": 110.0, "density": 0.8, "friction": 0.7, "score": 400, "sfx": "hit_wood"},
	"ice": {"hp": 70.0, "density": 0.6, "friction": 0.05, "score": 350, "sfx": "hit_glass"},
	"stone": {"hp": 240.0, "density": 1.6, "friction": 0.85, "score": 600, "sfx": "hit_stone"},
	"metal": {"hp": 380.0, "density": 2.2, "friction": 0.5, "score": 800, "sfx": "hit_stone"},
}

func _make_block(mat: String, pos: Vector2, size: Vector2, rot: float) -> RigidBody2D:
	var info: Dictionary = MATS[mat]
	var b := Entity.new()
	b.setup("block", mat, info.hp * (size.x * size.y) / 6000.0, info.score)
	b.position = pos
	b.rotation = rot
	b.mass = info.density * size.x * size.y / 3600.0
	b.physics_material_override = _phys(info.friction, 0.05)
	b.continuous_cd = RigidBody2D.CCD_MODE_CAST_RAY
	var cs := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = size
	cs.shape = shape
	b.add_child(cs)
	var spr := _sprite("res://assets/sprites/mat_%s.png" % mat, size)
	b.add_child(spr)
	b.sprite = spr
	b.died.connect(_on_entity_died)
	b.damaged.connect(_on_entity_damaged)
	world_node.add_child(b)
	return b

func _make_pig(id: String, pos: Vector2) -> RigidBody2D:
	var info: Dictionary = Levels.PIGS[id]
	var r: float = info.r
	var p := Entity.new()
	p.setup("pig", id, info.hp, info.score)
	p.position = pos
	p.mass = 0.9 * r / 26.0
	p.physics_material_override = _phys(0.05 if id == "icepig" else 0.75, 0.25)
	p.continuous_cd = RigidBody2D.CCD_MODE_CAST_RAY
	p.shield_front = id == "shieldpig"
	p.spring_body = id == "spring"
	p.balloon = id == "balloon"
	p.flypig = id == "flypig"
	p.doctor = id == "doctor"
	p.builder = id == "builder"
	p.bomb_on_death = id == "bombpig"
	p.king = id == "king"
	var cs := CollisionShape2D.new()
	var shape := CircleShape2D.new()
	shape.radius = r
	cs.shape = shape
	p.add_child(cs)
	var spr := _sprite("res://assets/sprites/pig_%s.png" % id, Vector2(r * 2.5, r * 2.5))
	p.add_child(spr)
	p.sprite = spr
	p.died.connect(_on_entity_died)
	p.damaged.connect(_on_entity_damaged)
	world_node.add_child(p)
	pigs_alive += 1
	return p

func _make_prop(item: Dictionary) -> void:
	var t: String = item.t
	var pos := Vector2(item.x, item.y)
	match t:
		"tnt", "egg", "golden_egg", "boulder":
			var e := Entity.new()
			var hp := 30.0 if t == "tnt" else (45.0 if t != "boulder" else 500.0)
			e.setup(t, t, hp, 1000 if t == "tnt" else 0)
			e.position = pos
			e.mass = 2.2 if t == "boulder" else 0.8
			e.physics_material_override = _phys(0.6, 0.1)
			var cs := CollisionShape2D.new()
			if t == "boulder":
				var c := CircleShape2D.new(); c.radius = 38; cs.shape = c
			else:
				var r := RectangleShape2D.new(); r.size = Vector2(56, 56); cs.shape = r
			e.add_child(cs)
			var spr := _sprite("res://assets/sprites/%s.png" % t, Vector2(84, 84) if t == "boulder" else Vector2(64, 64))
			e.add_child(spr)
			e.sprite = spr
			e.died.connect(_on_entity_died)
			world_node.add_child(e)
		"spring":
			var area := Area2D.new()
			area.position = pos
			var cs := CollisionShape2D.new()
			var r := RectangleShape2D.new(); r.size = Vector2(96, 36); cs.shape = r
			area.add_child(cs)
			area.add_child(_sprite("res://assets/sprites/spring.png", Vector2(110, 70)))
			world_node.add_child(area)
			springs.append(area)
		"portal":
			var a := Node2D.new(); a.position = pos
			a.add_child(_sprite("res://assets/sprites/portal.png", Vector2(130, 130)))
			var b := Node2D.new(); b.position = Vector2(item.x2, item.y2)
			b.add_child(_sprite("res://assets/sprites/portal.png", Vector2(130, 130)))
			world_node.add_child(a); world_node.add_child(b)
			portals.append({"a": a, "b": b, "cool": 0.0})
		"fan":
			var f := Node2D.new(); f.position = pos
			var spr := _sprite("res://assets/sprites/fan.png", Vector2(120, 120))
			f.add_child(spr)
			# stand
			var stand := _make_static(Vector2(pos.x, (pos.y + GROUND_Y) / 2), Vector2(26, GROUND_Y - pos.y), "wood")
			world_node.add_child(f)
			fans.append({"node": f, "spr": spr, "dir": float(item.get("dir", 1.0))})
		"antigrav":
			var area := Area2D.new()
			area.position = pos
			area.gravity_space_override = Area2D.SPACE_OVERRIDE_REPLACE
			area.gravity = -620.0
			area.gravity_direction = Vector2(0, 1)
			var cs := CollisionShape2D.new()
			var r := RectangleShape2D.new(); r.size = Vector2(item.w, item.h); cs.shape = r
			area.add_child(cs)
			world_node.add_child(area)
			antigravs.append({"node": area, "rect": Rect2(pos - Vector2(item.w, item.h) / 2, Vector2(item.w, item.h))})
			queue_redraw()
		"platform":
			var body := AnimatableBody2D.new()
			body.position = pos
			var cs := CollisionShape2D.new()
			var r := RectangleShape2D.new(); r.size = Vector2(item.w, 26); cs.shape = r
			body.add_child(cs)
			body.add_child(_sprite("res://assets/sprites/mat_metal.png", Vector2(item.w, 26)))
			world_node.add_child(body)
			platforms.append({"body": body, "from": pos, "dx": float(item.get("dx", 0.0)),
				"dy": float(item.get("dy", 0.0)), "period": float(item.get("period", 3.0)), "t": randf() * 3.0})
		"lava":
			var area := Area2D.new()
			area.position = Vector2(pos.x, GROUND_Y + 14)
			var cs := CollisionShape2D.new()
			var r := RectangleShape2D.new(); r.size = Vector2(item.w, 40); cs.shape = r
			area.add_child(cs)
			world_node.add_child(area)
			area.body_entered.connect(_on_lava_body)
			queue_redraw()

func _make_static(pos: Vector2, size: Vector2, mat: String) -> StaticBody2D:
	var b := StaticBody2D.new()
	b.position = pos
	b.physics_material_override = _phys(0.9, 0.0)
	var cs := CollisionShape2D.new()
	var r := RectangleShape2D.new(); r.size = size; cs.shape = r
	b.add_child(cs)
	b.add_child(_sprite("res://assets/sprites/mat_%s.png" % mat, size))
	world_node.add_child(b)
	return b

func _on_lava_body(body: Node2D) -> void:
	if body is RigidBody2D and body.has_method("take_damage"):
		body.take_damage(9999.0, body.global_position, true)
		spawn_particles(body.global_position, Color(1, 0.45, 0.1), 18)
		sfx.play("explode", 1.3, -6)
	elif body.is_in_group("bird"):
		spawn_particles(body.global_position, Color(1, 0.45, 0.1), 18)
		body.queue_free()
		if body == current_bird:
			current_bird = null
			bird_state = "done"
			settle_timer = 0.6

# ---------------- level loading ----------------
func _clear_world() -> void:
	for c in world_node.get_children():
		c.queue_free()
	portals.clear(); fans.clear(); antigravs.clear(); springs.clear(); platforms.clear()
	pigs_alive = 0
	current_bird = null
	egg_saved = false; egg_broken = false

func _load_level(idx: int, scenic := false) -> void:
	_clear_world()
	level_idx = idx
	var all := Levels.levels()
	level_data = all[idx]
	wind = float(level_data.get("wind", 0.0))
	score = 0; combo = 0
	birds_queue = (level_data.birds as Array).duplicate()
	var world: Dictionary = Levels.WORLDS[level_data.world]
	var far_t := _tex("res://assets/bg/world_%s_far.png" % world.bg)
	if far_t == null:
		far_t = _tex("res://assets/bg/bg_%s.png" % world.bg)
	var mid_t := _tex("res://assets/bg/world_%s_mid.png" % world.bg)
	bg_far.texture = far_t
	bg_mid.texture = mid_t
	# ground + walls
	_make_static(Vector2(WORLD_W / 2, GROUND_Y + 60), Vector2(WORLD_W + 800, 120), "wood").get_child(1).visible = false
	_make_static(Vector2(-160, 200), Vector2(60, 1000), "stone").get_child(1).visible = false
	# slingshot visual
	var sling := _sprite("res://assets/sprites/slingshot.png", Vector2(90, 130))
	sling.position = Vector2(SLING_POS.x, GROUND_Y - 62)
	sling.z_index = 5
	world_node.add_child(sling)
	for item in level_data.items:
		match item.t:
			"block":
				_make_block(item.mat, Vector2(item.x, item.y), Vector2(item.w, item.h), float(item.get("rot", 0.0)))
			"pig":
				_make_pig(item.id, Vector2(item.x, item.y))
			_:
				_make_prop(item)
	cam_target = Vector2(900, 360)
	camera.position = cam_target
	camera.zoom = Vector2(0.72, 0.72)
	if not scenic:
		_next_bird()
		_update_hud()
		tip_label.text = "第%d关 %s｜%s" % [idx + 1, level_data.name, level_data.tip]
		tip_label.visible = true
	queue_redraw()

func _next_bird() -> void:
	if birds_queue.is_empty():
		bird_state = "done"
		settle_timer = 1.2
		_update_hud()
		return
	var id: String = birds_queue.pop_front()
	var info: Dictionary = Levels.BIRDS[id]
	var b := RigidBody2D.new()
	b.add_to_group("bird")
	b.set_meta("bird_id", id)
	b.position = SLING_POS
	b.mass = info.mass
	b.freeze = true
	b.continuous_cd = RigidBody2D.CCD_MODE_CAST_RAY
	b.physics_material_override = _phys(0.55, 0.35)
	b.contact_monitor = true
	b.max_contacts_reported = 4
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new(); c.radius = info.r; cs.shape = c
	b.add_child(cs)
	var spr := _sprite("res://assets/sprites/bird_%s.png" % id, Vector2(info.r * 2.6, info.r * 2.6))
	b.add_child(spr)
	world_node.add_child(b)
	current_bird = b
	bird_state = "idle"
	skill_used = false
	flight_timer = 0.0
	cam_target = Vector2(700, 370)
	_update_hud()

func _launch(vel: Vector2) -> void:
	if current_bird == null:
		return
	current_bird.freeze = false
	current_bird.linear_velocity = vel
	current_bird.angular_velocity = -vel.x * 0.004
	bird_state = "flying"
	flight_timer = 0.0
	sfx.play("launch")
	spawn_particles(SLING_POS, Color(1, 1, 1, 0.7), 10)
	if save.vibrate:
		Input.vibrate_handheld(30)
	_update_hud()

# ---------------- damage / death / score ----------------
func _add_score(v: int, pos: Vector2) -> void:
	combo += 1
	combo_timer = 2.5
	var mult := 1.0 + minf(combo - 1, 10) * 0.1
	var gained := int(v * mult)
	score += gained
	_float_text(pos, "+%d" % gained, Color(1, 0.9, 0.3) if combo < 5 else Color(1, 0.55, 0.2))
	_update_hud()

func _on_entity_damaged(e: RigidBody2D, amount: float) -> void:
	if amount > 14.0:
		var sname := "hit_wood"
		if e.kind == "block":
			sname = MATS[e.sub].sfx
		elif e.kind == "pig":
			sname = "pig_hurt"
		sfx.play(sname, randf_range(0.9, 1.15), clampf(-14.0 + amount * 0.12, -14.0, 0.0))
		spawn_particles(e.global_position, Color(0.85, 0.75, 0.6), mini(int(amount / 8.0), 10))

func _on_entity_died(e: RigidBody2D) -> void:
	spawn_particles(e.global_position, Color(0.6, 0.95, 0.45) if e.kind == "pig" else Color(0.8, 0.7, 0.55), 22)
	if e.kind == "pig":
		pigs_alive -= 1
		sfx.play("pig_die")
		_add_score(e.score_value, e.global_position)
		if e.bomb_on_death:
			_explode(e.global_position, 190.0, 260.0)
		if pigs_alive <= 0 and state == "playing":
			settle_timer = 1.6
	elif e.kind == "tnt":
		_explode(e.global_position, 230.0, 320.0)
	elif e.kind == "golden_egg":
		egg_broken = true
		_float_text(e.global_position, "金蛋碎了!", Color(1, 0.4, 0.3))
		sfx.play("hit_glass", 0.8)
	elif e.kind == "egg":
		_float_text(e.global_position, "蛋碎了", Color(1, 0.8, 0.5))
	else:
		_add_score(e.score_value, e.global_position)
		sfx.play("hit_wood", 1.2, -8)

func _explode(pos: Vector2, radius: float, power: float) -> void:
	sfx.play("explode")
	shake = minf(shake + 14.0, 22.0)
	spawn_particles(pos, Color(1, 0.6, 0.15), 46)
	spawn_particles(pos, Color(0.35, 0.32, 0.3), 26)
	_ring(pos, radius, Color(1, 0.75, 0.3, 0.8))
	for body in world_node.get_children():
		if body is RigidBody2D and not body.is_queued_for_deletion():
			var d: float = body.global_position.distance_to(pos)
			if d < radius:
				var dir: Vector2 = (body.global_position - pos).normalized()
				if dir == Vector2.ZERO:
					dir = Vector2.UP
				var fall: float = 1.0 - d / radius
				body.apply_central_impulse((dir * 780.0 + Vector2(0, -260)) * fall * body.mass)
				if body.has_method("take_damage"):
					body.take_damage(power * fall, pos, true)

func king_throw(from_pos: Vector2) -> void:
	if state != "playing":
		return
	_float_text(from_pos + Vector2(0, -80), "绿猪王筑墙!", Color(0.7, 1, 0.6))
	_make_block("wood", from_pos + Vector2(-120, -40), Vector2(22, 110), 0.0)
	sfx.play("hit_wood", 0.8)

# ---------------- skills ----------------
func _use_skill() -> void:
	if bird_state != "flying" or skill_used or current_bird == null or not is_instance_valid(current_bird):
		return
	var id: String = current_bird.get_meta("bird_id")
	if id == "rainbow":
		id = ["flame", "frost", "volt", "bomb", "tornado", "bubble"][randi() % 6]
		_float_text(current_bird.global_position, "彩虹技能!", Color(1, 0.6, 0.9))
	skill_used = true
	sfx.play("skill")
	var pos := current_bird.global_position
	match id:
		"flame":
			_ring(pos, 200, Color(1, 0.5, 0.15, 0.85))
			for body in world_node.get_children():
				if body is RigidBody2D and body.has_method("take_damage") and body.global_position.distance_to(pos) < 210.0:
					if body.has_method("take_damage") and body.kind == "block" and body.sub == "wood":
						body.burning = 4.0
					body.take_damage(45.0, pos, true)
			spawn_particles(pos, Color(1, 0.55, 0.15), 40)
		"frost":
			sfx.play("freeze")
			_ring(pos, 230, Color(0.6, 0.9, 1, 0.85))
			for body in world_node.get_children():
				if body is RigidBody2D and body.has_method("take_damage") and body.global_position.distance_to(pos) < 240.0:
					body.frozen = 5.0
					body.take_damage(25.0, pos, true)
			spawn_particles(pos, Color(0.75, 0.93, 1), 40)
		"volt":
			sfx.play("zap")
			var targets: Array = []
			for body in world_node.get_children():
				if body is RigidBody2D and body.has_method("take_damage") and body.kind == "pig" and body.global_position.distance_to(pos) < 430.0:
					targets.append(body)
			targets.sort_custom(func(a, b): return a.global_position.distance_to(pos) < b.global_position.distance_to(pos))
			var from := pos
			for i in mini(targets.size(), 4):
				_lightning(from, targets[i].global_position)
				targets[i].take_damage(85.0, from, true)
				from = targets[i].global_position
			if targets.is_empty():
				_lightning(pos, pos + Vector2(160, 60))
		"magnet":
			_ring(pos, 300, Color(1, 0.4, 0.45, 0.8))
			for body in world_node.get_children():
				if body is RigidBody2D and body != current_bird and body.global_position.distance_to(pos) < 330.0:
					var pull := 1500.0 if (body.has_method("take_damage") and body.kind == "block" and body.sub == "metal") else 650.0
					body.apply_central_impulse((pos - body.global_position).normalized() * pull * body.mass)
		"drill":
			current_bird.linear_velocity = Vector2(current_bird.linear_velocity.x * 0.4, 900)
			spawn_particles(pos, Color(0.7, 0.55, 0.35), 24)
			await get_tree().create_timer(0.55).timeout
			if is_instance_valid(current_bird):
				current_bird.global_position.y = minf(current_bird.global_position.y, GROUND_Y - 30)
				_explode(current_bird.global_position, 200.0, 240.0)
				current_bird.linear_velocity = Vector2(320, -760)
		"bubble":
			_ring(pos, 210, Color(1, 0.7, 0.9, 0.85))
			for body in world_node.get_children():
				if body is RigidBody2D and body != current_bird and body.global_position.distance_to(pos) < 230.0:
					body.apply_central_impulse(Vector2(randf_range(-60, 60), -980) * body.mass)
					if body.has_method("take_damage") and body.kind == "pig":
						body.balloon = true
			spawn_particles(pos, Color(1, 0.8, 0.95), 34)
		"boomerang":
			current_bird.linear_velocity = Vector2(-absf(current_bird.linear_velocity.x) - 260.0, -420)
			current_bird.angular_velocity = 14.0
		"split":
			for dy in [-190.0, 190.0]:
				var clone := _spawn_bird_clone("split", pos + Vector2(0, dy * 0.12),
					current_bird.linear_velocity + Vector2(60, dy))
				clone.mass = 0.7
		"dash":
			var dir := current_bird.linear_velocity.normalized()
			if dir == Vector2.ZERO:
				dir = Vector2.RIGHT
			current_bird.linear_velocity = dir * 1450.0
			spawn_particles(pos, Color(1, 0.9, 0.4), 26)
		"bomb":
			_explode(pos, 260.0, 340.0)
			current_bird.queue_free()
			current_bird = null
			bird_state = "done"
			settle_timer = 1.4
		"boulder":
			current_bird.mass = 7.0
			current_bird.linear_velocity = Vector2(current_bird.linear_velocity.x * 0.5, 980)
			shake = minf(shake + 8.0, 18.0)
		"shield":
			_ring(pos, 240, Color(1, 0.95, 0.6, 0.9))
			for body in world_node.get_children():
				if body is RigidBody2D and body != current_bird and body.global_position.distance_to(pos) < 250.0:
					if body.has_method("take_damage") and body.kind in ["egg", "golden_egg"]:
						body.hp = body.max_hp * 3.0
						egg_saved = true
						_float_text(body.global_position, "金蛋守护!", Color(1, 0.9, 0.4))
					elif body.has_method("take_damage"):
						body.apply_central_impulse((body.global_position - pos).normalized() * 700.0 * body.mass)
						body.take_damage(40.0, pos, true)
		"portal":
			sfx.play("portal")
			spawn_particles(pos, Color(0.75, 0.6, 1), 30)
			current_bird.global_position += Vector2(340, -60)
			current_bird.linear_velocity = Vector2(maxf(current_bird.linear_velocity.x, 620.0), -240)
			spawn_particles(current_bird.global_position, Color(0.75, 0.6, 1), 30)
		"tornado":
			_ring(pos, 280, Color(0.7, 0.95, 0.9, 0.8))
			for body in world_node.get_children():
				if body is RigidBody2D and body != current_bird and body.global_position.distance_to(pos) < 300.0:
					var tang: Vector2 = (body.global_position - pos).normalized().rotated(PI / 2)
					body.apply_central_impulse((tang * 620.0 + Vector2(0, -720)) * body.mass)
					body.angular_velocity += randf_range(-6, 6)
			spawn_particles(pos, Color(0.8, 0.97, 0.92), 44)
	_update_hud()

func _spawn_bird_clone(id: String, pos: Vector2, vel: Vector2) -> RigidBody2D:
	var info: Dictionary = Levels.BIRDS[id]
	var b := RigidBody2D.new()
	b.add_to_group("bird")
	b.set_meta("bird_id", id)
	b.position = pos
	b.mass = info.mass
	b.continuous_cd = RigidBody2D.CCD_MODE_CAST_RAY
	b.physics_material_override = _phys(0.55, 0.35)
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new(); c.radius = info.r; cs.shape = c
	b.add_child(cs)
	b.add_child(_sprite("res://assets/sprites/bird_%s.png" % id, Vector2(info.r * 2.6, info.r * 2.6)))
	world_node.add_child(b)
	b.linear_velocity = vel
	return b

# ---------------- fx ----------------
func spawn_particles(pos: Vector2, color: Color, count: int) -> void:
	var p := CPUParticles2D.new()
	p.position = pos
	p.amount = count
	p.lifetime = 0.7
	p.one_shot = true
	p.explosiveness = 0.9
	p.direction = Vector2(0, -1)
	p.spread = 180.0
	p.initial_velocity_min = 90.0
	p.initial_velocity_max = 340.0
	p.gravity = Vector2(0, 620)
	p.scale_amount_min = 2.5
	p.scale_amount_max = 6.0
	p.color = color
	fx_node.add_child(p)
	p.emitting = true
	get_tree().create_timer(1.1).timeout.connect(p.queue_free)

func _float_text(pos: Vector2, text: String, color: Color) -> void:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", 30)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.55))
	l.add_theme_constant_override("shadow_offset_x", 2)
	l.add_theme_constant_override("shadow_offset_y", 2)
	l.position = pos + Vector2(-40, -30)
	l.z_index = 60
	fx_node.add_child(l)
	var tw := create_tween()
	tw.parallel().tween_property(l, "position:y", l.position.y - 70, 1.0)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 1.0)
	tw.tween_callback(l.queue_free)

func _ring(pos: Vector2, radius: float, color: Color) -> void:
	var line := Line2D.new()
	line.width = 7.0
	line.default_color = color
	var pts := PackedVector2Array()
	for i in 41:
		var a := TAU * i / 40.0
		pts.append(pos + Vector2(cos(a), sin(a)) * radius * 0.25)
	line.points = pts
	line.z_index = 55
	fx_node.add_child(line)
	var tw := create_tween()
	tw.tween_method(func(s: float):
		var pp := PackedVector2Array()
		for i in 41:
			var a := TAU * i / 40.0
			pp.append(pos + Vector2(cos(a), sin(a)) * radius * s)
		line.points = pp
		line.modulate.a = 1.0 - s, 0.25, 1.0, 0.42)
	tw.tween_callback(line.queue_free)

func _lightning(a: Vector2, b: Vector2) -> void:
	var line := Line2D.new()
	line.width = 5.0
	line.default_color = Color(1, 0.95, 0.45)
	var pts := PackedVector2Array()
	var segs := 7
	for i in segs + 1:
		var p := a.lerp(b, float(i) / segs)
		if i > 0 and i < segs:
			p += Vector2(randf_range(-26, 26), randf_range(-26, 26))
		pts.append(p)
	line.points = pts
	line.z_index = 56
	fx_node.add_child(line)
	get_tree().create_timer(0.28).timeout.connect(line.queue_free)

# ---------------- process / input ----------------
func _process(delta: float) -> void:
	# parallax background follows camera
	if bg_far.texture:
		var cs := camera.position
		bg_far.position = Vector2(cs.x * 0.88 + 110, 350)
		bg_far.scale = Vector2(1.22, 1.22)
		bg_mid.position = Vector2(cs.x * 0.95 + 45, 378)
		bg_mid.scale = Vector2(1.16, 1.16)
	# camera follow bird
	if bird_state == "flying" and is_instance_valid(current_bird):
		cam_target = Vector2(clampf(current_bird.global_position.x + 260, 640, WORLD_W - 500),
			clampf(current_bird.global_position.y * 0.55 + 180, 300, 430))
		flight_timer += delta
		if flight_timer > 9.0 or current_bird.global_position.x > WORLD_W + 200:
			_finish_bird()
		elif flight_timer > 2.2 and current_bird.linear_velocity.length() < 42.0:
			_finish_bird()
	camera.position = camera.position.lerp(cam_target, minf(delta * 3.2, 1.0))
	if shake > 0.2:
		camera.offset = Vector2(randf_range(-shake, shake), randf_range(-shake, shake))
		shake = lerpf(shake, 0.0, delta * 6.0)
	else:
		camera.offset = Vector2.ZERO
	if combo_timer > 0:
		combo_timer -= delta
		if combo_timer <= 0:
			combo = 0
	# portals
	for p in portals:
		p.cool = maxf(p.cool - delta, 0.0)
		p.a.rotation += delta * 1.6
		p.b.rotation -= delta * 1.6
		if p.cool <= 0 and bird_state == "flying" and is_instance_valid(current_bird):
			for pair in [[p.a, p.b], [p.b, p.a]]:
				if current_bird.global_position.distance_to(pair[0].position) < 62.0:
					current_bird.global_position = pair[1].position + current_bird.linear_velocity.normalized() * 80.0
					p.cool = 1.2
					sfx.play("portal")
					spawn_particles(pair[1].position, Color(0.75, 0.6, 1), 26)
	# fans
	for f in fans:
		f.spr.rotation += delta * 14.0
		if bird_state == "flying" and is_instance_valid(current_bird):
			var d: Vector2 = current_bird.global_position - f.node.position
			if absf(d.y) < 130.0 and d.x * f.dir > 0.0 and absf(d.x) < 560.0:
				current_bird.apply_central_force(Vector2(f.dir * 1150.0 * current_bird.mass, -160.0 * current_bird.mass))
				if randf() < delta * 14.0:
					spawn_particles(f.node.position + Vector2(f.dir * randf_range(60, 300), randf_range(-70, 70)), Color(1, 1, 1, 0.55), 2)
	# springs
	for s in springs:
		for body in s.get_overlapping_bodies():
			if body is RigidBody2D and body.linear_velocity.y > -120.0:
				body.linear_velocity = Vector2(body.linear_velocity.x * 1.15, -980)
				sfx.play("spring")
				spawn_particles(s.position, Color(1, 0.85, 0.4), 14)
	# moving platforms
	for pl in platforms:
		pl.t += delta
		var k := (sin(pl.t * TAU / pl.period) + 1.0) / 2.0
		pl.body.position = pl.from + Vector2(pl.dx, pl.dy) * (k - 0.5) * 2.0
	# doctor / builder auras
	heal_timer += delta
	if heal_timer > 2.0 and state == "playing":
		heal_timer = 0.0
		for body in world_node.get_children():
			if body is RigidBody2D and body.has_method("take_damage") and body.kind == "pig" and (body.doctor or body.builder):
				for other in world_node.get_children():
					if other is RigidBody2D and other != body and other.has_method("take_damage") \
							and other.global_position.distance_to(body.global_position) < 300.0:
						if body.doctor and other.has_method("take_damage") and other.kind == "pig":
							other.hp = minf(other.hp + 16.0, other.max_hp)
							other._update_cracks()
						if body.builder and other.has_method("take_damage") and other.kind == "block":
							other.hp = minf(other.hp + 22.0, other.max_hp)
							other._update_cracks()
	# wind on flying bird
	if bird_state == "flying" and is_instance_valid(current_bird) and wind != 0.0:
		current_bird.apply_central_force(Vector2(wind * current_bird.mass, 0))
	# settle / end checks
	if state == "playing" and settle_timer > 0.0:
		settle_timer -= delta
		if settle_timer <= 0.0:
			_check_end()
	if bird_state == "aiming":
		queue_redraw()

func _finish_bird() -> void:
	if is_instance_valid(current_bird):
		spawn_particles(current_bird.global_position, Color(1, 1, 1, 0.8), 12)
		current_bird.queue_free()
	current_bird = null
	bird_state = "done"
	settle_timer = 1.5

func _check_end() -> void:
	if state != "playing":
		return
	if pigs_alive <= 0:
		_win()
	elif birds_queue.is_empty() and bird_state == "done":
		# wait for physics to settle a bit more if things still moving fast
		var moving := false
		for body in world_node.get_children():
			if body is RigidBody2D and body.linear_velocity.length() > 130.0:
				moving = true
		if moving:
			settle_timer = 1.2
			return
		_lose()
	elif bird_state == "done":
		_next_bird()

func _win() -> void:
	state = "result"
	var bonus := birds_queue.size() * 10000
	if bonus > 0:
		score += bonus
		_float_text(Vector2(camera.position.x, 300), "剩余小鸟奖励 +%d" % bonus, Color(1, 0.9, 0.4))
	var egg_bonus := 0
	if not egg_broken and _has_golden_egg():
		egg_bonus = 15000
		score += egg_bonus
		save.eggs += 1
	var thresholds: Array = level_data.stars
	var stars := 1
	if score >= thresholds[1]:
		stars = 3
	elif score >= thresholds[0]:
		stars = 2
	var key := str(level_idx)
	if stars > int(save.stars.get(key, 0)):
		save.stars[key] = stars
	if score > int(save.best.get(key, 0)):
		save.best[key] = score
	save.unlocked = maxi(save.unlocked, mini(level_idx + 2, 30))
	_write_save()
	sfx.play("win")
	_show_result(true, stars, bonus, egg_bonus)

func _has_golden_egg() -> bool:
	for item in level_data.items:
		if item.t == "golden_egg":
			return true
	return false

func _lose() -> void:
	state = "result"
	sfx.play("lose")
	_show_result(false, 0, 0, 0)

func _unhandled_input(event: InputEvent) -> void:
	if state != "playing":
		return
	var pos := get_global_mouse_position()
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			camera.zoom = (camera.zoom * 1.1).clamp(Vector2(0.42, 0.42), Vector2(1.25, 1.25))
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			camera.zoom = (camera.zoom / 1.1).clamp(Vector2(0.42, 0.42), Vector2(1.25, 1.25))
		elif event.button_index == MOUSE_BUTTON_LEFT:
			if event.pressed:
				_press(pos)
			else:
				_release(pos)
		elif event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
			cam_target = Vector2(700, 370)
	elif event is InputEventMouseMotion:
		_drag(pos, event.relative)
	elif event is InputEventScreenTouch:
		if event.pressed:
			_press(pos)
		else:
			_release(pos)
	elif event is InputEventScreenDrag:
		_drag(pos, event.relative)
	elif event is InputEventKey and event.pressed:
		if event.keycode == KEY_SPACE:
			_use_skill()
		elif event.keycode == KEY_R:
			_start_level(level_idx)
		elif event.keycode == KEY_ESCAPE:
			_toggle_pause()

func _press(pos: Vector2) -> void:
	if bird_state == "flying":
		_use_skill()
		return
	if bird_state == "idle" and current_bird and pos.distance_to(SLING_POS) < 190.0:
		bird_state = "aiming"
		sfx.play("stretch")
	else:
		panning = true
		drag_start = pos

func _drag(pos: Vector2, relative: Vector2) -> void:
	if bird_state == "aiming" and current_bird:
		var pull := pos - SLING_POS
		if pull.length() > 150.0:
			pull = pull.normalized() * 150.0
		current_bird.global_position = SLING_POS + pull
		current_bird.rotation = pull.angle() * 0.25
		queue_redraw()
	elif panning:
		cam_target.x = clampf(cam_target.x - relative.x / camera.zoom.x, 560, WORLD_W - 420)
		cam_target.y = clampf(cam_target.y - relative.y / camera.zoom.y, 260, 470)

func _release(pos: Vector2) -> void:
	panning = false
	if bird_state != "aiming" or current_bird == null:
		return
	var pull := SLING_POS - current_bird.global_position
	queue_redraw()
	if pull.length() < 26.0:
		current_bird.global_position = SLING_POS
		current_bird.rotation = 0
		bird_state = "idle"
		return
	_launch(pull * 7.6)

func _draw() -> void:
	# ground strip
	var world: Dictionary = Levels.WORLDS[level_data.get("world", 0)] if not level_data.is_empty() else Levels.WORLDS[0]
	var ground_colors := [Color(0.36, 0.72, 0.34), Color(0.85, 0.94, 1), Color(0.93, 0.78, 0.5),
		Color(0.32, 0.26, 0.28), Color(0.95, 0.85, 0.6), Color(0.42, 0.45, 0.55)]
	var gc: Color = ground_colors[level_data.get("world", 0)]
	draw_rect(Rect2(-400, GROUND_Y, WORLD_W + 800, 520), gc.darkened(0.25))
	draw_rect(Rect2(-400, GROUND_Y, WORLD_W + 800, 26), gc)
	# lava pools
	for item in level_data.get("items", []):
		if item.t == "lava":
			var r := Rect2(item.x - item.w / 2, GROUND_Y - 4, item.w, 30)
			draw_rect(r, Color(1, 0.42, 0.08))
			draw_rect(Rect2(r.position, Vector2(r.size.x, 9)), Color(1, 0.72, 0.2))
	# antigrav zones
	for a in antigravs:
		draw_rect(a.rect, Color(0.65, 0.85, 1, 0.13))
		draw_rect(a.rect, Color(0.65, 0.85, 1, 0.45), false, 3.0)
	# queue birds on ground
	if state == "playing":
		for i in birds_queue.size():
			var t := _tex("res://assets/sprites/bird_%s.png" % birds_queue[i])
			if t:
				var p := Vector2(SLING_POS.x - 90 - i * 58, GROUND_Y - 26)
				draw_texture_rect(t, Rect2(p - Vector2(27, 27), Vector2(54, 54)), false)
	# slingshot bands + trajectory
	if bird_state == "aiming" and current_bird:
		var bp := current_bird.global_position
		draw_line(Vector2(SLING_POS.x - 26, SLING_POS.y - 46), bp, Color(0.35, 0.2, 0.12), 9.0)
		draw_line(Vector2(SLING_POS.x + 26, SLING_POS.y - 46), bp, Color(0.45, 0.27, 0.15), 9.0)
		var vel := (SLING_POS - bp) * 7.6
		var p := bp
		var v := vel
		var dt := 0.09
		for i in 26:
			v.y += 980.0 * dt
			v.x += wind * dt
			p += v * dt
			if p.y > GROUND_Y:
				break
			draw_circle(p, 6.0 - i * 0.14, Color(1, 1, 1, 0.85 - i * 0.028))
	elif bird_state in ["idle", "flying"] and current_bird and is_instance_valid(current_bird):
		pass
	# wind indicator arrows in world
	if wind != 0.0 and state == "playing":
		var dir := signf(wind)
		for i in 5:
			var x := 500.0 + i * 380.0 + fmod(Time.get_ticks_msec() / 9.0 * dir, 380.0)
			var y := 150.0 + (i % 3) * 60.0
			draw_line(Vector2(x, y), Vector2(x + dir * 54, y), Color(1, 1, 1, 0.5), 4.0)
			draw_line(Vector2(x + dir * 54, y), Vector2(x + dir * 38, y - 9), Color(1, 1, 1, 0.5), 4.0)
			draw_line(Vector2(x + dir * 54, y), Vector2(x + dir * 38, y + 9), Color(1, 1, 1, 0.5), 4.0)

# ---------------- UI ----------------
func _style(color: Color, radius := 18) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = color
	s.corner_radius_top_left = radius; s.corner_radius_top_right = radius
	s.corner_radius_bottom_left = radius; s.corner_radius_bottom_right = radius
	s.content_margin_left = 22; s.content_margin_right = 22
	s.content_margin_top = 12; s.content_margin_bottom = 12
	s.shadow_color = Color(0, 0, 0, 0.35)
	s.shadow_size = 6
	s.shadow_offset = Vector2(0, 4)
	return s

func _btn(text: String, color := Color(0.92, 0.42, 0.16), font := 30) -> Button:
	var b := Button.new()
	b.text = text
	b.add_theme_font_size_override("font_size", font)
	b.add_theme_color_override("font_color", Color.WHITE)
	b.add_theme_color_override("font_hover_color", Color.WHITE)
	b.add_theme_stylebox_override("normal", _style(color))
	b.add_theme_stylebox_override("hover", _style(color.lightened(0.12)))
	b.add_theme_stylebox_override("pressed", _style(color.darkened(0.15)))
	b.pressed.connect(func(): sfx.play("click"))
	return b

func _label(text: String, font := 30, color := Color.WHITE) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", font)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.6))
	l.add_theme_constant_override("shadow_offset_x", 2)
	l.add_theme_constant_override("shadow_offset_y", 2)
	return l

func _panel() -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", _style(Color(0.13, 0.16, 0.24, 0.93), 26))
	p.set_anchors_preset(Control.PRESET_CENTER)
	return p

func _build_ui() -> void:
	ui = CanvasLayer.new()
	add_child(ui)
	# HUD
	hud = Control.new()
	hud.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(hud)
	score_label = _label("分数 0", 34)
	score_label.position = Vector2(24, 14)
	hud.add_child(score_label)
	bird_label = _label("", 26)
	bird_label.position = Vector2(24, 58)
	hud.add_child(bird_label)
	wind_label = _label("", 26, Color(0.85, 0.95, 1))
	wind_label.set_anchors_preset(Control.PRESET_CENTER_TOP)
	wind_label.position = Vector2(-90, 14)
	hud.add_child(wind_label)
	tip_label = _label("", 24, Color(1, 0.97, 0.85))
	tip_label.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	tip_label.position = Vector2(-560, -52)
	tip_label.size = Vector2(1120, 40)
	tip_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tip_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	hud.add_child(tip_label)
	var pause_btn := _btn("❚❚", Color(0.25, 0.3, 0.42, 0.9), 26)
	pause_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	pause_btn.position = Vector2(-96, 14)
	pause_btn.mouse_filter = Control.MOUSE_FILTER_STOP
	pause_btn.pressed.connect(_toggle_pause)
	hud.add_child(pause_btn)
	var restart_btn := _btn("↻", Color(0.25, 0.3, 0.42, 0.9), 30)
	restart_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	restart_btn.position = Vector2(-180, 14)
	restart_btn.mouse_filter = Control.MOUSE_FILTER_STOP
	restart_btn.pressed.connect(func(): _start_level(level_idx))
	hud.add_child(restart_btn)
	hud.visible = false
	_build_menu()
	_build_levels()
	_build_dex()
	_build_result()
	_build_pause()

func _vbox(parent: Control, sep := 16) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	parent.add_child(v)
	return v

func _build_menu() -> void:
	menu_panel = _panel()
	menu_panel.custom_minimum_size = Vector2(620, 0)
	ui.add_child(menu_panel)
	var v := _vbox(menu_panel, 18)
	var title := _label("愤怒小鸟大作战", 58, Color(1, 0.85, 0.35))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(title)
	var sub := _label("Godot 版 · 15 只小鸟 × 15 只绿猪 · 30 关", 24, Color(0.85, 0.92, 1))
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(sub)
	var play := _btn("▶  开始游戏", Color(0.25, 0.72, 0.32), 38)
	play.pressed.connect(func(): _start_level(mini(save.unlocked - 1, 29)))
	v.add_child(play)
	var lv := _btn("🗺  选择关卡（6 世界 · 30 关）", Color(0.2, 0.55, 0.9), 32)
	lv.pressed.connect(_show_levels)
	v.add_child(lv)
	var dex := _btn("📖  角色图鉴（15 鸟 + 15 猪）", Color(0.62, 0.4, 0.9), 32)
	dex.pressed.connect(_show_dex)
	v.add_child(dex)
	var daily := _btn("🎲  每日挑战", Color(0.92, 0.55, 0.16), 32)
	daily.pressed.connect(func():
		var seed_val := int(Time.get_date_string_from_system().replace("-", ""))
		_start_level(seed_val % 30))
	v.add_child(daily)
	var vol_row := HBoxContainer.new()
	vol_row.add_theme_constant_override("separation", 14)
	v.add_child(vol_row)
	vol_row.add_child(_label("音量", 26))
	var vol := HSlider.new()
	vol.min_value = 0; vol.max_value = 1; vol.step = 0.05
	vol.value = save.volume
	vol.custom_minimum_size = Vector2(300, 40)
	vol.value_changed.connect(func(x):
		save.volume = x; sfx.set_volume(x); _write_save())
	vol_row.add_child(vol)
	var vib := CheckBox.new()
	vib.text = "震动"
	vib.button_pressed = save.vibrate
	vib.add_theme_font_size_override("font_size", 26)
	vib.toggled.connect(func(x): save.vibrate = x; _write_save())
	vol_row.add_child(vib)
	var hint := _label("拖动拉弓发射 · 飞行中点击放技能 · 拖动背景查看战场 · 滚轮/双指缩放", 20, Color(0.75, 0.82, 0.92))
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(hint)

func _build_levels() -> void:
	level_panel = _panel()
	level_panel.custom_minimum_size = Vector2(1060, 600)
	ui.add_child(level_panel)
	var v := _vbox(level_panel, 12)
	var title := _label("选择关卡", 42, Color(1, 0.85, 0.35))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(title)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(1010, 440)
	v.add_child(scroll)
	var list := VBoxContainer.new()
	list.add_theme_constant_override("separation", 10)
	scroll.add_child(list)
	var all := Levels.levels()
	for w in 6:
		var wh := _label("世界%d %s · %s" % [w + 1, Levels.WORLDS[w].name, Levels.WORLDS[w].mech], 28, Color(0.8, 0.95, 1))
		list.add_child(wh)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		list.add_child(row)
		for i in 5:
			var idx := w * 5 + i
			var b := _btn("", Color(0.3, 0.45, 0.65), 22)
			b.custom_minimum_size = Vector2(188, 86)
			b.set_meta("level_idx", idx)
			b.pressed.connect(func(): _start_level(idx))
			row.add_child(b)
	var back := _btn("← 返回", Color(0.45, 0.48, 0.55), 28)
	back.pressed.connect(_show_menu)
	v.add_child(back)
	level_panel.visible = false

func _refresh_levels() -> void:
	var all := Levels.levels()
	for node in level_panel.find_children("*", "Button", true, false):
		if node.has_meta("level_idx"):
			var idx: int = node.get_meta("level_idx")
			var stars := int(save.stars.get(str(idx), 0))
			var locked: bool = idx >= int(save.unlocked)
			node.text = "%d. %s\n%s" % [idx + 1, all[idx].name,
				"🔒 未解锁" if locked else ("★".repeat(stars) + "☆".repeat(3 - stars))]
			node.disabled = locked

func _build_dex() -> void:
	dex_panel = _panel()
	dex_panel.custom_minimum_size = Vector2(1120, 620)
	ui.add_child(dex_panel)
	var v := _vbox(dex_panel, 10)
	var title := _label("角色图鉴", 42, Color(1, 0.85, 0.35))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(title)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(1070, 460)
	v.add_child(scroll)
	var grid := GridContainer.new()
	grid.columns = 5
	grid.add_theme_constant_override("h_separation", 12)
	grid.add_theme_constant_override("v_separation", 12)
	scroll.add_child(grid)
	for id in Levels.BIRDS.keys():
		grid.add_child(_dex_card("res://assets/sprites/bird_%s.png" % id,
			Levels.BIRDS[id].name, Levels.BIRDS[id].skill))
	for id in Levels.PIGS.keys():
		grid.add_child(_dex_card("res://assets/sprites/pig_%s.png" % id,
			Levels.PIGS[id].name, Levels.PIGS[id].desc))
	var back := _btn("← 返回", Color(0.45, 0.48, 0.55), 28)
	back.pressed.connect(_show_menu)
	v.add_child(back)
	dex_panel.visible = false

func _dex_card(tex_path: String, name_text: String, desc: String) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", _style(Color(0.2, 0.24, 0.34, 0.95), 16))
	p.custom_minimum_size = Vector2(200, 168)
	var v := _vbox(p, 4)
	var img := TextureRect.new()
	img.texture = _tex(tex_path)
	img.custom_minimum_size = Vector2(84, 84)
	img.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	img.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	v.add_child(img)
	var n := _label(name_text, 24, Color(1, 0.9, 0.55))
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(n)
	var d := _label(desc, 17, Color(0.85, 0.9, 0.97))
	d.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(d)
	return p

func _build_result() -> void:
	result_panel = _panel()
	result_panel.custom_minimum_size = Vector2(560, 0)
	ui.add_child(result_panel)
	result_panel.visible = false

func _show_result(won: bool, stars: int, bonus: int, egg_bonus: int) -> void:
	for c in result_panel.get_children():
		c.queue_free()
	var v := _vbox(result_panel, 14)
	var title := _label("🎉 过关啦！" if won else "💨 就差一点", 48,
		Color(0.55, 0.95, 0.5) if won else Color(1, 0.65, 0.5))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(title)
	if won:
		var star_row := HBoxContainer.new()
		star_row.alignment = BoxContainer.ALIGNMENT_CENTER
		star_row.add_theme_constant_override("separation", 10)
		v.add_child(star_row)
		for i in 3:
			var img := TextureRect.new()
			img.texture = _tex("res://assets/sprites/star.png" if i < stars else "res://assets/sprites/star_off.png")
			img.custom_minimum_size = Vector2(92, 92)
			img.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			img.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			img.pivot_offset = Vector2(46, 46)
			img.scale = Vector2.ZERO
			star_row.add_child(img)
			var tw := create_tween()
			tw.tween_interval(0.25 + i * 0.3)
			tw.tween_callback(func(): sfx.play("star", 1.0 + i * 0.15))
			tw.tween_property(img, "scale", Vector2.ONE, 0.32).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var info := _label("得分 %d%s%s" % [score,
		"\n剩余小鸟奖励 +%d" % bonus if bonus > 0 else "",
		"\n金蛋收集 +%d" % egg_bonus if egg_bonus > 0 else ""], 30)
	info.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(info)
	if won and level_idx < 29:
		var next := _btn("下一关 ▶", Color(0.25, 0.72, 0.32), 34)
		next.pressed.connect(func(): _start_level(level_idx + 1))
		v.add_child(next)
	var retry := _btn("↻ 再来一次", Color(0.92, 0.55, 0.16), 30)
	retry.pressed.connect(func(): _start_level(level_idx))
	v.add_child(retry)
	var menu := _btn("主菜单", Color(0.45, 0.48, 0.55), 28)
	menu.pressed.connect(_show_menu)
	v.add_child(menu)
	result_panel.visible = true
	_center_panel(result_panel)
	hud.visible = false

func _build_pause() -> void:
	pause_panel = _panel()
	pause_panel.custom_minimum_size = Vector2(460, 0)
	ui.add_child(pause_panel)
	var v := _vbox(pause_panel, 14)
	var title := _label("已暂停", 42, Color(1, 0.85, 0.35))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(title)
	var resume := _btn("▶ 继续", Color(0.25, 0.72, 0.32), 32)
	resume.pressed.connect(_toggle_pause)
	v.add_child(resume)
	var retry := _btn("↻ 重开本关", Color(0.92, 0.55, 0.16), 30)
	retry.pressed.connect(func():
		_toggle_pause()
		_start_level(level_idx))
	v.add_child(retry)
	var menu := _btn("主菜单", Color(0.45, 0.48, 0.55), 28)
	menu.pressed.connect(func():
		get_tree().paused = false
		pause_panel.visible = false
		_show_menu())
	v.add_child(menu)
	pause_panel.visible = false
	pause_panel.process_mode = Node.PROCESS_MODE_ALWAYS

func _toggle_pause() -> void:
	if state == "playing":
		state = "paused"
		get_tree().paused = true
		pause_panel.visible = true
		_center_panel(pause_panel)
	elif state == "paused":
		state = "playing"
		get_tree().paused = false
		pause_panel.visible = false

func _center_panel(p: Control) -> void:
	await get_tree().process_frame
	var sz := p.get_combined_minimum_size()
	var vp := get_viewport_rect().size
	p.set_anchors_preset(Control.PRESET_TOP_LEFT)
	p.position = (vp - sz) / 2.0
	p.size = sz

func _hide_all_panels() -> void:
	menu_panel.visible = false
	level_panel.visible = false
	dex_panel.visible = false
	result_panel.visible = false
	pause_panel.visible = false

func _show_menu() -> void:
	state = "menu"
	_hide_all_panels()
	hud.visible = false
	menu_panel.visible = true
	_center_panel(menu_panel)
	_load_level(level_idx, true)

func _show_levels() -> void:
	state = "levels"
	_hide_all_panels()
	_refresh_levels()
	level_panel.visible = true
	_center_panel(level_panel)

func _show_dex() -> void:
	state = "dex"
	_hide_all_panels()
	dex_panel.visible = true
	_center_panel(dex_panel)

func _start_level(idx: int) -> void:
	_hide_all_panels()
	hud.visible = true
	state = "playing"
	get_tree().paused = false
	_load_level(idx)

func _update_hud() -> void:
	if score_label:
		score_label.text = "分数 %d" % score
		var cur := ""
		if is_instance_valid(current_bird):
			cur = Levels.BIRDS[current_bird.get_meta("bird_id")].name
		var queue_names: Array = []
		for id in birds_queue:
			queue_names.append(Levels.BIRDS[id].name)
		bird_label.text = "当前：%s%s" % [cur, ("  待发：" + "、".join(queue_names)) if not queue_names.is_empty() else ""]
		if wind == 0.0:
			wind_label.text = "无风"
		else:
			wind_label.text = "风 %s %d" % ["→" if wind > 0 else "←", int(absf(wind) / 10.0)]
		if bird_state == "flying" and not skill_used:
			tip_label.text = "点击屏幕释放技能！"
		queue_redraw()

# ---------------- automated test ----------------
func _run_test(all_levels: bool) -> void:
	await get_tree().create_timer(0.5).timeout
	var all := Levels.levels()
	var indices: Array = range(all.size()) if all_levels else [0, 7, 14, 21, 29]
	_hide_all_panels()
	for idx in indices:
		state = "playing"
		hud.visible = true
		_load_level(idx)
		var pigs_before := pigs_alive
		var blocks_before := 0
		for b in world_node.get_children():
			if b is RigidBody2D and b.has_method("take_damage") and b.kind == "block":
				blocks_before += 1
		await get_tree().create_timer(2.0).timeout
		var pigs_after_settle := pigs_alive
		# simulate a launch toward the fortress
		if current_bird:
			current_bird.global_position = SLING_POS + Vector2(-120, 70)
			_launch(Vector2(980, -780))
			await get_tree().create_timer(1.1).timeout
			_use_skill()
			await get_tree().create_timer(2.5).timeout
		print("TEST level=%d name=%s pigs=%d->%d blocks=%d score=%d state=%s" % [
			idx + 1, all[idx].name, pigs_before, pigs_after_settle, blocks_before, score, state])
		if idx in [0, 14, 29]:
			await RenderingServer.frame_post_draw
			var img := get_viewport().get_texture().get_image()
			img.save_png("user://test_level_%d.png" % (idx + 1))
			print("TEST screenshot saved level ", idx + 1)
	print("TEST DONE")
	get_tree().quit()
