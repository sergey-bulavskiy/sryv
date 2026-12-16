@tool
extends EditorScenePostImport

const INSET=.1305
const HALF_BASE=1.325
const AXLE_CENTER=.0855

func model_transform(node:Node3D,scene:Node)->Transform3D:
	var local:=node.transform
	while node.get_parent()!=scene:
		node=node.get_parent()
		local=node.transform*local
	return local

# Reshape the centre tunnel, canopy and overhangs in metres. The wheel
# assemblies translate as complete rigid units. Keep the GLB source intact.
func shape(p:Vector3)->Vector3:
	p.x-=INSET*signf(p.x)*smoothstep(0.,.77,absf(p.x))
	p.y+=.081*smoothstep(.72,1.15,p.y)
	# Move each complete arch inward. Blend that shift out on the bumpers.
	var z:=p.z-AXLE_CENTER
	var axle_shift:=(1.4-HALF_BASE)*smoothstep(.18,.95,absf(z))
	p.z-=signf(z)*axle_shift
	p.z+=.155*smoothstep(1.86,2.331,z)-.243*smoothstep(1.77,2.025,-z)
	return p

func reshape_body(obj:MeshInstance3D,scene:Node):
	var xf:=model_transform(obj,scene)
	var inv:=xf.affine_inverse()
	var reshaped:=ArrayMesh.new()
	for i in obj.mesh.get_surface_count():
		var data:=obj.mesh.surface_get_arrays(i)
		var vertices:PackedVector3Array=data[Mesh.ARRAY_VERTEX]
		var normals:PackedVector3Array=data[Mesh.ARRAY_NORMAL]
		var tangents:PackedFloat32Array=data[Mesh.ARRAY_TANGENT]
		for j in vertices.size():
			var p:=xf*vertices[j]
			var s:=shape(p)
			vertices[j]=inv*s
			# Transform normals by the inverse transpose of the local deformation.
			var scale_at_p:=(shape(p+Vector3.ONE*.001)-shape(p-Vector3.ONE*.001))/.002
			var gradient:=inv.basis*Basis.from_scale(scale_at_p)*xf.basis
			normals[j]=(gradient.inverse().transposed()*normals[j]).normalized()
			if not tangents.is_empty():
				var k:=4*j
				var tangent:=(gradient*Vector3(tangents[k],tangents[k+1],tangents[k+2])).normalized()
				for axis in 3:tangents[k+axis]=tangent[axis]
		data[Mesh.ARRAY_VERTEX]=vertices
		data[Mesh.ARRAY_NORMAL]=normals
		data[Mesh.ARRAY_TANGENT]=tangents
		reshaped.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
		reshaped.surface_set_material(i,obj.mesh.surface_get_material(i))
	obj.mesh=reshaped

# Project a smoked rear light housing and two LED rows onto the curved tail.
func rear_optics(scene:Node):
	var tail:=scene.find_child("BodyRearPanelsColor1",true,false) as MeshInstance3D
	var faces:=model_transform(tail,scene)*tail.mesh.get_faces()
	var tris:=PackedVector3Array()
	for i in range(0,faces.size(),3):
		if minf(faces[i].z,minf(faces[i+1].z,faces[i+2].z))< -1.65:
			tris.append_array(faces.slice(i,i+3))
	var lamp:=scene.find_child("BodyTaillights",true,false) as MeshInstance3D
	var lens:=StandardMaterial3D.new()
	lens.albedo_color=Color("230e14")
	lens.metallic=.55
	lens.roughness=.21
	var panel:=ArrayMesh.new()
	for light in [false,true]:
		var surface:=SurfaceTool.new()
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)
		surface.set_material(lamp.mesh.surface_get_material(0) if light else lens)
		for row in (2 if light else 1):
			var last:=PackedVector3Array()
			for j in 145:
				var x:float=(j/72.-1.)*(.825 if light else .85)
				var wing:=smoothstep(.29,.83,absf(x))
				var y:=.666+.068*wing
				var width:=.044+.022*wing-.031*smoothstep(.79,.85,absf(x))
				var pair:=PackedVector3Array()
				for sign_y in [-1.,1.]:
					var height:float=y+sign_y*width
					if light:height=y+(.018 if row==0 else -.012)+sign_y*.006
					var origin:=Vector3(x,height,-2.5)
					var depth:=0.
					for i in range(0,tris.size(),3):
						var hit=Geometry3D.ray_intersects_triangle(origin,Vector3.BACK,tris[i],tris[i+1],tris[i+2])
						if hit!=null:depth=minf(depth,hit.z)
					if depth==0.:
						push_error("GT tail surface missing")
						return
					pair.append(Vector3(x,height,depth-(.009 if light else .005)))
				if j>0 and (row==0 or (absf(x)>.42 and j%3!=0)):
					for point in [last[0],pair[0],last[1],last[1],pair[0],pair[1]]:
						surface.add_vertex(point)
				last=pair
		surface.generate_normals()
		surface.commit(panel)
	var housing:=MeshInstance3D.new()
	housing.name="GTLightBar"
	housing.mesh=panel
	scene.add_child(housing)
	housing.owner=scene

# Embedded GLB maps have no mip chain. Filter them once at import so the
# metallic grain, upholstery and tyre grooves stay stable during motion.
func _post_import(scene:Node)->Object:
	var filtered:Dictionary={}
	var wheels:=scene.find_children("Wheel*","Node3D",true,false)
	for pivot in wheels:
		if pivot.name not in ["WheelFrontL","WheelFrontR","WheelRearL","WheelRearR"]:continue
		var xf:=model_transform(pivot,scene)
		var shift:=Vector3.ZERO
		var front:=pivot.name.begins_with("WheelFront")
		shift.x=signf(xf.origin.x)*(.8395 if front else .8245)-xf.origin.x
		shift.z=AXLE_CENTER+(HALF_BASE if front else -HALF_BASE)-xf.origin.z
		pivot.translate_object_local(xf.basis.inverse()*shift)
		# The GLB has 384 mm tyres; the loaded hub stands 361 mm off the road.
		pivot.scale*=.36066/.384
	for obj in scene.find_children("*","MeshInstance3D",true,false):
		if not obj.find_parent("Wheel*"):reshape_body(obj,scene)
		for i in obj.mesh.get_surface_count():
			var mat:=obj.mesh.surface_get_material(i) as StandardMaterial3D
			if not mat:continue
			for slot in [BaseMaterial3D.TEXTURE_NORMAL,BaseMaterial3D.TEXTURE_AMBIENT_OCCLUSION]:
				var tex:=mat.get_texture(slot)
				if not tex:continue
				if not filtered.has(tex):
					var data:=tex.get_image()
					if data.has_mipmaps():continue
					if data.generate_mipmaps(slot==BaseMaterial3D.TEXTURE_NORMAL)!=OK:
						push_error("Cannot generate mipmaps for "+mat.resource_name)
						continue
					filtered[tex]=ImageTexture.create_from_image(data)
				mat.set_texture(slot,filtered[tex])
	rear_optics(scene)
	return scene
