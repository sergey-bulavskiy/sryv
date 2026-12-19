extends RefCounted

const LIMITS={
	"steering":[1.2,.6,1.6], "response":[20.,8.,35.], "grip":[1.25,.7,1.6],
	"drift_kmh":[210.,100.,400.], "drift_steer":[.85,.5,.98],
	"drift_grip":[.89,.65,1.], "handbrake_grip":[.43,.25,.7], "recovery":[.15,.08,.6],
	"air_assist":[1.,0.,1.]
}
var values:Dictionary={}

func _init():
	for key in LIMITS:values[key]=LIMITS[key][0]

func reload_file()->String:
	var path:="res://handling.cfg"
	if OS.has_feature("template"):
		path=OS.get_executable_path().get_base_dir().path_join("handling.cfg")
		if not FileAccess.file_exists(path):
			var template:=FileAccess.get_file_as_string("res://handling.cfg")
			if template.is_empty():return "Нет шаблона handling.cfg"
			var output:=FileAccess.open(path,FileAccess.WRITE)
			if not output:return "Нет доступа для записи handling.cfg"
			output.store_string(template)
			output.close()
	return parse(FileAccess.get_file_as_string(path))

# Only accept numeric parameters. Apply the whole edit or keep the last valid set.
func parse(contents:String)->String:
	var next:Dictionary={}
	var line_number:=0
	for raw in contents.split("\n"):
		line_number+=1
		var line:=raw.get_slice(";",0).strip_edges()
		if line.is_empty() or line=="[handling]":continue
		var parts:=line.split("=",true,1)
		var key:=parts[0].strip_edges()
		if parts.size()!=2 or not LIMITS.has(key) or next.has(key):
			return "Ошибка в строке %d"%line_number
		var number:=parts[1].strip_edges()
		var value:=number.to_float()
		if not number.is_valid_float() or not is_finite(value) or value<LIMITS[key][1] or value>LIMITS[key][2]:
			return "%s от %s до %s"%[key,LIMITS[key][1],LIMITS[key][2]]
		next[key]=value
	if next.is_empty():return "Нет настроек в handling.cfg"
	for key in LIMITS:values[key]=next.get(key,LIMITS[key][0])
	return ""
