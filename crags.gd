extends Node3D

const SIDES = 24
const SPAN = 14
const AHEAD = 7
var material := ShaderMaterial.new()
var active: Dictionary[Vector2i, MeshInstance3D] = {}
var pending: Array[Vector2i] = []
var center := Vector2i.ZERO
var terrain: Vector3i
var initialized := false

func _init():
	material.shader = preload("res://crags.gdshader")

func update_near(sim):
	var field = sim.rocks
	var here := Vector2i(field.column(sim.x), field.row(sim.d))
	var key := Vector3i(field.seed_value, sim.course, int(sim.freeride))
	var changed := not initialized or terrain != key
	if changed or center != here:
		initialized = true
		center = here
		terrain = key
		var window := Rect2i(center - Vector2i(SPAN, 1), Vector2i(2 * SPAN + 1, AHEAD + 2))
		for cell in active.keys():
			if changed or not window.has_point(cell):
				active[cell].queue_free()
				active.erase(cell)
		pending.clear()
		for j in range(window.position.y, window.end.y):
			for i in range(window.position.x, window.end.x):
				var cell := Vector2i(i, j)
				if not active.has(cell) and field.at(i, j).z > 0.0:
					if absi(i - center.x) <= 3 and j <= center.y + 2:
						_spawn(sim, cell)
					else:
						pending.append(cell)
	# Spread distant mesh uploads over several frames.
	for n in mini(2, pending.size()):
		_spawn(sim, pending.pop_front())

func _spawn(sim, cell: Vector2i):
	var rock: Vector4 = sim.rocks.at(cell.x, cell.y)
	var height: float = sim.rocks.height(cell.x, cell.y)
	var obj := MeshInstance3D.new()
	obj.position = Vector3(rock.x, sim.h(rock.x, rock.y), -rock.y)
	obj.mesh = _mesh(sim, obj.position, Vector2(rock.z, rock.w), height,
		sim.rocks.seed_value ^ (cell.x * 73856093) ^ (cell.y * 19349663))
	obj.material_override = material
	active[cell] = obj
	add_child(obj)

func _mesh(sim, origin: Vector3, radius: Vector2, height: float, seed_value: int) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var phase := rng.randf() * TAU
	var summit := Vector2.from_angle(phase) * rng.randf_range(.12, .43)
	var splits := rng.randi_range(3, 6)
	var taper := rng.randf_range(.42, .78)
	var vertices := PackedVector3Array()
	var uv := PackedVector2Array()
	var indices := PackedInt32Array()
	# Each spoke starts below the local snow surface. The toe stays on the
	# collision ellipse while vertical joints split the upper ledges.
	const LEVELS = [-1., 0., .14, .39, .43, .73, .81, .97]
	for i in SIDES:
		var angle := TAU * (i + rng.randf_range(-.21, .21)) / SIDES
		var dir := Vector2.from_angle(angle)
		var edge := dir * radius
		var base: float = sim.h(origin.x + edge.x, -origin.z - edge.y) - origin.y
		var seam := pow(absf(sin(angle * splits + phase)), 5.) * rng.randf_range(.15, .41)
		var shoulder := clampf(.77 + .17 * cos(angle - phase) - seam + rng.randf_range(-.08, .08), .4, .98)
		var cliff := clampf(lerpf(taper, .98, shoulder) - seam, .51, .95)
		var widths := [1., 1., .98, cliff, cliff - .11, cliff - .09, cliff - .2, .22]
		for k in LEVELS.size():
			var t: float = LEVELS[k]
			var width: float = widths[k]
			if k >= 2:
				width += rng.randf_range(-.035, .035)
			var offset := dir * width + summit * pow(maxf(t, 0.), 3.)
			offset = offset.limit_length(1.015)
			var lift := -maxf(5., height) if k == 0 else height * t * shoulder
			if k >= 2:
				lift *= rng.randf_range(.96, 1.04)
			var y := base * width + lift
			vertices.append(Vector3(offset.x * radius.x, y, offset.y * radius.y))
			uv.append(Vector2(lift, seam))
			var a := i * LEVELS.size() + k
			var b := ((i + 1) % SIDES) * LEVELS.size() + k
			if k < LEVELS.size() - 1:
				indices.append_array(PackedInt32Array([a, b, a+1, b, b+1, a+1]))
			else:
				indices.append_array(PackedInt32Array([a, b, SIDES * LEVELS.size()]))
	vertices.append(Vector3(summit.x * radius.x, height, summit.y * radius.y))
	uv.append(Vector2(height, 0.))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
