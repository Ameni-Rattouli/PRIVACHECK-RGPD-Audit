"""Résumé de documents : LLM facultatif, repli extractif transparent."""
import os, re, requests
def summarize_text(text, style="structured"):
    text=re.sub(r"\s+"," ",(text or "")).strip()
    if len(text)<40: raise ValueError("Le document est trop court pour être résumé.")
    key=os.getenv("LLM_API_KEY","").strip(); model=os.getenv("LLM_MODEL","").strip()
    base=os.getenv("LLM_BASE_URL","https://api.openai.com/v1").rstrip("/")
    if key and model:
        # Hierarchical summarization for long input.
        chunks=[text[i:i+10000] for i in range(0,len(text),9000)]
        try:
            partial=[]
            for chunk in chunks:
                r=requests.post(base+"/chat/completions",
                    headers={"Authorization":f"Bearer {key}"},
                    json={"model":model,"temperature":0.1,"messages":[
                        {"role":"system","content":"Tu résumes des documents de confidentialité/RGPD. N'ajoute aucun fait absent du texte. Signale les incertitudes."},
                        {"role":"user","content":("Fais un résumé structuré en français avec : objet, données, finalités, base légale, destinataires, conservation, droits et points à vérifier. Si un élément manque, écris « non précisé dans l'extrait ».\\n\\n" if style=="structured" else "Résume fidèlement le texte en français.\\n\\n")+chunk}]},timeout=75)
                r.raise_for_status(); partial.append(r.json()["choices"][0]["message"]["content"].strip())
            if len(partial)==1: return {"summary":partial[0],"mode":"LLM","chunks":1}
            r=requests.post(base+"/chat/completions",headers={"Authorization":f"Bearer {key}"},
                json={"model":model,"temperature":0.1,"messages":[
                    {"role":"system","content":"Fusionne ces résumés en une synthèse cohérente, sans ajouter d'informations."},
                    {"role":"user","content":"\\n\\n".join(partial)}]},timeout=75)
            r.raise_for_status()
            return {"summary":r.json()["choices"][0]["message"]["content"].strip(),"mode":"LLM hiérarchique","chunks":len(partial)}
        except Exception: pass
    sentences=re.split(r"(?<=[.!?])\s+",text)
    selected=sentences[:min(8,len(sentences))]
    return {"summary":"Résumé extractif (sans LLM) :\\n"+"\\n".join("• "+s for s in selected),
            "mode":"extractif","chunks":max(1,(len(text)+8999)//9000)}
