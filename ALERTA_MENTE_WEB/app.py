import json,re,unicodedata
from pathlib import Path
from datetime import datetime
from flask import Flask,render_template,request,jsonify
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.metrics import accuracy_score,classification_report,confusion_matrix
from nltk.stem.snowball import SnowballStemmer
ROOT=Path(__file__).resolve().parent
C=json.loads((ROOT/"config.json").read_text(encoding="utf-8"))
D=C["datos"]; DF=pd.DataFrame(D); STEM=SnowballStemmer("spanish")
DEP=C["INDICADORES_DEPRESION"]; ANS=C["INDICADORES_ANSIEDAD"]; EDEP=C["EXPRESIONES_DEPRESION"]; EANS=C["EXPRESIONES_ANSIEDAD"]; RISK=C["EXPRESIONES_APOYO_INMEDIATO"]
NEG=set(C["NEGACIONES"]); DOM=C["DOMINIOS_PERSONALES"]; IMP=C["MARCADORES_IMPACTO"]; MAL=C["MARCADORES_MALESTAR"]; BIEN=C["MARCADORES_BIENESTAR"]
def clean(s):
 s=str(s).lower();s=re.sub(r"http\S+|www\.\S+","",s);s=re.sub(r"[^a-záéíóúñü ]"," ",s);return re.sub(r"\s+"," ",s).strip()
def unaccent(s):return "".join(c for c in unicodedata.normalize("NFD",s) if unicodedata.category(c)!="Mn")
def tokens(s):return re.findall(r"[a-záéíóúñü]+",clean(s))
def stems(s):return [STEM.stem(x) for x in tokens(s)]
def find(s,items):
 n=unaccent(clean(s));out=[]
 for x in items:
  q=unaccent(clean(x))
  if not q:continue
  for m in re.finditer(r"(?<!\w)"+re.escape(q)+r"(?!\w)",n):
   if q.split()[0] not in {"no","nadie","nunca","ya"} and any(w in NEG for w in n[:m.start()].split()[-3:]):continue
   out.append(m.group())
 return list(dict.fromkeys(out))
def indicators(s):return {"depresion":find(s,DEP+EDEP),"ansiedad":find(s,ANS+EANS),"apoyo_inmediato":find(s,RISK)}
def context(s):
 n=unaccent(clean(s));domains=[];phrases=[]
 for k,terms in DOM.items():
  got=[t for t in terms if re.search(r"(?<!\w)"+re.escape(unaccent(clean(t)))+r"(?!\w)",n)]
  if got:domains.append(k);phrases+=got
 def hits(xs):return [x for x in xs if re.search(r"(?<!\w)"+re.escape(unaccent(x))+r"(?!\w)",n)]
 impact,distress,well=hits(IMP),hits(MAL),hits(BIEN)
 return {"dominios":domains,"frases_contexto":phrases,"marcadores_impacto":impact,"malestar":distress,"bienestar":well,"contexto_emocional":bool(domains and (impact or distress or well))}
def positive(s):
 n=unaccent(clean(s))
 pats=[r"\bme siento (?:muy )?feliz\b",r"\bme siento (?:muy )?tranquilo\b",r"\bme siento (?:muy )?tranquila\b",r"\bestoy (?:muy )?feliz\b",r"\bestoy (?:muy )?content[oa]\b",r"\bme siento alegre\b",r"\bme siento en paz\b",r"\bme siento bien\b",r"\btengo esperanza\b",r"\bme siento motivad[oa]\b",r"\bme siento orgullos[oa]\b"]
 for p in pats:
  for m in re.finditer(p,n):
   if not any(w in NEG for w in n[:m.start()].split()[-3:]):return True
 return False
def relevant(s):
 if find(s,DEP+ANS+EDEP+EANS+RISK):return True
 c=context(s)
 if c["contexto_emocional"]:return True
 return bool(find(s,["nadie me entiende","no encajo","me hacen bullying","sufro bullying","me ignoran","me excluyen","me insultan","se burlan de mi","odio a mi familia","problemas en casa","mis padres discuten","me va mal en la escuela","me hacen sentir mal","me siento mal","no puedo mas","estoy harto","estoy harta","estoy cansado de todo","estoy cansada de todo","me siento solo","me siento sola","tengo problemas con mis amigos","tengo problemas con mi familia","tengo problemas en la escuela"]))
Xtr,Xte,ytr,yte=train_test_split(DF.texto,DF.categoria,test_size=.25,random_state=42,stratify=DF.categoria)
def pipe(clf):return Pipeline([("tfidf",TfidfVectorizer(preprocessor=lambda s:" ".join(tokens(s)),ngram_range=(1,2))),("clasificador",clf)])
LR=pipe(LogisticRegression(max_iter=1000,class_weight="balanced")); NB=pipe(MultinomialNB()); LR.fit(Xtr,ytr);NB.fit(Xtr,ytr)
LABELS=["bienestar","neutral","malestar"]; PR=classification_report(yte,LR.predict(Xte),labels=LABELS,output_dict=True,zero_division=0);PN=classification_report(yte,NB.predict(Xte),labels=LABELS,output_dict=True,zero_division=0)
ML=confusion_matrix(yte,LR.predict(Xte),labels=LABELS).tolist();MN=confusion_matrix(yte,NB.predict(Xte),labels=LABELS).tolist()
stats={"analisis":0,"bienestar":0,"neutral":0,"malestar":0};history=[];last=""
def evidence(model,s):
 v=model.named_steps["tfidf"];cl=model.named_steps["clasificador"];vec=v.transform([s]);names=v.get_feature_names_out();idx=vec.nonzero()[1]
 if not len(idx):return []
 cls=list(cl.classes_);ci=cls.index(model.predict([s])[0])
 if hasattr(cl,"coef_"):
  cf=cl.coef_;w=cf[0] if len(cls)==2 and ci==1 else (-cf[0] if len(cls)==2 else cf[ci])
 else:
  others=[i for i in range(len(cls)) if i!=ci];w=cl.feature_log_prob_[ci]-cl.feature_log_prob_[others].mean(axis=0)
 vals=sorted([(names[i],float(vec[0,i]*w[i])) for i in idx if vec[0,i]*w[i]>0],key=lambda x:x[1],reverse=True)
 return [x for x,_ in vals[:6]]
def analyze(s):
 ind=indicators(s);ctx=context(s);a=LR.predict([s])[0];b=NB.predict([s])[0];pos=positive(s)
 if pos and not ctx["malestar"]:a=b="bienestar"
 elif ctx["contexto_emocional"]:
  if ctx["malestar"] or ind["depresion"] or ind["ansiedad"] or (ctx["marcadores_impacto"] and not ctx["bienestar"]):a=b="malestar"
  elif ctx["bienestar"]:a=b="bienestar"
 cat=a;el=evidence(LR,s);en=evidence(NB,s);phr=list(dict.fromkeys(ind["depresion"]+ind["ansiedad"]+ctx["frases_contexto"]+ctx["marcadores_impacto"]+ctx["malestar"]+ctx["bienestar"]))
 parts=[]
 if ctx["dominios"]:parts.append("Temas personales mencionados: "+", ".join(ctx["dominios"])+".")
 if phr:parts.append("Fragmentos o palabras detectadas: "+", ".join(phr)+".")
 if el or en:parts.append("Términos con mayor contribución interna: "+", ".join(list(dict.fromkeys(el[:5]+en[:5])))+".")
 parts.append({"bienestar":"La lectura automática encontró más señales lingüísticas de bienestar o apoyo.","malestar":"La lectura automática encontró señales de una experiencia difícil o de impacto emocional.","neutral":"Los modelos no identificaron un patrón suficientemente claro con los ejemplos disponibles."}[cat])
 if ind["apoyo_inmediato"]:
  rec=["Busca ahora a una persona adulta de confianza y dile claramente que necesitas acompañamiento.","Si existe peligro inmediato, llama al 911 o pide a alguien cercano que lo haga.","En México puedes comunicarte con Línea de la Vida al 800 911 2000."]
 elif cat=="bienestar":rec=["Reconoce qué actividades y relaciones contribuyen a tu bienestar.","Mantén un equilibrio entre responsabilidades, descanso y actividades agradables.","Cuida tus vínculos con personas de confianza."]
 elif cat=="malestar":rec=["Comparte cómo te has sentido con una persona adulta de confianza u orientador.","Elige una actividad cotidiana pequeña y manejable.","Si el malestar persiste o afecta tus actividades, solicita apoyo profesional con ayuda de una persona adulta."]
 else:rec=["Añade contexto sobre qué ocurrió y cómo influye en tus actividades.","Describe qué sentiste y qué tipo de apoyo sería útil.","Una clasificación neutral no significa que tu experiencia carezca de importancia."]
 if ind["ansiedad"] and cat=="malestar":rec.append("Identifica la preocupación principal y separa lo que puedes atender ahora de lo que no depende de ti.")
 stats["analisis"]+=1;stats[cat]+=1;history.insert(0,{"fecha":datetime.now().strftime("%d/%m/%Y %H:%M"),"categoria":cat.capitalize(),"depresion":len(ind["depresion"]),"ansiedad":len(ind["ansiedad"]),"apoyo":"Sí" if ind["apoyo_inmediato"] else "No"})
 return {"categoria":cat,"pred_lr":a,"pred_nb":b,"sintesis":" ".join(parts)+" Esta interpretación del lenguaje no es un diagnóstico.","evidencia_lr":el,"evidencia_nb":en,"puntajes":{"lr":{k:round(float(v)*100,1) for k,v in zip(LR.classes_,LR.predict_proba([s])[0])},"nb":{k:round(float(v)*100,1) for k,v in zip(NB.classes_,NB.predict_proba([s])[0])}},"indicadores":ind,"contexto":ctx,"recomendaciones":rec}
app=Flask(__name__)
@app.get("/")
def home():return render_template("index.html")
@app.post("/api/analizar")
def api_analyze():
 global last
 s=(request.json or {}).get("texto","").strip()
 if not s:return jsonify(error="Escribe un texto antes de analizarlo."),400
 if len(s)>5000:return jsonify(error="El texto supera el límite de 5,000 caracteres."),400
 if not relevant(s):return jsonify(error="El texto no contiene suficientes elementos relacionados con bienestar o malestar emocional. Describe cómo te sientes o qué situación te afecta."),422
 last=s;return jsonify(resultado=analyze(s))
@app.get("/api/estadisticas")
def api_stats():return jsonify(estadisticas=stats,historial=history[:100])
@app.post("/api/borrar")
def api_clear():
 history.clear()
 for k in stats:stats[k]=0
 return jsonify(ok=True)
@app.get("/api/nlp")
def api_nlp():
 if not last:return jsonify(error="Primero realiza un análisis."),404
 t=tokens(last);return jsonify(texto=last,tokens=t,lemas=t,raices=[STEM.stem(x) for x in t])
@app.get("/api/tecnico")
def api_tech():
 return jsonify(ejemplos=len(DF),entrenamiento=len(Xtr),prueba=len(Xte),distribucion=DF.categoria.value_counts().to_dict(),precision={"Regresión Logística":round(accuracy_score(yte,LR.predict(Xte))*100,2),"Naive Bayes":round(accuracy_score(yte,NB.predict(Xte))*100,2)},reportes={"Regresión Logística":PR,"Naive Bayes":PN},matrices={"Regresión Logística":ML,"Naive Bayes":MN},etiquetas=LABELS)
if __name__=="__main__":app.run(host="0.0.0.0",port=5000,debug=False)
