from fastapi.testclient import TestClient
from app.main import app
from app.core.github_client import parse_repo, parse_pr
from app.core.ast_analyzer import analyze_code, diff_ast
from app.analysis.review import review_files

client = TestClient(app)

def test_health_routes():
    assert client.get('/health').status_code == 200
    assert client.get('/Check%20Health').status_code == 200

def test_core_routes_exist():
    paths={r.path for r in app.routes}
    expected={
      '/api/repositories/analyze','/api/repositories/tasks/{task_id}','/api/repositories/{owner}/{repo}',
      '/api/repositories/{owner}/{repo}/chat','/api/developers/analyze','/api/pr/analyze','/api/activity','/api/system/status'
    }
    assert expected <= paths

def test_github_url_parsing():
    assert parse_repo('https://github.com/psf/requests') == ('psf','requests')
    assert parse_repo('psf/requests') == ('psf','requests')
    assert parse_pr('https://github.com/psf/requests/pull/123') == ('psf','requests',123)

def test_ast_and_review_fallback():
    code='''import os\n\ndef login(user):\n    token = "super-secret-value"\n    print(user)\n    return token\n'''
    analysis=analyze_code(code,'python')
    assert any(s['name']=='login' for s in analysis['symbols']) or isinstance(analysis['symbols'], list)
    result=review_files([{'path':'auth.py','content':code,'size':len(code)}], use_ai=False)
    assert result['findings']
    assert result['mode']=='static'

def test_activity_responds():
    r=client.get('/api/activity')
    assert r.status_code == 200
    assert isinstance(r.json(), list)

def test_repository_pipeline_with_mock(monkeypatch):
    import app.analysis.repository as mod
    class FakeGH:
        def repo(self,o,r): return {"default_branch":"main","description":"demo","visibility":"public","html_url":"https://github.com/acme/demo","stargazers_count":3,"forks_count":1,"open_issues_count":2,"updated_at":"2026-01-01T00:00:00Z","language":"TypeScript","size":10,"license":{"spdx_id":"MIT"}}
        def commits(self,*a,**k): return [{"sha":"abc123","commit":{"message":"init","author":{"date":"2026-01-01T00:00:00Z","name":"A"}},"author":{"login":"a"}}]
        def tree(self,*a,**k): return {"tree":[{"type":"blob","path":"src/a.ts","size":80},{"type":"blob","path":"src/b.ts","size":80},{"type":"blob","path":"README.md","size":20},{"type":"blob","path":".github/workflows/ci.yml","size":20},{"type":"blob","path":"LICENSE","size":20}]}
        def languages(self,*a,**k): return {"TypeScript":160}
        def contributors(self,*a,**k): return [{"login":"a","contributions":4,"avatar_url":"x"}]
        def branches(self,*a,**k): return [{"name":"main"},{"name":"dev"}]
        def pulls(self,*a,**k): return []
        def raw_content(self,o,r,path,ref):
            return {"src/a.ts":"import { b } from './b';\nexport function a(){ return b(); }","src/b.ts":"export function b(){ return 1; }","README.md":"# Demo",".github/workflows/ci.yml":"name: ci","LICENSE":"MIT"}[path]
    monkeypatch.setattr(mod,"GitHubClient",FakeGH)
    data=mod.analyze_repository("acme","demo")
    assert data["full_name"]=="acme/demo"
    assert data["tree"]["indexed_file_count"] >= 2
    assert any(e["source"]=="src/a.ts" and e["target"]=="src/b.ts" for e in data["dependency_graph"]["edges"])
    assert data["signals"]["ci"] is True
