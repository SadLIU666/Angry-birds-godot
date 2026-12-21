extends RefCounted
## Roster + 30 data-driven levels (6 worlds x 5). Ground top is y=640.

const BIRDS := {
	"flame": {"name": "火焰鸟", "skill": "点击喷火：点燃木头，持续燃烧", "r": 26.0, "mass": 1.1},
	"frost": {"name": "寒冰鸟", "skill": "点击冰爆：冻结周围，目标变脆", "r": 26.0, "mass": 1.1},
	"volt": {"name": "闪电鸟", "skill": "点击放电：链式电击附近绿猪", "r": 25.0, "mass": 1.0},
	"magnet": {"name": "磁力鸟", "skill": "点击磁吸：把金属/方块吸向自己", "r": 27.0, "mass": 1.3},
	"drill": {"name": "钻地鸟", "skill": "点击钻地：钻入地下再爆出", "r": 25.0, "mass": 1.2},
	"bubble": {"name": "泡泡鸟", "skill": "点击泡泡：把绿猪/方块浮上天", "r": 27.0, "mass": 0.9},
	"boomerang": {"name": "回旋鸟", "skill": "点击折返：回旋二次打击", "r": 26.0, "mass": 1.0},
	"split": {"name": "分裂鸟", "skill": "点击分裂：一变三散射", "r": 24.0, "mass": 0.9},
	"dash": {"name": "俯冲鸟", "skill": "点击加速：高速俯冲穿透", "r": 25.0, "mass": 1.0},
	"bomb": {"name": "炸弹鸟", "skill": "点击爆炸：大范围爆破", "r": 29.0, "mass": 1.5},
	"boulder": {"name": "巨石鸟", "skill": "超重碾压：点击变重砸落", "r": 36.0, "mass": 3.2},
	"shield": {"name": "护盾鸟", "skill": "点击护盾：冲击波+保护金蛋", "r": 27.0, "mass": 1.2},
	"portal": {"name": "传送鸟", "skill": "点击瞬移：传送到前方并加速", "r": 25.0, "mass": 1.0},
	"tornado": {"name": "龙卷鸟", "skill": "点击龙卷：卷起碎块和绿猪", "r": 27.0, "mass": 1.0},
	"rainbow": {"name": "彩虹鸟", "skill": "点击随机释放一种强力技能", "r": 27.0, "mass": 1.2},
}

const PIGS := {
	"normal": {"name": "普通猪", "hp": 60.0, "r": 26.0, "score": 5000, "desc": "标准绿猪"},
	"helmet": {"name": "钢盔猪", "hp": 150.0, "r": 28.0, "score": 8000, "desc": "钢盔护体，血量高"},
	"king": {"name": "绿猪王", "hp": 520.0, "r": 46.0, "score": 30000, "desc": "Boss：会扔石头筑墙"},
	"balloon": {"name": "气球猪", "hp": 45.0, "r": 26.0, "score": 6000, "desc": "漂浮在空中"},
	"spring": {"name": "弹簧猪", "hp": 90.0, "r": 28.0, "score": 7000, "desc": "把撞来的鸟弹开"},
	"shieldpig": {"name": "盾牌猪", "hp": 130.0, "r": 30.0, "score": 8000, "desc": "正面伤害大减"},
	"icepig": {"name": "冰猪", "hp": 80.0, "r": 27.0, "score": 6500, "desc": "滑溜低摩擦"},
	"bombpig": {"name": "炸弹猪", "hp": 70.0, "r": 28.0, "score": 7000, "desc": "死后爆炸"},
	"doctor": {"name": "医生猪", "hp": 90.0, "r": 27.0, "score": 9000, "desc": "治疗周围绿猪"},
	"builder": {"name": "建筑工猪", "hp": 100.0, "r": 28.0, "score": 9000, "desc": "修复周围方块"},
	"ghost": {"name": "幽灵猪", "hp": 85.0, "r": 27.0, "score": 9500, "desc": "周期性虚化免伤"},
	"giant": {"name": "巨猪", "hp": 340.0, "r": 48.0, "score": 15000, "desc": "超大血厚"},
	"piglet": {"name": "小猪崽", "hp": 35.0, "r": 17.0, "score": 4000, "desc": "小而难打"},
	"flypig": {"name": "飞行猪", "hp": 80.0, "r": 27.0, "score": 8500, "desc": "螺旋桨飞行移动"},
	"ninja": {"name": "忍者猪", "hp": 95.0, "r": 26.0, "score": 10000, "desc": "受伤后瞬移一次"},
}

const WORLDS := [
	{"name": "青青草原", "bg": "grass", "mech": "风力系统"},
	{"name": "冰雪峡谷", "bg": "ice", "mech": "冰面滑溜"},
	{"name": "沙漠遗迹", "bg": "desert", "mech": "传送门+滚石"},
	{"name": "火山熔岩", "bg": "volcano", "mech": "熔岩+TNT连环"},
	{"name": "海岛风暴", "bg": "island", "mech": "强风+风扇"},
	{"name": "绿猪王城堡", "bg": "castle", "mech": "Boss+移动堡垒"},
]

static func blk(items: Array, mat: String, x: float, y: float, w: float, h: float, rot := 0.0) -> void:
	items.append({"t": "block", "mat": mat, "x": x, "y": y, "w": w, "h": h, "rot": rot})

static func pig(items: Array, id: String, x: float, y: float) -> void:
	items.append({"t": "pig", "id": id, "x": x, "y": y})

static func prop(items: Array, t: String, x: float, y: float, extra := {}) -> void:
	var d := {"t": t, "x": x, "y": y}
	d.merge(extra)
	items.append(d)

# A tower: two columns + roof, pig inside. base_y = ground top (640) or platform top.
static func tower(items: Array, x: float, base_y: float, floors: int, mat: String, pig_id := "normal", roof_mat := "") -> void:
	var y := base_y
	for f in floors:
		blk(items, mat, x - 55, y - 55, 22, 110)
		blk(items, mat, x + 55, y - 55, 22, 110)
		blk(items, roof_mat if roof_mat != "" else mat, x, y - 121, 170, 22)
		if f == 0 and pig_id != "":
			pig(items, pig_id, x, y - 30)
		y -= 132

static func house(items: Array, x: float, base_y: float, mat: String, pig_id := "normal") -> void:
	blk(items, mat, x - 80, base_y - 55, 22, 110)
	blk(items, mat, x + 80, base_y - 55, 22, 110)
	blk(items, mat, x, base_y - 121, 220, 22)
	blk(items, mat, x - 45, base_y - 165, 120, 20, -0.5)
	blk(items, mat, x + 45, base_y - 165, 120, 20, 0.5)
	if pig_id != "":
		pig(items, pig_id, x, base_y - 30)

static func pyramid(items: Array, x: float, base_y: float, mat: String, pig_id := "normal") -> void:
	for row in 3:
		var n := 3 - row
		for i in n:
			blk(items, mat, x + (i - (n - 1) / 2.0) * 74, base_y - 36 - row * 74, 70, 70)
	pig(items, pig_id, x, base_y - 252)

static func bridge(items: Array, x: float, y: float, mat: String) -> void:
	blk(items, mat, x - 130, y + 55, 22, 110)
	blk(items, mat, x + 130, y + 55, 22, 110)
	blk(items, mat, x, y, 340, 22)

static func levels() -> Array:
	var L: Array = []
	var it: Array
	# ---------- World 1 青青草原 (wind tutorial) ----------
	it = []; tower(it, 1500, 640, 1, "glass"); pig(it, "piglet", 1750, 622)
	L.append({"name": "初试弹弓", "world": 0, "birds": ["dash", "split", "dash"], "wind": 0.0,
		"tip": "拖动小鸟拉弓，松手发射！飞行中点击屏幕释放技能。", "items": it, "stars": [12000, 22000]})
	it = []; house(it, 1450, 640, "wood"); tower(it, 1800, 640, 1, "glass", "piglet")
	L.append({"name": "木屋绿猪", "world": 0, "birds": ["split", "dash", "boomerang"], "wind": 0.0,
		"tip": "分裂鸟点击后一变三，专打玻璃！俯冲鸟点击加速。", "items": it, "stars": [16000, 28000]})
	it = []; tower(it, 1400, 640, 2, "wood"); house(it, 1780, 640, "glass", "helmet"); prop(it, "tnt", 1600, 600)
	L.append({"name": "微风习习", "world": 0, "birds": ["dash", "bomb", "split", "boomerang"], "wind": 60.0,
		"tip": "起风了！轨迹预览已考虑风力。TNT 一碰就爆。", "items": it, "stars": [22000, 38000]})
	it = []; pyramid(it, 1450, 640, "wood"); tower(it, 1850, 640, 2, "glass", "normal"); prop(it, "spring", 1150, 618)
	L.append({"name": "弹簧跳板", "world": 0, "birds": ["boomerang", "dash", "bomb", "split"], "wind": -50.0,
		"tip": "弹簧垫能把小鸟弹上天。回旋鸟点击可折返！", "items": it, "stars": [24000, 40000]})
	it = []; tower(it, 1350, 640, 2, "wood", "helmet"); house(it, 1680, 640, "wood", "normal")
	tower(it, 1980, 640, 1, "glass", "piglet"); prop(it, "tnt", 1520, 600); prop(it, "golden_egg", 1680, 470)
	L.append({"name": "草原大本营", "world": 0, "birds": ["bomb", "dash", "split", "boomerang", "shield"], "wind": 80.0,
		"tip": "保护金蛋别砸碎，收集它有额外奖励！", "items": it, "stars": [32000, 52000]})
	# ---------- World 2 冰雪峡谷 ----------
	it = []; tower(it, 1450, 640, 2, "ice", "icepig"); house(it, 1800, 640, "glass", "normal")
	L.append({"name": "冰封之塔", "world": 1, "birds": ["frost", "dash", "split"], "wind": 0.0,
		"tip": "冰块很滑。寒冰鸟点击冰爆，让目标变脆！", "items": it, "stars": [18000, 30000]})
	it = []; bridge(it, 1500, 470, "ice"); pig(it, "icepig", 1500, 428); tower(it, 1900, 640, 1, "wood", "helmet")
	prop(it, "boulder", 1250, 600)
	L.append({"name": "峡谷冰桥", "world": 1, "birds": ["dash", "frost", "bomb", "split"], "wind": -70.0,
		"tip": "滚石可以碾碎一切，试着把它推下去。", "items": it, "stars": [22000, 36000]})
	it = []; tower(it, 1380, 640, 3, "ice", "normal"); tower(it, 1750, 640, 2, "glass", "icepig")
	pig(it, "balloon", 1580, 300)
	L.append({"name": "气球猪升空", "world": 1, "birds": ["split", "frost", "dash", "bubble"], "wind": 40.0,
		"tip": "气球猪漂在空中。泡泡鸟能把目标浮起来！", "items": it, "stars": [26000, 42000]})
	it = []; house(it, 1400, 640, "ice", "doctor"); tower(it, 1750, 640, 2, "wood", "helmet")
	pig(it, "normal", 1580, 612); prop(it, "tnt", 1920, 600)
	L.append({"name": "医生猪坐镇", "world": 1, "birds": ["bomb", "frost", "volt", "dash"], "wind": 0.0,
		"tip": "医生猪会治疗同伴，先干掉它！闪电鸟链式电击。", "items": it, "stars": [30000, 48000]})
	it = []; tower(it, 1320, 640, 3, "ice", "helmet"); pyramid(it, 1680, 640, "glass", "icepig")
	tower(it, 2000, 640, 2, "wood", "doctor"); prop(it, "spring", 1100, 618); prop(it, "golden_egg", 1680, 330)
	L.append({"name": "冰雪要塞", "world": 1, "birds": ["frost", "bomb", "volt", "split", "dash"], "wind": -90.0,
		"tip": "逆风强劲，拉满弓！金蛋在金字塔顶。", "items": it, "stars": [38000, 60000]})
	# ---------- World 3 沙漠遗迹 (portals) ----------
	it = []; tower(it, 1750, 640, 2, "stone", "normal"); house(it, 2050, 640, "wood", "piglet")
	prop(it, "portal", 1050, 420, {"x2": 1500.0, "y2": 300.0})
	L.append({"name": "传送门初现", "world": 2, "birds": ["portal", "dash", "bomb"], "wind": 0.0,
		"tip": "小鸟穿过传送门会从另一个门飞出！", "items": it, "stars": [18000, 30000]})
	it = []; pyramid(it, 1500, 640, "stone", "helmet"); tower(it, 1900, 640, 2, "wood", "normal")
	prop(it, "boulder", 1680, 330); blk(it, "wood", 1680, 380, 200, 20)
	L.append({"name": "遗迹滚石", "world": 2, "birds": ["dash", "boulder", "split", "bomb"], "wind": 50.0,
		"tip": "巨石鸟超重碾压。头顶的滚石也能利用。", "items": it, "stars": [26000, 42000]})
	it = []; tower(it, 1400, 640, 2, "stone", "shieldpig"); house(it, 1780, 640, "stone", "builder")
	pig(it, "normal", 1600, 612)
	L.append({"name": "盾与工匠", "world": 2, "birds": ["boomerang", "bomb", "drill", "dash"], "wind": 0.0,
		"tip": "盾牌猪正面减伤，从上方打！建筑工猪会修方块。钻地鸟可钻地爆出。", "items": it, "stars": [30000, 48000]})
	it = []; prop(it, "platform", 1500, 430, {"w": 320.0, "dx": 0.0, "dy": 110.0, "period": 3.2})
	pig(it, "helmet", 1500, 388); tower(it, 1950, 640, 2, "wood", "normal")
	prop(it, "portal", 1000, 520, {"x2": 1250.0, "y2": 260.0})
	L.append({"name": "升降遗迹", "world": 2, "birds": ["portal", "dash", "volt", "bomb"], "wind": -40.0,
		"tip": "移动平台上的猪不好打，传送门帮你绕后。", "items": it, "stars": [28000, 46000]})
	it = []; tower(it, 1300, 640, 3, "stone", "giant"); house(it, 1680, 640, "wood", "doctor")
	tower(it, 2000, 640, 2, "stone", "shieldpig"); prop(it, "tnt", 1500, 600); prop(it, "golden_egg", 1300, 190)
	L.append({"name": "巨猪守墓", "world": 2, "birds": ["boulder", "bomb", "drill", "volt", "dash"], "wind": 70.0,
		"tip": "巨猪血厚，用巨石鸟和 TNT 招呼它。", "items": it, "stars": [45000, 70000]})
	# ---------- World 4 火山熔岩 ----------
	it = []; tower(it, 1450, 640, 2, "wood", "normal"); house(it, 1800, 640, "wood", "piglet")
	prop(it, "lava", 1635, 648, {"w": 150.0})
	L.append({"name": "熔岩池边", "world": 3, "birds": ["flame", "dash", "bomb"], "wind": 0.0,
		"tip": "火焰鸟点燃木头！掉进熔岩的东西会被烧毁。", "items": it, "stars": [18000, 30000]})
	it = []; tower(it, 1380, 640, 2, "wood", "bombpig"); tower(it, 1720, 640, 2, "glass", "normal")
	prop(it, "tnt", 1550, 600); prop(it, "tnt", 1880, 600); pig(it, "normal", 1550, 500)
	L.append({"name": "连环爆炸", "world": 3, "birds": ["flame", "bomb", "dash", "split"], "wind": 30.0,
		"tip": "炸弹猪死后会爆炸，配合 TNT 连环爆！", "items": it, "stars": [30000, 48000]})
	it = []; bridge(it, 1550, 460, "metal"); pig(it, "helmet", 1450, 418); pig(it, "normal", 1660, 418)
	tower(it, 1980, 640, 1, "stone", "shieldpig"); prop(it, "lava", 1550, 648, {"w": 300.0})
	L.append({"name": "熔岩铁桥", "world": 3, "birds": ["magnet", "bomb", "dash", "flame"], "wind": 0.0,
		"tip": "金属桥很硬。磁力鸟点击能把金属吸过来！", "items": it, "stars": [32000, 50000]})
	it = []; tower(it, 1350, 640, 3, "wood", "spring"); house(it, 1720, 640, "glass", "doctor")
	pig(it, "balloon", 1550, 280); prop(it, "fan", 1080, 560, {"dir": 1.0})
	L.append({"name": "热风升腾", "world": 3, "birds": ["tornado", "flame", "dash", "bomb"], "wind": 90.0,
		"tip": "风扇会吹飞小鸟。龙卷鸟卷起一切！弹簧猪会弹开你。", "items": it, "stars": [34000, 54000]})
	it = []; tower(it, 1280, 640, 3, "stone", "giant"); tower(it, 1650, 640, 2, "wood", "bombpig")
	house(it, 1980, 640, "wood", "builder"); prop(it, "lava", 1465, 648, {"w": 170.0})
	prop(it, "tnt", 1820, 600); prop(it, "golden_egg", 1980, 450)
	L.append({"name": "火山口决战", "world": 3, "birds": ["flame", "bomb", "boulder", "magnet", "rainbow"], "wind": -60.0,
		"tip": "彩虹鸟随机强力技能，赌一把！", "items": it, "stars": [50000, 78000]})
	# ---------- World 5 海岛风暴 ----------
	it = []; tower(it, 1500, 640, 2, "wood", "normal"); pig(it, "balloon", 1800, 320); house(it, 1950, 640, "glass", "piglet")
	L.append({"name": "海岛强风", "world": 4, "birds": ["dash", "split", "boomerang"], "wind": 150.0,
		"tip": "海岛风超大，顺风飞得更远，看准轨迹！", "items": it, "stars": [20000, 34000]})
	it = []; prop(it, "fan", 1150, 500, {"dir": 1.0}); tower(it, 1650, 640, 2, "glass", "flypig")
	house(it, 2000, 640, "wood", "normal")
	L.append({"name": "飞行猪巡逻", "world": 4, "birds": ["volt", "dash", "split", "bomb"], "wind": 80.0,
		"tip": "飞行猪会移动。借风扇的力飞过去！", "items": it, "stars": [26000, 42000]})
	it = []; prop(it, "antigrav", 1450, 380, {"w": 420.0, "h": 380.0})
	tower(it, 1850, 640, 2, "wood", "helmet"); pig(it, "normal", 1450, 560)
	L.append({"name": "反重力泡", "world": 4, "birds": ["bubble", "dash", "portal", "bomb"], "wind": -100.0,
		"tip": "反重力区里东西会往上飘，借力打力！", "items": it, "stars": [26000, 44000]})
	it = []; tower(it, 1350, 640, 2, "metal", "shieldpig"); tower(it, 1720, 640, 3, "wood", "ghost")
	pig(it, "flypig", 1550, 300); prop(it, "tnt", 1900, 600)
	L.append({"name": "幽灵猪出没", "world": 4, "birds": ["volt", "magnet", "bomb", "dash"], "wind": 120.0,
		"tip": "幽灵猪周期虚化，趁它实体时打，或用技能！", "items": it, "stars": [38000, 58000]})
	it = []; tower(it, 1280, 640, 3, "wood", "doctor"); pyramid(it, 1630, 640, "glass", "normal")
	tower(it, 1980, 640, 2, "metal", "giant"); prop(it, "fan", 1050, 540, {"dir": 1.0})
	prop(it, "golden_egg", 1630, 360); pig(it, "balloon", 1800, 260)
	L.append({"name": "风暴中心", "world": 4, "birds": ["tornado", "volt", "bomb", "bubble", "rainbow"], "wind": -140.0,
		"tip": "逆风+风扇，龙卷鸟是破局关键。", "items": it, "stars": [52000, 80000]})
	# ---------- World 6 绿猪王城堡 ----------
	it = []; tower(it, 1400, 640, 3, "stone", "helmet"); house(it, 1780, 640, "stone", "ninja")
	pig(it, "normal", 1600, 612)
	L.append({"name": "城堡外墙", "world": 5, "birds": ["bomb", "dash", "volt", "boulder"], "wind": 0.0,
		"tip": "忍者猪受伤会瞬移，争取一击必杀！", "items": it, "stars": [36000, 56000]})
	it = []; prop(it, "platform", 1450, 420, {"w": 300.0, "dx": 180.0, "dy": 0.0, "period": 3.6})
	pig(it, "shieldpig", 1450, 378); tower(it, 1950, 640, 2, "stone", "doctor")
	prop(it, "portal", 1000, 500, {"x2": 1700.0, "y2": 240.0})
	L.append({"name": "移动堡垒", "world": 5, "birds": ["portal", "bomb", "magnet", "dash"], "wind": 60.0,
		"tip": "堡垒在移动，预判位置或走传送门。", "items": it, "stars": [34000, 54000]})
	it = []; tower(it, 1320, 640, 3, "metal", "builder"); tower(it, 1680, 640, 3, "stone", "ghost")
	house(it, 2020, 640, "wood", "ninja"); prop(it, "tnt", 1500, 600)
	L.append({"name": "禁卫军团", "world": 5, "birds": ["magnet", "bomb", "volt", "drill", "rainbow"], "wind": -50.0,
		"tip": "建筑工+幽灵+忍者，先拆金属塔。", "items": it, "stars": [48000, 74000]})
	it = []; pyramid(it, 1400, 640, "stone", "giant"); tower(it, 1800, 640, 3, "metal", "helmet")
	pig(it, "flypig", 1620, 280); prop(it, "spring", 1120, 618); prop(it, "golden_egg", 1400, 330)
	L.append({"name": "王座之前", "world": 5, "birds": ["boulder", "bomb", "tornado", "dash", "shield"], "wind": 40.0,
		"tip": "巨猪镇守，护盾鸟保金蛋。", "items": it, "stars": [55000, 84000]})
	it = []; tower(it, 1280, 640, 2, "stone", "helmet"); tower(it, 2120, 640, 2, "stone", "ninja")
	blk(it, "stone", 1560, 545, 26, 190); blk(it, "stone", 1840, 545, 26, 190)
	blk(it, "metal", 1700, 438, 420, 24); pig(it, "king", 1700, 378)
	blk(it, "wood", 1700, 300, 300, 20)
	prop(it, "tnt", 1450, 600); prop(it, "tnt", 1950, 600); pig(it, "doctor", 1700, 612)
	L.append({"name": "决战绿猪王", "world": 5, "birds": ["bomb", "boulder", "rainbow", "volt", "flame", "dash"], "wind": 0.0,
		"tip": "绿猪王会扔石头筑墙，速战速决！", "items": it, "stars": [70000, 105000]})
	return L
