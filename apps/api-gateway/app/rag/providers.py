from __future__ import annotations
import requests
from app.core.config import get_settings

class ProviderSetupError(RuntimeError): pass

class EmbeddingProvider:
    def __init__(self): self.s=get_settings(); self._model=None
    def embed(self,texts:list[str])->list[list[float]]:
        if self.s.embedding_provider=="local_hashing":
            try:
                from sklearn.feature_extraction.text import HashingVectorizer
                # Feature hashing is a genuine stateless text-vectorization technique.
                model=HashingVectorizer(n_features=768,alternate_sign=False,norm="l2",ngram_range=(1,2),token_pattern=r"(?u)\b[\w./:-]{2,}\b")
                return model.transform(texts).toarray().astype("float32").tolist()
            except Exception as e: raise ProviderSetupError(f"Local hashing embeddings unavailable: {e}") from e
        if self.s.embedding_provider=="openai":
            if not self.s.openai_api_key: raise ProviderSetupError("OPENAI_API_KEY is required for OpenAI embeddings.")
            r=requests.post("https://api.openai.com/v1/embeddings",headers={"Authorization":f"Bearer {self.s.openai_api_key}","Content-Type":"application/json"},json={"model":self.s.embedding_model or "text-embedding-3-small","input":texts},timeout=60); r.raise_for_status(); return [x["embedding"] for x in r.json()["data"]]
        if self.s.embedding_provider=="sentence_transformers":
            try:
                if self._model is None:
                    from sentence_transformers import SentenceTransformer
                    self._model=SentenceTransformer(self.s.embedding_model)
                return self._model.encode(texts,normalize_embeddings=True).tolist()
            except Exception as e: raise ProviderSetupError(f"Local embedding model unavailable: {e}") from e
        raise ProviderSetupError(f"Unsupported EMBEDDING_PROVIDER={self.s.embedding_provider}")

class LLMProvider:
    def __init__(self): self.s=get_settings()
    def _config(self):
        p=(self.s.llm_provider or "").lower()
        if p=="openai": return "https://api.openai.com/v1/chat/completions",self.s.openai_api_key,self.s.llm_model or "gpt-4o-mini"
        if p=="groq": return "https://api.groq.com/openai/v1/chat/completions",self.s.groq_api_key,self.s.llm_model or "llama-3.3-70b-versatile"
        if p=="openrouter": return "https://openrouter.ai/api/v1/chat/completions",self.s.openrouter_api_key,self.s.llm_model or "deepseek/deepseek-chat"
        if p=="deepseek": return "https://api.deepseek.com/chat/completions",self.s.deepseek_api_key,self.s.llm_model or "deepseek-chat"
        if p=="ollama": return self.s.ollama_base_url.rstrip('/')+"/api/chat", "local", self.s.llm_model or "llama3.1"
        raise ProviderSetupError("Configure LLM_PROVIDER and its API key (or Ollama) in .env before using AI answers.")
    def chat(self,system:str,user:str)->str:
        url,key,model=self._config(); p=(self.s.llm_provider or "").lower()
        if p!="ollama" and not key: raise ProviderSetupError(f"API key missing for {p}.")
        if p=="ollama":
            r=requests.post(url,json={"model":model,"stream":False,"messages":[{"role":"system","content":system},{"role":"user","content":user}]},timeout=120); r.raise_for_status(); return r.json()["message"]["content"]
        r=requests.post(url,headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},json={"model":model,"temperature":0.1,"messages":[{"role":"system","content":system},{"role":"user","content":user}]},timeout=120); r.raise_for_status(); return r.json()["choices"][0]["message"]["content"]
