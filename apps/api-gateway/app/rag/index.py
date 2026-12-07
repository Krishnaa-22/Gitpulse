from __future__ import annotations

import hashlib
import math
import re
from app.core.config import get_settings
from app.rag.providers import EmbeddingProvider, LLMProvider


def collection_name(owner, repo):
    return "gitpulse_" + re.sub(r"[^a-zA-Z0-9_]", "_", f"{owner}_{repo}").lower()[:55]


def chunks(files: list[dict], owner: str, repo: str, branch: str):
    out = []
    for f in files:
        lines = (f.get("content") or "").splitlines()
        # A small overlap preserves context around function/class boundaries.
        for start in range(0, len(lines), 72):
            block = lines[start:start + 96]
            if not block:
                continue
            text = "\n".join(block)
            out.append({
                "text": text,
                "metadata": {
                    "repo": f"{owner}/{repo}", "branch": branch, "path": f["path"],
                    "language": f.get("language"), "start_line": start + 1,
                    "end_line": start + len(block),
                },
            })
    return out


def index_repository(owner, repo, branch, commit_sha, files):
    return _index_local(owner, repo, branch, commit_sha, files)


def _index_local(owner, repo, branch, commit_sha, files):
    from app.core.database import SessionLocal
    from app.core.models import RagChunkModel

    docs = chunks(files, owner, repo, branch)
    if not docs:
        return {"status": "ready", "backend": "local", "indexed": 0}

    db = SessionLocal()
    try:
        existing = db.query(RagChunkModel).filter_by(owner=owner, repo=repo, commit_sha=commit_sha).count()
        if existing:
            return {"status": "ready", "backend": "local", "indexed": 0, "already_indexed": True, "chunks": existing, "commit_sha": commit_sha}

        # Replace stale chunks for the same repository to keep local DB compact.
        db.query(RagChunkModel).filter_by(owner=owner, repo=repo).delete(synchronize_session=False)
        embedder = EmbeddingProvider()
        for i in range(0, len(docs), 32):
            batch = docs[i:i + 32]
            vectors = embedder.embed([x["text"] for x in batch])
            for d, v in zip(batch, vectors):
                m = d["metadata"]
                db.add(RagChunkModel(
                    owner=owner, repo=repo, branch=branch, commit_sha=commit_sha,
                    path=m["path"], language=m.get("language"), start_line=m["start_line"],
                    end_line=m["end_line"], text=d["text"], vector=v,
                ))
        db.commit()
        return {"status": "ready", "backend": "local", "indexed": len(docs), "commit_sha": commit_sha}
    finally:
        db.close()


def _index_qdrant(owner, repo, branch, commit_sha, files):
    try:
        from qdrant_client import QdrantClient
        from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
    except Exception as exc:
        raise RuntimeError("Qdrant backend selected but qdrant-client is not installed. Install requirements-infra.txt or use VECTOR_BACKEND=local.") from exc

    s = get_settings(); docs = chunks(files, owner, repo, branch)
    if not docs:
        return {"status": "ready", "backend": "qdrant", "indexed": 0}
    embed = EmbeddingProvider(); sample = embed.embed([docs[0]["text"]])[0]
    client = QdrantClient(url=s.qdrant_url, api_key=s.qdrant_api_key or None, timeout=10)
    name = collection_name(owner, repo)
    existing = [c.name for c in client.get_collections().collections]
    if name not in existing:
        client.create_collection(name, vectors_config=VectorParams(size=len(sample), distance=Distance.COSINE))
    else:
        try:
            found, _ = client.scroll(name, scroll_filter=Filter(must=[FieldCondition(key="commit_sha", match=MatchValue(value=commit_sha))]), limit=1, with_payload=False, with_vectors=False)
            if found:
                return {"status": "ready", "backend": "qdrant", "indexed": 0, "already_indexed": True, "commit_sha": commit_sha}
        except Exception:
            pass
    texts = [d["text"] for d in docs]; vectors = []
    for i in range(0, len(texts), 32):
        vectors.extend(embed.embed(texts[i:i + 32]))
    points = []
    for d, v in zip(docs, vectors):
        pid = int(hashlib.sha1(f"{commit_sha}:{d['metadata']['path']}:{d['metadata']['start_line']}".encode()).hexdigest()[:15], 16)
        points.append(PointStruct(id=pid, vector=v, payload={**d["metadata"], "commit_sha": commit_sha, "text": d["text"]}))
    client.upsert(name, points=points, wait=True)
    return {"status": "ready", "backend": "qdrant", "indexed": len(points), "collection": name}


def query_repository(owner, repo, question, top_k=6):
    hits = _query_local(owner, repo, question, top_k)

    if not hits:
        return {"answer": "No indexed repository context was found. Re-analyze the repository first.", "citations": [], "mode": "no-context"}

    context = []
    citations = []
    for h in hits:
        p = h["payload"]
        citations.append({
            "path": p.get("path"), "start_line": p.get("start_line"), "end_line": p.get("end_line"),
            "score": round(float(h["score"]), 3),
        })
        context.append(f"SOURCE {p.get('path')}:{p.get('start_line')}-{p.get('end_line')}\n{p.get('text', '')}")

    prompt = f"Question: {question}\n\nRepository context:\n\n" + "\n\n".join(context)
    answer = LLMProvider().chat(
        "You are GitPulse repository analyst. Answer only from supplied repository context. Be technical and concise. Cite sources inline as path:start-end. If context is insufficient, say so explicitly.",
        prompt,
    )
    return {"answer": answer, "citations": citations, "mode": "rag+llm", "vector_backend": "local"}


def _query_local(owner, repo, question, top_k):
    from app.core.database import SessionLocal
    from app.core.models import RagChunkModel

    qv = EmbeddingProvider().embed([question])[0]
    db = SessionLocal()
    try:
        rows = db.query(RagChunkModel).filter_by(owner=owner, repo=repo).all()
        scored = []
        for row in rows:
            v = row.vector or []
            score = sum(float(a) * float(b) for a, b in zip(qv, v))
            scored.append({"score": score, "payload": {
                "path": row.path, "start_line": row.start_line, "end_line": row.end_line,
                "language": row.language, "text": row.text, "branch": row.branch,
            }})
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]
    finally:
        db.close()


def _query_qdrant(owner, repo, question, top_k):
    try:
        from qdrant_client import QdrantClient
    except Exception as exc:
        raise RuntimeError("Qdrant backend selected but qdrant-client is not installed.") from exc
    s = get_settings(); vec = EmbeddingProvider().embed([question])[0]
    client = QdrantClient(url=s.qdrant_url, api_key=s.qdrant_api_key or None, timeout=10)
    name = collection_name(owner, repo)
    try:
        raw = client.search(name, query_vector=vec, limit=top_k, with_payload=True)
    except AttributeError:
        raw = client.query_points(name, query=vec, limit=top_k, with_payload=True).points
    return [{"score": float(h.score), "payload": h.payload or {}} for h in raw]
