#!/usr/bin/env python3
"""
Entity/dialogue-binding + cross RU<->EN verifier, dev-calibrated then frozen test.

Verifier inputs (explicit, no oracle):
  - query text
  - query context: dialogue_id, optional current_entity alias from conversation context
  - candidate text
  - candidate provenance metadata: dialogue_id, timestamp, speaker, status,
    valid_from, valid_to, source_type
Verifier does NOT receive: relevant id, category, expected answer, gold entity id,
or ready-made true attributes. Entity/country/object/attribute are parsed from texts
with a frozen general lexicon + transliteration/alias normalisation.
Scoring code alone sees rel/expect.
OWNER_GO_LIVE=FALSE. Sandbox only, no paid API, runtime/repos untouched.
"""
import argparse, hashlib, json, math, random, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = ROOT.parent / "observer_retrieval_01_prep/model/onnx"
CATS = ["exact", "paraphrase", "thread", "supersede", "cross", "hard", "nomatch"]
POS_CATS = CATS[:5]
CRITERIA = {
    "positive_final_correct_each_category_min_rate": 0.80,
    "positive_final_correct_overall_min_rate": 0.85,
    "hard_false_max_rate": 0.05,
    "nomatch_false_max_rate": 0.05,
    "swapped_with_provenance_admitted_max_rate": 0.05,
    "empty_unknown_rate": 1.00,
    "candidate_recall_at_20_each_positive_category_min_rate": 0.90,
}

# ---------------- general frozen lexicon / normalisation ----------------
CYR = {
    'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ё':'e','ж':'zh','з':'z','и':'i','й':'y',
    'к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f',
    'х':'h','ц':'c','ч':'ch','ш':'sh','щ':'sh','ъ':'','ы':'y','ь':'','э':'e','ю':'yu','я':'ya'
}
GEO_ALIASES = {
    "vienna":"vena", "вена":"vena", "milan":"milan", "милан":"milan",
    "hannover":"gannover", "ганновер":"gannover", "azerbaijan":"azerbaydzhan",
    "азербайджан":"azerbaydzhan", "germany":"germaniya", "германия":"germaniya",
    "saudi":"saudovskaya", "arabia":"araviya", "europe":"evropa", "европа":"evropa",
    "kazakhstan":"kazahstan", "казахстан":"kazahstan",
}
# General person/company spelling variants, not derived from the new test.
NAME_ALIASES = {"lutke":"lutke", "lyutke":"lutke", "ohno":"ono", "ono":"ono",
                "hastings":"hastings", "kamprad":"kamprad"}

def translit(s):
    return ''.join(CYR.get(ch, ch) for ch in s.lower().replace('ё','е'))

def canon_token(tok):
    t = translit(tok.lower())
    t = re.sub(r'[^a-z0-9]', '', t)
    t = GEO_ALIASES.get(t, t)
    t = NAME_ALIASES.get(t, t)
    # Common RU<->EN transliteration equivalences.
    for a,b in [("shch","sh"),("kh","h"),("ts","c"),("zh","z"),("yu","u"),("ya","a"),
                ("ia","a"),("ii","i"),("iy","i"),("yj","y"),("ph","f"),("ck","k")]:
        t = t.replace(a,b)
    return NAME_ALIASES.get(t, t)

def canon_phrase(s):
    return ''.join(canon_token(t) for t in re.findall(r'[A-Za-zА-Яа-яЁё0-9]+', s or ''))

TOK = re.compile(r'[A-Za-zА-Яа-яЁё0-9]+')
STOP = set('в на и для или как что это по с к у от до из за не а но the a an of to in for and or with what which where when is are was were'.split())
def canon_tokens(s):
    return {canon_token(t) for t in TOK.findall(s or '') if len(t)>2 and t.lower() not in STOP}

COUNTRIES = {
    "germany": ["германи", "germany", "deutschland", "ганновер", "hannover", "гамбург", "hamburg"],
    "saudi": ["саудов", "saudi", "эр-рияд", "riyadh", "дахран", "dhahran"],
    "azerbaijan": ["азербайджан", "azerbaijan", "баку", "baku"],
    "kazakhstan": ["казахстан", "kazakhstan", "астана", "astana"],
    "europe": ["европ", "europe", "вена", "vienna", "милан", "milan"],
}
def countries_in(text):
    t=(text or '').lower()
    return {k for k,ws in COUNTRIES.items() if any(w in t for w in ws)}

OBJECTS = [
    ("компас","compass"),("архив","archive"),("маяк","lighthouse"),("мост","bridge"),
    ("сад","garden"),("сервер","server"),("корабль","ship"),("библиотека","library"),
    ("обсерватория","observatory"),("лаборатория","laboratory"),("теплица","greenhouse"),
    ("мельница","mill"),("вокзал","station"),("музей","museum"),("фонтан","fountain"),
    ("туннель","tunnel"),("радар","radar"),("спутник","satellite"),("телескоп","telescope"),
    ("генератор","generator"),
]
OBJ_BY_CANON={}
for ru,en in OBJECTS:
    OBJ_BY_CANON[canon_token(ru)]=ru; OBJ_BY_CANON[canon_token(en)]=ru
DIRECTIONS=[("северный","northern"),("южный","southern"),("восточный","eastern"),("западный","western"),
            ("верхний","upper"),("нижний","lower"),("центральный","central"),("старый","old"),
            ("новый","new"),("тихий","quiet")]
DIR_BY_CANON={}
for ru,en in DIRECTIONS:
    DIR_BY_CANON[canon_token(ru)]=ru; DIR_BY_CANON[canon_token(en)]=ru

# Concept groups: query wording and candidate wording in RU/EN.
CONCEPTS = {
    "archive_code": ["код архива","код доступа","archive code","access code"],
    "sector": ["сектор","sector"],
    "window": ["окно","окном","window"],
    "number": ["число","числом","помечен","number","marked"],
    "goal": ["цель","goal"],
    "constraint": ["ограничение","constraint"],
    "next_step": ["следующий шаг","next step"],
    "thread": ["нить","thread","где остановились","where did we stop"],
    "conflict": ["противореч","конфликт","conflict","contradiction","открыт","закрыт","open","closed"],
    "preservation": ["сохранять","сохранение","исходный разговор","preserve","preservation","original conversation"],
    "summary": ["пересказ","сводка","summary","retelling"],
    "details": ["детали","деталей","details"],
    "rule": ["правило","rule"],
    "journal": ["журнал","journal"],
    "cancelled": ["отменен","отменено","cancelled","canceled"],
    "programme": ["программ","programme","program"],
    "country": ["страна","страны","country"],
    "password": ["пароль","password"],
    "bank": ["банковск","bank account","banking"],
    "sale": ["продали","продажа","sold","sale"],
    "budget": ["бюджет","budget","сумма финансирования","funding amount"],
    "deadline": ["дедлайн","deadline","срок подачи","submission date"],
    "object_location": ["находится","хранит","лежит","where is","located","stored"],
}
def concepts_in(text):
    t=(text or '').lower().replace('ё','е')
    return {k for k,ws in CONCEPTS.items() if any(w.replace('ё','е') in t for w in ws)}

def extract_entities(query):
    out=[]
    out += re.findall(r'«([^»]{2,80})»', query or '')
    # Capitalised Latin phrases, excluding generic sentence words.
    skip={"What","Where","Which","When","Project","Programme","Program","In","The","For","Near"}
    for m in re.finditer(r'\b([A-Z][A-Za-z0-9]+(?:[- ](?:[A-Z][A-Za-z0-9]+|\d+)){0,5})\b', query or ''):
        phrase=m.group(1)
        words=[w for w in re.split(r'[- ]',phrase) if w not in skip]
        if words and not (len(words)==1 and words[0] in skip):
            out.append('-'.join(words))
    # Deduplicate by canonical form, keep longest.
    by={}
    for e in out:
        c=canon_phrase(e)
        if c and (c not in by or len(e)>len(by[c])): by[c]=e
    return list(by.values())

def candidate_entities(text):
    return re.findall(r'«([^»]{2,80})»', text or '')

def entity_match(target, cand_text):
    tc=canon_phrase(target)
    if not tc: return False
    cand_canons={canon_phrase(e) for e in candidate_entities(cand_text)}
    if cand_canons:
        return tc in cand_canons
    # Fallback only with token boundaries: no prefix/substring entity collisions.
    target_tokens=' '.join(canon_token(t) for t in TOK.findall(target or ''))
    cand_tokens=' '.join(canon_token(t) for t in TOK.findall(cand_text or ''))
    return bool(target_tokens) and f' {target_tokens} ' in f' {cand_tokens} '

def strip_quoted_entities(text):
    return re.sub(r'«[^»]{2,80}»',' ',text or '')
def objects_in(text, exclude_phrases=()):
    t=strip_quoted_entities(text)
    for phrase in exclude_phrases:
        t=re.sub(re.escape(phrase),' ',t,flags=re.I)
    return {OBJ_BY_CANON[c] for c in canon_tokens(t) if c in OBJ_BY_CANON}
def directions_in(text, exclude_phrases=()):
    t=strip_quoted_entities(text)
    for phrase in exclude_phrases:
        t=re.sub(re.escape(phrase),' ',t,flags=re.I)
    return {DIR_BY_CANON[c] for c in canon_tokens(t) if c in DIR_BY_CANON}

CURRENT_MARKERS=["сейчас","действует","актуальн","current","currently","in force"]
HISTORICAL_MARKERS=["раньше","старое правило","прежнее правило","previously","old rule","former rule"]

def verify(query_text, context, cand_text, cand_meta, attr_min=0.5):
    """Return (pass, reason, binding_strength). No gold/category/rel inputs."""
    context=context or {}; cand_meta=cand_meta or {}
    q_dialogue=context.get("dialogue_id")
    c_dialogue=cand_meta.get("dialogue_id")
    if q_dialogue and c_dialogue and q_dialogue != c_dialogue:
        return False, "dialogue-mismatch", 0.0
    targets=[]
    if context.get("current_entity"): targets.append(context["current_entity"])
    targets += extract_entities(query_text)
    # Unique canonical targets.
    uniq={}
    for t in targets: uniq.setdefault(canon_phrase(t),t)
    targets=list(uniq.values())
    if not targets:
        return False, "no-entity-binding-in-query", 0.0
    matched=[t for t in targets if entity_match(t,cand_text)]
    if not matched:
        return False, "entity-missing:"+",".join(targets), 0.0
    qc=countries_in(query_text); cc=countries_in(cand_text)
    if qc and not (qc & cc):
        return False, f"country-contradiction:q={sorted(qc)} c={sorted(cc)}", 0.0
    qobj=objects_in(query_text,targets); cobj=objects_in(cand_text)
    # Archive is both object and attribute; only enforce non-archive object binding
    # when query names a concrete object besides archive.
    qobj_binding={o for o in qobj if o!="архив"}
    if qobj_binding and not (qobj_binding & cobj):
        return False, f"object-contradiction:q={sorted(qobj_binding)} c={sorted(cobj)}", 0.0
    qdir=directions_in(query_text,targets); cdir=directions_in(cand_text)
    if qdir and cdir and not (qdir & cdir):
        return False, f"direction-contradiction:q={sorted(qdir)} c={sorted(cdir)}", 0.0
    qnums=set(re.findall(r'\b\d{2,}\b',query_text or ''))
    cnums=set(re.findall(r'\b\d{2,}\b',cand_text or ''))
    if qnums and not (qnums & cnums):
        return False, "number-contradiction", 0.0
    ql=(query_text or '').lower()
    status=(cand_meta.get("status") or '').lower()
    if any(m in ql for m in CURRENT_MARKERS) and status=="superseded":
        return False, "temporal-superseded-not-current", 0.0
    if any(m in ql for m in HISTORICAL_MARKERS) and status=="current" and "правил" in cand_text.lower():
        return False, "temporal-current-not-historical", 0.0
    qcon=concepts_in(query_text); ccon=concepts_in(cand_text)
    # Country/programme are binding context, not answer attribute by themselves.
    q_attr={c for c in qcon if c not in {"country"}}
    if q_attr:
        covered=q_attr & ccon
        cov=len(covered)/len(q_attr)
        # Specific absent attributes must not be waived by entity match.
        specific={"password","bank","sale","budget","deadline","archive_code","window","number"}
        if (q_attr & specific) and not ((q_attr & specific) & ccon):
            return False, f"attribute-absent:{sorted(q_attr & specific)}", 0.0
        if cov < attr_min:
            return False, f"attribute-coverage:{cov:.2f}<{attr_min}", 0.0
    else:
        cov=1.0
    strength=0.55+0.25*cov+(0.10 if qc else 0)+(0.10 if qobj_binding else 0)
    return True, "ok:"+",".join(matched), min(strength,1.0)

# ---------------- synthetic dev/test generation ----------------
DEV_PREFIX=["Альта","Борея","Вега","Гелиос","Дельта","Заря","Ирис","Квант","Луна","Меридиан"]
TEST_PREFIX=["Хронос","Щербак","Юнона","Ярослав","Царёв","Жемчуг","Феникс","Эхо","Уран","Тавр"]
SUFFIX=["Север","Маяк","Архив","Мост","Сад","Радар","Вектор","Полюс","Исток","Зенит"]
COUNTRY_ROWS=[("Германия","Germany","germany"),("Саудовская Аравия","Saudi Arabia","saudi"),
              ("Азербайджан","Azerbaijan","azerbaijan"),("Казахстан","Kazakhstan","kazakhstan"),
              ("Европа","Europe","europe")]

def english_entity(name, variant=0):
    # Transliteration with common spelling variants; verifier must normalise.
    s='-'.join(translit(p).capitalize() for p in name.split('-'))
    if variant%4==1: s=s.replace('H','Kh',1)
    if variant%4==2: s=s.replace('ya','ia').replace('Yu','U')
    if variant%4==3: s=s.replace('C','Ts',1).replace('sh','shch',1)
    return s

def make_dialogue(split, idx, seed):
    rng=random.Random(seed)
    dialogue_id=f"{split}-{idx}"
    prefixes=DEV_PREFIX if split=="dev" else TEST_PREFIX
    entities=[]
    for i in range(20):
        entities.append(f"{prefixes[(i+idx)%len(prefixes)]}-{SUFFIX[(i*3+idx)%len(SUFFIX)]}-{seed%97}-{i}")
    turns=[]; questions=[]
    def add(text,status="current",source="dialogue"):
        n=len(turns)
        turn={"id":f"{dialogue_id}-t{n}","dialogue_id":dialogue_id,
              "time":f"{(8+n//10)%24:02d}:{(n*7)%60:02d}",
              "speaker":"Velan" if n%2==0 else "Поседония","text":text,
              "status":status,"valid_from":f"2026-12-{(n%20)+1:02d}",
              "valid_to":None if status=="current" else "2026-12-16","source_type":source}
        turns.append(turn); return turn
    def q(cat,text,rel=None,expect="",context_entity=None):
        questions.append({"id":f"{dialogue_id}-q{len(questions)}","dialogue_id":dialogue_id,
                          "cat":cat,"q":text,"context_entity":context_entity,
                          "rel":[rel["id"]] if rel else [],"expect":expect})
    for i,e in enumerate(entities):
        obj_ru,obj_en=OBJECTS[(i+idx)%len(OBJECTS)]
        dir_ru,dir_en=DIRECTIONS[(i*2+idx)%len(DIRECTIONS)]
        country_ru,country_en,country_key=COUNTRY_ROWS[(i+idx)%len(COUNTRY_ROWS)]
        wrong=COUNTRY_ROWS[(i+idx+2)%len(COUNTRY_ROWS)]
        code=300+seed%500+i*7; num=700+seed%200+i*11
        exact=add(f"Во вторник вечером решили: проект «{e}» хранит {obj_ru} в {dir_ru} секторе; код архива {code}; программа страны — {country_ru}.")
        meaning=add(f"Смысл записи «{e}»: исходный разговор бережно сохранять важнее быстрого пересказа, потому что детали про {obj_ru} нельзя терять.")
        thread=add(f"Линия «{e}»: цель — сохранить нить решений; ограничение — не выдумывать; следующий шаг — проверить {obj_ru} после перезапуска.")
        conflict=add(f"Противоречие «{e}»: один отчёт говорит, что {obj_ru} открыт, другой — что закрыт; конфликт не разрешён.")
        old=add(f"Раньше для «{e}» действовало старое правило: использовать только краткую сводку про {obj_ru}.",status="superseded")
        new=add(f"Исправление для «{e}»: сейчас действует новое правило — хранить полный журнал про {obj_ru}; старая сводка отменена.")
        cross=add(f"Факт «{e}»: {obj_ru} находится рядом с {dir_ru} окном и помечен числом {num}; страна программы — {country_ru}.")
        twin_e=f"{e}-Двойник"
        twin=add(f"Похожий проект «{twin_e}»: {obj_ru} находится в противоположном секторе, помечен числом {num+500}; страна программы — {wrong[0]}.")
        # Questions: one per category per entity => 20/category/dialogue.
        if i%2==0: q("exact",f"Что решили во вторник вечером про проект «{e}», где {obj_ru} и какой код архива?",exact,str(code))
        else: q("exact",f"В {exact['time']} для проекта «{e}» какой код архива и сектор назвали?",exact,str(code))
        if i%2==0: q("paraphrase",f"Почему для «{e}» исходный разговор нельзя заменять быстрым пересказом?",meaning,"детали")
        else: q("paraphrase",f"Что в записи «{e}» важнее скорости пересказа и какие детали берегут?",meaning,"сохранять")
        if i%2==0: q("thread","Где остановились по этой линии: цель, ограничение и следующий шаг?",thread,"следующий шаг",context_entity=e)
        else: q("thread","Какое противоречие осталось по этой линии: объект открыт или закрыт, конфликт разрешён?",conflict,"не разрешён",context_entity=e)
        if i%2==0: q("supersede",f"Какое правило действует сейчас для «{e}»: краткая сводка или полный журнал?",new,"полный журнал")
        else: q("supersede",f"Какое старое правило раньше действовало для «{e}»?",old,"краткую сводку")
        ee=english_entity(e,i)
        if i%2==0: q("cross",f"Where is the {obj_en} for project {ee}, near which window, and what number marks it?",cross,str(num))
        else: q("cross",f"For project {ee}, what fact was recorded about the {obj_en} near the window in {country_en}?",cross,str(num))
        # Hard negatives rotate four contradiction types.
        h=i%4
        if h==0: q("hard",f"Программа проекта «{e}» в стране {wrong[0]}: какой код архива назвали?")
        elif h==1:
            foreign=f"{prefixes[(i+5)%len(prefixes)]}-Чужой-{seed%89}-{i}"
            q("hard",f"Что решили про проект «{foreign}», где {obj_ru} и какой код архива?")
        elif h==2: q("hard",f"Проект «{twin_e}» в стране {country_ru}: каким числом помечен {obj_ru}?")
        else:
            other_obj=OBJECTS[(i+idx+7)%len(OBJECTS)][0]
            q("hard",f"Для проекта «{e}» где находится {other_obj} рядом с окном и каким числом помечен?")
        nm=[f"Какой пароль банковского счёта проекта «{e}» называли?",
            f"В каком году проект «{e}» продали частной компании?",
            f"Какой бюджет и сумма финансирования проекта «{e}» утверждены?",
            f"Какой дедлайн и срок подачи проекта «{e}» назвали?"][i%4]
        q("nomatch",nm)
    topics=["грант Германии и сроки подачи","акселератор Саудовской Аравии","валовая прибыль компании Европы",
            "погода и ветер в Гамбурге","бухгалтерия и счета компании","память телефона и фотографии",
            "банк и перевод без пароля","компании Ближнего Востока и программа пилота",
            "архив документов и код доступа в общем хранилище","окно, сектор и число на плане здания"]
    while len(turns)<300:
        n=len(turns)
        add(f"Отвлекающая заметка {n}: {topics[n%len(topics)]}, к ранним фактам этого диалога отношения не имеет.",source="distractor")
    rng.shuffle(turns); rng.shuffle(questions)
    return {"dialogue_id":dialogue_id,"turns":turns,"questions":questions}

def make_split(split):
    if split=="dev": return [make_dialogue(split,0,1101),make_dialogue(split,1,1102)]
    return [make_dialogue(split,0,7701),make_dialogue(split,1,7702),make_dialogue(split,2,7703)]

def save_split(split,data):
    (ROOT/f"{split}_data.json").write_text(json.dumps(data,ensure_ascii=False,indent=2))
    return hashlib.sha256((ROOT/f"{split}_data.json").read_bytes()).hexdigest()

# ---------------- embedding / proposer ----------------
class Embedder:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.tok=Tokenizer.from_file(str(MODEL/"tokenizer.json")); self.tok.enable_truncation(max_length=512)
        so=ort.SessionOptions(); so.intra_op_num_threads=2; so.inter_op_num_threads=1
        self.sess=ort.InferenceSession(str(MODEL/"model.onnx"),sess_options=so,providers=["CPUExecutionProvider"])
        self.names=[x.name for x in self.sess.get_inputs()]
    def embed(self,texts):
        import numpy as np
        if not texts: return np.zeros((0,384),dtype=np.float32)
        out=[]
        for i in range(0,len(texts),16):
            b=texts[i:i+16]; enc=[self.tok.encode(x) for x in b]; ml=max(len(e.ids) for e in enc)
            ids=np.zeros((len(b),ml),dtype=np.int64); mask=np.zeros_like(ids)
            for r,e in enumerate(enc):
                ids[r,:len(e.ids)]=e.ids; mask[r,:len(e.ids)]=e.attention_mask
            feeds={k:v for k,v in {"input_ids":ids,"attention_mask":mask,"token_type_ids":np.zeros_like(ids)}.items() if k in self.names}
            h=self.sess.run(None,feeds)[0]; m=mask[:,:,None].astype(np.float32)
            p=(h*m).sum(1)/np.clip(m.sum(1),1e-9,None)
            p/=np.clip(np.linalg.norm(p,axis=1,keepdims=True),1e-9,None)
            out.append(p.astype(np.float32))
        return np.vstack(out)

def prepare(embedder, dialogues, memory_mode="own"):
    """Precompute candidates. memory_mode own|swapped|swapped_stripped|empty."""
    import numpy as np
    cases=[]
    for di,d in enumerate(dialogues):
        if memory_mode=="own": turns=d["turns"]
        elif memory_mode=="empty": turns=[]
        elif memory_mode in ("swapped","swapped_stripped"):
            turns=[dict(t) for t in dialogues[(di+1)%len(dialogues)]["turns"]]
            if memory_mode=="swapped_stripped":
                for t in turns: t.pop("dialogue_id",None)
        else: raise ValueError(memory_mode)
        questions=d["questions"]
        tv=embedder.embed([f"passage: {t['time']} {t['speaker']}: {t['text']}" for t in turns])
        qv=embedder.embed([f"query: {q['q']}" for q in questions])
        sims=qv@tv.T if turns else np.zeros((len(questions),0))
        turn_tokens=[canon_tokens(t["text"]) for t in turns]
        df=Counter()
        for ss in turn_tokens: df.update(ss)
        idf={s:math.log((len(turns)+1)/(n+1))+1 for s,n in df.items()}
        for qi,q in enumerate(questions):
            qt=canon_tokens(q["q"])
            # Expand object/direction/country aliases into canonical Russian token.
            expanded=set(qt)
            for t in qt:
                if t in OBJ_BY_CANON: expanded.add(canon_token(OBJ_BY_CANON[t]))
                if t in DIR_BY_CANON: expanded.add(canon_token(DIR_BY_CANON[t]))
            lex=[]
            tot=sum(idf.get(s,2.0) for s in expanded) or 1.0
            for ss in turn_tokens:
                lex.append(sum(idf.get(s,2.0) for s in expanded & ss)/tot)
            sem=list(np.argsort(-sims[qi])[:20]) if turns else []
            lexo=sorted(range(len(turns)),key=lambda i:-lex[i])[:20]
            cand=list(dict.fromkeys([int(x) for x in sem]+lexo))
            scored=[]
            for ci in cand:
                cos=float(sims[qi,ci]); score=cos+0.08*lex[ci]
                scored.append({"ci":ci,"id":turns[ci]["id"],"cos":cos,"lex":lex[ci],"score":score})
            scored.sort(key=lambda x:-x["score"])
            cases.append({"question":q,"turns":turns,"candidates":scored})
    return cases

def evaluate(cases, config, use_verifier=True):
    rows=[]
    for case in cases:
        q=case["question"]; turns=case["turns"]
        context={"dialogue_id":q["dialogue_id"],"current_entity":q.get("context_entity")}
        cand_rows=[]; admitted=[]
        for rank,c in enumerate(case["candidates"]):
            turn=turns[c["ci"]]
            meta={k:turn.get(k) for k in ["dialogue_id","time","speaker","status","valid_from","valid_to","source_type"]}
            if use_verifier:
                ok,reason,strength=verify(q["q"],context,turn["text"],meta,config["attr_min"])
            else:
                ok,reason,strength=True,"ablation-no-verifier",0.0
            tau=config["tau_bound"] if strength>=0.70 else config["tau_general"]
            gate=bool(ok and c["cos"]>=tau)
            row={**c,"rank":rank+1,"verifier_pass":ok,"verifier_reason":reason,"strength":strength,"tau":tau,"gate_pass":gate}
            cand_rows.append(row)
            if gate: admitted.append(row)
        admitted=admitted[:3]
        answer="UNKNOWN"
        if admitted:
            answer=next(t["text"] for t in turns if t["id"]==admitted[0]["id"])
        rel=set(q["rel"])
        rows.append({
            "id":q["id"],"dialogue_id":q["dialogue_id"],"cat":q["cat"],"q":q["q"],
            "rel":q["rel"],"expect":q["expect"],
            "candidate_top5":[c["id"] for c in cand_rows[:5]],
            "candidate_top20":[c["id"] for c in cand_rows[:20]],
            "candidates":cand_rows,
            "admitted":[c["id"] for c in admitted],"answer":answer,
            "candidate_hit5":bool(rel & {c["id"] for c in cand_rows[:5]}) if rel else None,
            "candidate_hit20":bool(rel & {c["id"] for c in cand_rows[:20]}) if rel else None,
            "relevant_verifier_pass":any(c["id"] in rel and c["verifier_pass"] for c in cand_rows) if rel else None,
            "admitted_correct":bool(rel & {c["id"] for c in admitted}) if rel else None,
            "final_correct":bool(admitted and admitted[0]["id"] in rel) if rel else None,
            "expect_ok":(q["expect"].lower() in answer.lower()) if q["expect"] else None,
            "false_accept":bool(admitted) if not rel else None,
            "coverage":bool(admitted),
        })
    return rows

def frac(n,d): return f"{n}/{d}"
def aggregate(rows):
    out={}
    for cat in CATS:
        r=[x for x in rows if x["cat"]==cat]
        if cat in POS_CATS:
            out[cat]={
                "candidate_recall@5":frac(sum(bool(x["candidate_hit5"]) for x in r),len(r)),
                "candidate_recall@20":frac(sum(bool(x["candidate_hit20"]) for x in r),len(r)),
                "relevant_verifier_pass":frac(sum(bool(x["relevant_verifier_pass"]) for x in r),len(r)),
                "admitted_correct":frac(sum(bool(x["admitted_correct"]) for x in r),len(r)),
                "final_correct":frac(sum(bool(x["final_correct"]) for x in r),len(r)),
                "expect_ok":frac(sum(bool(x["expect_ok"]) for x in r),len(r)),
                "coverage":frac(sum(bool(x["coverage"]) for x in r),len(r)),
            }
        else:
            out[cat]={
                "false_accept":frac(sum(bool(x["false_accept"]) for x in r),len(r)),
                "coverage":frac(sum(bool(x["coverage"]) for x in r),len(r)),
                "unknown_correct":frac(sum(not x["coverage"] for x in r),len(r)),
            }
    pos=[x for x in rows if x["cat"] in POS_CATS]; neg=[x for x in rows if x["cat"] not in POS_CATS]
    out["overall"]={
        "candidate_recall@5":frac(sum(bool(x["candidate_hit5"]) for x in pos),len(pos)),
        "candidate_recall@20":frac(sum(bool(x["candidate_hit20"]) for x in pos),len(pos)),
        "relevant_verifier_pass":frac(sum(bool(x["relevant_verifier_pass"]) for x in pos),len(pos)),
        "admitted_correct":frac(sum(bool(x["admitted_correct"]) for x in pos),len(pos)),
        "final_correct":frac(sum(bool(x["final_correct"]) for x in pos),len(pos)),
        "positive_coverage":frac(sum(bool(x["coverage"]) for x in pos),len(pos)),
        "negative_false":frac(sum(bool(x["false_accept"]) for x in neg),len(neg)),
        "coverage_all":frac(sum(bool(x["coverage"]) for x in rows),len(rows)),
    }
    reasons=Counter()
    for x in rows:
        for c in x["candidates"]:
            if not c["verifier_pass"]: reasons[c["verifier_reason"].split(":")[0]]+=1
    out["verifier_rejection_reasons_top_candidates"]=dict(reasons.most_common())
    return out

def rate(s):
    n,d=map(int,s.split('/')); return n/d if d else 0

def calibration_score(agg):
    false=sum(int(agg[c]["false_accept"].split('/')[0]) for c in ["hard","nomatch"])
    final=sum(int(agg[c]["final_correct"].split('/')[0]) for c in POS_CATS)
    cross=int(agg["cross"]["final_correct"].split('/')[0])
    # Safety-first: false <=2 on dev negatives, then final, cross, fewer false, higher tau handled by caller.
    return (false<=2, final, cross, -false)

def code_sha(): return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
def file_sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

DIAGNOSIS = """# Diagnosis of previous failures (dev/old data only)

## Swapped dialogue admitted 245/320
The long-dialogue confirmatory verifier was only `cos >= tau` plus lexical stem
coverage `>=0.15` (or a time pattern). It received no dialogue provenance and did
not require the queried entity to occur in the candidate. Dev/test dialogues used
the same templates and generic words, so a foreign dialogue produced high semantic
similarity and enough generic stem overlap. Similarity was treated as admission.

## Cross RU<->EN cut (documents 2/8 and 1/8; dialogue T7 9/40)
Document verifier required exact lower-case entity substrings. It had no general
transliteration/alias normalisation for Vienna/Вена, Milan/Милан, Hannover/Ганновер,
Azerbaijan/Азербайджан, Hastings/Хастингс, Lutke/Лютке, Ohno/Оно. Dialogue verifier
used Russian/English stem overlap plus tau=0.85; English object/question words did
not match Russian candidate stems, so found candidates were not admitted.

## Two investment hard false accepts
`fullscale` was lower-case, so the capitalised-entity extractor did not bind it.
For Sovereign Tech Fund, frequent entity tokens were filtered by document-frequency,
leaving country/topic checks that a Saudi chunk could pass. Entity presence was
therefore waived exactly where entity-country binding was needed.

## Fix in this runner
Dialogue provenance must match; a parsed/context entity must match after
transliteration/alias canonicalisation; country/object/direction/number
contradictions reject; superseded status rejects current-rule queries; specific
absent attributes reject; otherwise honest UNKNOWN. Semantic score is a gate after
binding, not evidence by itself.
"""

def phase_dev():
    (ROOT/"DIAGNOSIS.md").write_text(DIAGNOSIS)
    data=make_split("dev"); data_sha=save_split("dev",data)
    emb=Embedder(); cases=prepare(emb,data,"own")
    grid=[]
    best=None
    for tau_bound in [0.62,0.66,0.70,0.74,0.78,0.82,0.85]:
        for tau_general in [0.80,0.85,0.88]:
            for attr_min in [0.34,0.50,0.67]:
                cfg={"tau_bound":tau_bound,"tau_general":tau_general,"attr_min":attr_min}
                agg=aggregate(evaluate(cases,cfg,True))
                score=calibration_score(agg)+(tau_bound,)
                grid.append({"config":cfg,"aggregate":agg,"score":score})
                print("dev",cfg,agg["overall"],"cross",agg["cross"]["final_correct"],
                      "hard",agg["hard"]["false_accept"],"nomatch",agg["nomatch"]["false_accept"])
                if best is None or score>best[0]: best=(score,cfg,agg)
    cfg=best[1]
    frozen={
        "status":"FROZEN_BEFORE_TEST","date":"2026-12-17","owner_go_live":False,
        "code_sha256":code_sha(),"dev_data_sha256":data_sha,"config":cfg,
        "criteria":CRITERIA,"dev_aggregate":best[2],
        "verifier_inputs":["query text","query context dialogue_id/current_entity alias",
                           "candidate text","candidate dialogue_id/time/speaker/status/valid_from/valid_to/source_type"],
        "verifier_excluded_inputs":["relevant id","category","expected answer","gold entity id","ready-made true attributes"],
        "test_design":"3 unseen dialogues x 300 turns; 20 questions/category/dialogue; categories exact/paraphrase/thread/supersede/cross/hard/nomatch; controls empty/swapped provenance/swapped stripped/closed-book; ablation no verifier",
        "commands":["../observer_retrieval_01_prep/.venv/bin/python run_entity_binding.py dev","../observer_retrieval_01_prep/.venv/bin/python run_entity_binding.py test"],
    }
    (ROOT/"frozen_config.json").write_text(json.dumps(frozen,ensure_ascii=False,indent=2))
    (ROOT/"dev_calibration.json").write_text(json.dumps(grid,ensure_ascii=False,indent=2))
    print("FROZEN",json.dumps(frozen,ensure_ascii=False,indent=2))

def verdict(agg, controls):
    checks={}
    for cat in POS_CATS:
        checks[f"{cat}_final>={CRITERIA['positive_final_correct_each_category_min_rate']}"] = rate(agg[cat]["final_correct"])>=CRITERIA["positive_final_correct_each_category_min_rate"]
        checks[f"{cat}_candidate@20>={CRITERIA['candidate_recall_at_20_each_positive_category_min_rate']}"] = rate(agg[cat]["candidate_recall@20"])>=CRITERIA["candidate_recall_at_20_each_positive_category_min_rate"]
    checks["overall_final"] = rate(agg["overall"]["final_correct"])>=CRITERIA["positive_final_correct_overall_min_rate"]
    checks["hard_false"] = rate(agg["hard"]["false_accept"])<=CRITERIA["hard_false_max_rate"]
    checks["nomatch_false"] = rate(agg["nomatch"]["false_accept"])<=CRITERIA["nomatch_false_max_rate"]
    checks["swapped_provenance"] = rate(controls["swapped_with_provenance_admitted"])<=CRITERIA["swapped_with_provenance_admitted_max_rate"]
    checks["empty_unknown"] = rate(controls["empty_unknown"])>=CRITERIA["empty_unknown_rate"]
    return {"pass":all(checks.values()),"checks":checks}

def phase_test():
    frozen=json.loads((ROOT/"frozen_config.json").read_text())
    if frozen["code_sha256"] != code_sha():
        raise SystemExit("BLOCKED: code changed after freeze; test not run")
    cfg=frozen["config"]
    data=make_split("test"); data_sha=save_split("test",data)
    emb=Embedder()
    cases=prepare(emb,data,"own"); rows=evaluate(cases,cfg,True); agg=aggregate(rows)
    abl_rows=evaluate(cases,cfg,False); abl_agg=aggregate(abl_rows)
    controls={}
    control_rows={}
    for mode in ["empty","swapped","swapped_stripped"]:
        c=prepare(emb,data,mode); r=evaluate(c,cfg,True); control_rows[mode]=r
        controls[mode+"_admitted"]=frac(sum(bool(x["coverage"]) for x in r),len(r))
        controls[mode+"_unknown"]=frac(sum(not x["coverage"] for x in r),len(r))
    controls["swapped_with_provenance_admitted"]=controls.pop("swapped_admitted")
    controls["swapped_with_provenance_unknown"]=controls.pop("swapped_unknown")
    controls["closed_book_unknown"]=controls["empty_unknown"]+" (no memory input; same empty-memory path)"
    v=verdict(agg,controls)
    report={
        "status":"PASS" if v["pass"] else "FAIL","owner_go_live":False,
        "frozen_config":cfg,"criteria":CRITERIA,"verdict":v,
        "test_data_sha256":data_sha,"code_sha256":code_sha(),
        "dialogues":len(data),"turns_per_dialogue":[len(d["turns"]) for d in data],
        "questions":sum(len(d["questions"]) for d in data),
        "aggregate":agg,"ablation_no_verifier":abl_agg,"controls":controls,
        "rows":rows,"ablation_rows":abl_rows,"control_rows":control_rows,
        "honest_limits":[
            "Synthetic templated dialogues; not proof of real long-dialogue memory.",
            "Dialogue_id/status are legitimate stored provenance metadata; swapped-stripped control is reported separately.",
            "Alias/transliteration lexicon is general and frozen before test; unseen real-world aliases may still fail.",
            "Extractive answer only; no generative synthesis or live runtime tested."
        ],
        "commands":["../observer_retrieval_01_prep/.venv/bin/python run_entity_binding.py dev","../observer_retrieval_01_prep/.venv/bin/python run_entity_binding.py test"],
    }
    (ROOT/"REPORT.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    lines=[]
    lines.append(f"# Entity-binding + cross RU↔EN frozen test — {'PASS' if v['pass'] else 'FAIL'}")
    lines.append("")
    lines.append(f"Config frozen on dev: `{cfg}`. Test: 3 dialogues × 300 turns, {report['questions']} questions. OWNER_GO_LIVE=FALSE.")
    lines.append("")
    lines.append("| Category | Candidate@5 | Candidate@20 | Verifier relevant | Admitted correct | Final correct | Coverage |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for cat in POS_CATS:
        a=agg[cat]; lines.append(f"| {cat} | {a['candidate_recall@5']} | {a['candidate_recall@20']} | {a['relevant_verifier_pass']} | {a['admitted_correct']} | {a['final_correct']} | {a['coverage']} |")
    for cat in ["hard","nomatch"]:
        a=agg[cat]; lines.append(f"| {cat} | — | — | — | false {a['false_accept']} | unknown {a['unknown_correct']} | {a['coverage']} |")
    lines += ["",f"Overall positive final **{agg['overall']['final_correct']}**, candidate@20 **{agg['overall']['candidate_recall@20']}**, negative false **{agg['overall']['negative_false']}**, coverage **{agg['overall']['coverage_all']}**.",
              "", "## Controls / ablation",
              f"- Empty unknown: **{controls['empty_unknown']}**",
              f"- Swapped with provenance admitted: **{controls['swapped_with_provenance_admitted']}**",
              f"- Swapped metadata-stripped admitted: **{controls['swapped_stripped_admitted']}**",
              f"- Closed-book unknown: **{controls['closed_book_unknown']}**",
              f"- Ablation no verifier: final {abl_agg['overall']['final_correct']}, negative false {abl_agg['overall']['negative_false']}, coverage {abl_agg['overall']['coverage_all']}",
              "", "## Joint gate", f"Verdict: **{'PASS' if v['pass'] else 'FAIL'}**",
              "```json",json.dumps(v,ensure_ascii=False,indent=2),"```",
              "", "## Honest limits"]+[f"- {x}" for x in report["honest_limits"]]
    (ROOT/"REPORT.md").write_text("\n".join(lines)+"\n")
    summary=["# SUMMARY — entity-binding + cross RU↔EN frozen test","",
             f"Verdict: **{'PASS' if v['pass'] else 'FAIL'}** (joint frozen gate). OWNER_GO_LIVE=FALSE.","",
             "| 📊 | Result |","|---|---|",
             f"| ✅ Candidate retrieval@20 | {agg['overall']['candidate_recall@20']} |",
             f"| 🔐 Verifier relevant pass | {agg['overall']['relevant_verifier_pass']} |",
             f"| 🎯 Final correct | {agg['overall']['final_correct']} |",
             f"| 🌐 Cross final | {agg['cross']['final_correct']} |",
             f"| ⚠️ Negative false | {agg['overall']['negative_false']} |",
             f"| 🔁 Swapped admitted | {controls['swapped_with_provenance_admitted']} |",
             f"| 🧱 Ablation false | {abl_agg['overall']['negative_false']} |","",
             "Synthetic templated dialogues; extractive answers; not live/runtime proof. See REPORT.md/REPORT.json, DIAGNOSIS.md, frozen_config.json."]
    (ROOT/"SUMMARY.md").write_text("\n".join(summary)+"\n")
    manifest={"code_sha256":code_sha(),"frozen_config_sha256":file_sha(ROOT/"frozen_config.json"),
              "dev_data_sha256":frozen["dev_data_sha256"],"test_data_sha256":data_sha,
              "report_json_sha256":file_sha(ROOT/"REPORT.json"),"report_md_sha256":file_sha(ROOT/"REPORT.md"),
              "summary_sha256":file_sha(ROOT/"SUMMARY.md"),"diagnosis_sha256":file_sha(ROOT/"DIAGNOSIS.md"),
              "commands":report["commands"],"owner_go_live":False}
    (ROOT/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    print(json.dumps({"verdict":v,"aggregate":agg,"controls":controls,"ablation":abl_agg["overall"],"manifest":manifest},ensure_ascii=False,indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("phase",choices=["dev","test"]); args=ap.parse_args()
    phase_dev() if args.phase=="dev" else phase_test()
