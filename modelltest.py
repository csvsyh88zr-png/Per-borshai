"""Isolated CPU-only evaluation. Only fixed test sentences, no portfolio data."""
import json
import time
import urllib.request
import tempfile
from pathlib import Path

MODELS=[
 ("Xenova/paraphrase-multilingual-MiniLM-L12-v2","2c4055b12046f11709e9df2c122e59ffbdc2f900",
  "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2","apache-2.0"),
 ("Xenova/multilingual-e5-small","761b726dd34fb83930e26aab4e9ac3899aa1fa78","intfloat/multilingual-e5-small","mit")]
LABELS={
 "kontrakt":"Selskapet tildeles en ny kontrakt. Company wins a contract.",
 "varsel":"Selskapet nedjusterer resultatforventningene. Profit warning.",
 "oppkjøp":"Selskapet kjøper en annen virksomhet. Acquisition or merger.",
 "innside":"En primærinnsider handler aksjer. Insider trade.",
 "finans":"Selskapet henter kapital eller låner penger. Financing or equity issue.",
 "annet":"Annen melding. Invitation to a presentation, calendar or other news."}
CASES=[
 ("Rederiet sikret seg en avtale for to nye skip","kontrakt"),
 ("Signed a framework agreement for subsea services","kontrakt"),
 ("Kunden kansellerer ordren","annet"),
 ("Lavere marginer gir svakere utsikter for året","varsel"),
 ("Management cuts full year earnings guidance","varsel"),
 ("Det er ingen endring i forventet resultat","annet"),
 ("Bud på alle aksjene i konkurrenten","oppkjøp"),
 ("Group acquires 80 percent of regional operator","oppkjøp"),
 ("Styreleder har solgt 5000 aksjer","innside"),
 ("Mandatory notification of trade by CFO","innside"),
 ("Ny milliardemisjon gjennomført","finans"),
 ("New revolving credit facility secured","finans"),
 ("Invitasjon til kvartalspresentasjon","annet"),
 ("Annual general meeting date announced","annet"),
 ("Ledelsen avviser rykter om fusjon","annet"),
 ("No new contracts were signed","annet")]


def evaluate(spec,folder):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    import shutil
    model,rev,base,license_id=spec
    card=json.load(urllib.request.urlopen("https://huggingface.co/api/models/"+base,timeout=20))
    license_name=card["cardData"]["license"]
    print("MODEL license",base,license_name)
    if license_name!=license_id:
        raise ValueError("Lisensen samsvarer ikke med modellen")
    for filename in ("tokenizer.json","onnx/model_quantized.onnx"):
        url=f"https://huggingface.co/{model}/resolve/{rev}/{filename}"
        with urllib.request.urlopen(url,timeout=90) as src, (folder/Path(filename).name).open("wb") as dest:
            shutil.copyfileobj(src,dest)
    tokenizer=Tokenizer.from_file(str(folder/"tokenizer.json"))
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id("<pad>") or 0)
    tokenizer.enable_truncation(max_length=128)
    path=folder/"model_quantized.onnx"
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=2
    start=time.monotonic()
    session=ort.InferenceSession(str(path),opts,providers=["CPUExecutionProvider"])
    texts=list(LABELS.values())+[s for s,_ in CASES]
    batch=tokenizer.encode_batch([("query: " if "e5-" in model else "")+s for s in texts])
    inputs={name:np.array([getattr(x,field) for x in batch],dtype=np.int64)
            for name,field in (("input_ids","ids"),("attention_mask","attention_mask"),("token_type_ids","type_ids"))}
    mask=inputs["attention_mask"][:,:,None]
    vectors=session.run(None,{k.name:inputs[k.name] for k in session.get_inputs()})[0]
    vectors=(vectors*mask).sum(1)/mask.sum(1)
    vectors/=np.linalg.norm(vectors,axis=1,keepdims=True)
    n=len(LABELS)
    matches=(vectors[n:] @ vectors[:n].T).argmax(1)
    wrong=[(i+1,list(LABELS)[x]) for i,x in enumerate(matches) if list(LABELS)[x]!=CASES[i][1]]
    print("MODEL",model,path.stat().st_size,round(time.monotonic()-start,2),len(CASES)-len(wrong),len(CASES),wrong)


if __name__=="__main__":
    missing=[]
    for spec in MODELS:
        with tempfile.TemporaryDirectory() as folder:
            try:
                evaluate(spec,Path(folder))
            except Exception as exc:
                missing.append(spec[0])
                print("MODEL",spec[0],type(exc).__name__,str(exc).split("?")[0][:150])
    if missing:
        raise SystemExit("Ufullstendig test av "+", ".join(missing))
