import json,hashlib,re
from pathlib import Path
from collections import Counter
# slug, en noun phrase, ru noun phrase, en paraphrase noun, ru paraphrase noun
C=[
("amber_workshop","amber workshop","янтарная мастерская","fossil resin studio","студия ископаемой смолы"),
("basalt_column","basalt columns","базальтовые колонны","dark volcanic pillars","тёмные вулканические столбы"),
("cinder_path","cinder path","шлаковая тропа","ash gravel trail","дорожка из зольного гравия"),
("dune_grass","dune grass","дюнная трава","sand hill plants","растения песчаных холмов"),
("elm_canopy","elm canopy","крона вяза","tall shade tree crown","крона высокого тенистого дерева"),
("flint_tool","flint tools","кремнёвые орудия","stone age blades","лезвия каменного века"),
("garnet_vein","garnet vein","гранатовая жила","red crystal seam","прожилка красных кристаллов"),
("heron_marsh","heron marsh","цаплиное болото","wading bird wetland","водно-болотные угодья голенастых птиц"),
("inkwell_archive","inkwell archive","архив чернильниц","old writing pots collection","коллекция старых сосудов для письма"),
("juniper_slope","juniper slope","можжевеловый склон","conifer shrub hillside","холм хвойных кустарников"),
("kelp_forest","kelp forest","лес водорослей","underwater brown algae","подводные бурые водоросли"),
("limestone_cave","limestone cave","известняковая пещера","white rock cavern","пещера белой породы"),
("marble_stair","marble stairs","мраморная лестница","polished stone steps","полированные каменные ступени"),
("nettle_patch","nettle patch","крапивный участок","stinging plant bed","грядка жгучих растений"),
("obsidian_flow","obsidian flow","обсидиановый поток","black glass lava","поток чёрного вулканического стекла"),
("peat_bog","peat bog","торфяное болото","mossy fuel wetland","моховое топливное болото"),
("quartz_sand","quartz sand","кварцевый песок","clear mineral grains","прозрачные минеральные зёрна"),
("rowan_grove","rowan grove","рябиновая роща","red berry tree stand","заросли деревьев с красными ягодами"),
("silt_delta","silt delta","иловая дельта","muddy river mouth","грязное устье реки"),
("tamarack_stand","tamarack stand","лиственничный участок","deciduous conifer grove","роща листопадных хвойных"),
("umber_pigment","umber pigment","пигмент умбры","brown earth colour","коричневый земляной краситель"),
("violet_meadow","violet meadow","фиалковый луг","purple flower field","поле фиолетовых цветов"),
("willow_bank","willow bank","ивовый берег","drooping tree shoreline","берег поникших деревьев"),
("xenolith_sample","xenolith sample","образец ксенолита","foreign rock fragment","фрагмент чужой породы"),
("yarrow_field","yarrow field","тысячелистниковое поле","feathery herb meadow","луг перистых трав"),
("zinc_roof","zinc roof","цинковая крыша","grey metal covering","серое металлическое покрытие"),
("alder_carr","alder carr","ольховый лес","wetland broadleaf wood","влажный лиственный лес"),
("birch_tar","birch tar","берёзовый дёготь","tree bark pitch","смола древесной коры"),
("clay_tablet","clay tablets","глиняные таблички","baked earth records","обожжённые земляные записи"),
("driftwood_beach","driftwood beach","пляж плавника","shore with washed timber","берег с выброшенной древесиной"),
("elderflower_hedge","elderflower hedge","бузинная изгородь","white blossom shrub row","ряд кустарников с белыми цветами"),
("fennel_garden","fennel garden","фенхелевый сад","anise herb beds","грядки анисовых трав"),
("gorse_heath","gorse heath","утесниковый верещатник","yellow spiny shrubland","заросли жёлтых колючих кустарников"),
("hazel_copse","hazel copse","орешниковая роща","nut shrub woodland","лес ореховых кустарников"),
("iron_spring","iron spring","железистый источник","rusty mineral water","ржавая минеральная вода"),
("jasper_outcrop","jasper outcrop","выход яшмы","red patterned rock face","красная узорчатая скала"),
]
assert len(C)==36
root=Path.home()/"workspace/sandbox/observer_retrieval_04_verifier"
corpus=[];queries=[]
for i,(cid,en,ru,pe,pr) in enumerate(C):
 split="dev" if i<12 else "test"
 for lang,title in [("en",en),("ru",ru)]:
  corpus.append({"canonical_id":cid,"id":f"{cid}_{lang}","lang":lang,"split_concept":split,"title":title,"keywords":title.split(),"text":f"{title}. Synthetic record: survey of {title}, observed in spring, status open.","attributes":{"entity":cid,"action":"survey","season":"spring","status":"open","intent":"survey"}})
 def q(cat,suf,query,rel,exp="answer",attrs=None,excl=None):
  d={"category":cat,"concept_id":cid,"expected_status":exp,"id":f"q4_{cid}_{suf}","query":query,"relevant_ids":rel,"split":split,"query_attributes":attrs or {"entity":cid,"action":"survey","season":"spring","status":"open","intent":"survey"}}
  if excl:d["exclude_entry_ids"]=excl
  queries.append(d)
 q("exact","exact_en",f"{en} survey spring open",[cid+"_en"]);q("exact","exact_ru",f"{ru} обследование весна открыто",[cid+"_ru"])
 q("paraphrase","para_en",f"Was the {pe} examined in spring and is it open?",[cid+"_en"]);q("paraphrase","para_ru",f"Осматривали ли {pr} весной и открыто ли это?",[cid+"_ru"])
 q("crosslingual","cross_ru_en",f"Осматривали ли {pr} весной и открыто ли это?",[cid+"_en"],excl=[cid+"_ru"])
 q("crosslingual","cross_en_ru",f"Was the {pe} examined in spring and is it open?",[cid+"_ru"],excl=[cid+"_en"])
 # hard: same entity, wrong intent/season/status -> verifier must reject
 q("hard_negative","hard_en",f"{en} ticket prices winter closed",[],"unknown",{"entity":cid,"action":"tickets","season":"winter","status":"closed","intent":"commerce"})
 q("hard_negative","hard_ru",f"{ru} цены билетов зима закрыто",[],"unknown",{"entity":cid,"action":"tickets","season":"winter","status":"closed","intent":"commerce"})
pairs=[(0,1),(2,3),(4,5),(6,7)]+[(12+i,13+i) for i in range(0,16,2)]
for n,(a,b) in enumerate(pairs):
 split="dev" if a<12 else "test"
 queries.append({"category":"conflict","concept_id":f"{C[a][0]}+{C[b][0]}","expected_status":"answer","id":f"q4_conflict_{n}","query":f"{C[a][1]} survey and {C[b][1]} survey spring open","relevant_ids":[C[a][0]+"_en",C[b][0]+"_en"],"split":split,"query_attributes":{"entity":[C[a][0],C[b][0]],"action":"survey","season":"spring","status":"open","intent":"survey"}})
absent=[("platinum comet harbour","платиновая гавань кометы"),("velvet glacier theatre","бархатный театр ледника"),("copper moon vineyard","медный лунный виноградник"),("silent volcano library","тихая библиотека вулкана"),("paper ocean observatory","бумажная океанская обсерватория"),("golden desert aquarium","золотой пустынный аквариум"),("crystal forest railway","хрустальная лесная железная дорога"),("midnight coral post","полуночная коралловая почта"),("floating granite market","плавучий гранитный рынок"),("invisible river museum","невидимый речной музей"),("singing stone lighthouse","поющий каменный маяк"),("electric meadow harbour","электрическая луговая гавань")]
for n,(en,ru) in enumerate(absent):
 split="dev" if n<4 else "test"
 for lang,query in [("en",en),("ru",ru)]:
  queries.append({"category":"no_match","concept_id":f"absent4_{n}","expected_status":"unknown","id":f"q4_nomatch_{n}_{lang}","query":query,"relevant_ids":[],"split":split,"query_attributes":{"entity":f"absent4_{n}","action":"survey","season":"spring","status":"open","intent":"survey"}})
prior=set()
for v in ["01_prep","02_safety","03_safety"]:
 for line in open(Path.home()/f"workspace/sandbox/observer_retrieval_{v}/fixtures/corpus.jsonl"): prior.add(json.loads(line)["canonical_id"])
assert not ({c[0] for c in C}&prior)
assert len(corpus)==72 and len(queries)==324
for name,data in [("corpus.jsonl",corpus),("queries.jsonl",queries)]:
 (root/"fixtures"/name).write_text("\n".join(json.dumps(x,ensure_ascii=False,sort_keys=True) for x in data)+"\n",encoding="utf-8")
sha={n:hashlib.sha256((root/"fixtures"/n).read_bytes()).hexdigest() for n in ["corpus.jsonl","queries.jsonl"]}
manifest={"experiment":"OBSERVER-RETRIEVAL-04-VERIFIER","status":"PREPARED_NOT_RUN","split_rule":"by concept_id first12 dev rest24 test; no v1-v3 concept reused","counts":{"entries":72,"queries":324,"queries_by_split":dict(Counter(q["split"] for q in queries)),"test_by_category":dict(Counter(q["category"] for q in queries if q["split"]=="test")),"dev_by_category":dict(Counter(q["category"] for q in queries if q["split"]=="dev"))},"sha256":sha,"top_k":3,"candidate_k":10,"context_budget_chars":1200,"validation":"structural only; no A/B, semantic or verifier evaluation run"}
(root/"fixtures/manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(manifest,ensure_ascii=False,indent=2))
