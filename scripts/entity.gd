extends RigidBody2D
## Destructible entity: block / pig / tnt / egg / boulder.
signal died(entity)
signal damaged(entity, amount)

var kind := "block"        # block, pig, tnt, egg, golden_egg, boulder
var sub := ""              # material or pig id
var hp := 100.0
var max_hp := 100.0
var score_value := 500
var dead := false
var frozen := 0.0          # seconds remaining frozen (brittle)
var burning := 0.0
var ghost_timer := 0.0
var ghost_phase := false
var ninja_used := false
var shield_front := false
var spring_body := false
var balloon := false
var flypig := false
var doctor := false
var builder := false
var bomb_on_death := false
var king := false
var king_timer := 0.0
var sprite: Sprite2D
var base_modulate := Color.WHITE
var home_pos := Vector2.ZERO
var settle_check := true
var grace := 1.6

func setup(p_kind: String, p_sub: String, p_hp: float, p_score: int) -> void:
	kind = p_kind; sub = p_sub; hp = p_hp; max_hp = p_hp; score_value = p_score

func _ready() -> void:
	home_pos = global_position
	contact_monitor = true
	max_contacts_reported = 8
	can_sleep = true
	if sprite == null:
		for c in get_children():
			if c is Sprite2D:
				sprite = c

func _integrate_forces(state: PhysicsDirectBodyState2D) -> void:
	if dead:
		return
	var total_impulse := 0.0
	for i in state.get_contact_count():
		var imp := state.get_contact_impulse(i).length()
		total_impulse = max(total_impulse, imp)
		# spring pig bounces birds away
		if spring_body:
			var other := state.get_contact_collider_object(i)
			if other is RigidBody2D and other.is_in_group("bird"):
				var dir: Vector2 = (other.global_position - global_position).normalized()
				other.apply_central_impulse(dir * 900.0 * other.mass + Vector2(0, -500) * other.mass)
	if total_impulse > 60.0:
		var dmg := (total_impulse - 60.0) * 0.055
		# shield pig: frontal (left side) hits reduced
		take_damage(dmg, state.get_contact_local_position(0) if state.get_contact_count() > 0 else global_position)

func take_damage(amount: float, from_pos := Vector2.ZERO, is_skill := false) -> void:
	if dead or amount <= 0.0 or grace > 0.0:
		return
	if ghost_phase and not is_skill:
		return
	if shield_front and from_pos.x < global_position.x - 10.0 and not is_skill:
		amount *= 0.25
	if frozen > 0.0:
		amount *= 2.2
	hp -= amount
	emit_signal("damaged", self, amount)
	_update_cracks()
	if hp <= 0.0:
		die()
	elif sub == "ninja" and not ninja_used and hp < max_hp * 0.6:
		ninja_used = true
		global_position += Vector2(160, -120)
		linear_velocity = Vector2.ZERO

func _update_cracks() -> void:
	if sprite:
		var t := clampf(hp / max_hp, 0.0, 1.0)
		var shade := 0.55 + 0.45 * t
		sprite.modulate = base_modulate * Color(shade, shade, shade)

func die() -> void:
	if dead:
		return
	dead = true
	emit_signal("died", self)
	queue_free()

func _process(delta: float) -> void:
	if grace > 0.0:
		grace -= delta
	if dead:
		return
	if frozen > 0.0:
		frozen -= delta
		if sprite:
			sprite.modulate = Color(0.65, 0.9, 1.2)
		if frozen <= 0.0:
			_update_cracks()
	if burning > 0.0:
		burning -= delta
		take_damage(delta * 26.0, global_position, true)
		if randf() < delta * 6.0:
			get_tree().call_group("game", "spawn_particles", global_position, Color(1, 0.55, 0.15), 3)
	if sub == "ghost":
		ghost_timer += delta
		var ph := fmod(ghost_timer, 4.0)
		ghost_phase = ph > 2.6
		if sprite:
			sprite.modulate.a = 0.35 if ghost_phase else 0.9
	if balloon:
		apply_central_force(Vector2(0, -mass * 880.0))
		linear_velocity.y = clampf(linear_velocity.y, -60.0, 160.0)
	if flypig:
		var target_y := home_pos.y + sin(Time.get_ticks_msec() / 700.0) * 46.0
		apply_central_force(Vector2(sin(Time.get_ticks_msec() / 1100.0) * mass * 160.0, (target_y - global_position.y) * mass * 6.0 - linear_velocity.y * mass * 2.0))
	if king:
		king_timer += delta
		if king_timer > 9.0:
			king_timer = 0.0
			get_tree().call_group("game", "king_throw", global_position)
