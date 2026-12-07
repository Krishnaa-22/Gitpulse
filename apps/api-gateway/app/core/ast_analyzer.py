from __future__ import annotations
import re
from pathlib import Path

EXTENSION_TO_LANGUAGE={".py":"python",".js":"javascript",".jsx":"javascript",".ts":"typescript",".tsx":"typescript",".java":"java",".c":"c",".h":"c",".cpp":"cpp",".cc":"cpp",".hpp":"cpp",".go":"go"}
DEF_NODE_TYPES={"python":{"function_definition","class_definition"},"javascript":{"function_declaration","class_declaration","method_definition"},"typescript":{"function_declaration","class_declaration","method_definition"},"java":{"method_declaration","class_declaration"},"c":{"function_definition"},"cpp":{"function_definition","class_specifier"},"go":{"function_declaration","method_declaration","type_declaration"}}

def detect_language(file_path: str): return EXTENSION_TO_LANGUAGE.get(Path(file_path).suffix.lower())

def _parser(language: str):
    try:
        from tree_sitter_languages import get_parser
        return get_parser(language)
    except Exception:
        return None

def analyze_code(code: str, language: str | None) -> dict:
    if not language: return {"symbols":[],"imports":[]}
    imports=[]
    patterns={
      "python":r"^(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))",
      "javascript":r"(?:from\s+['\"]([^'\"]+)['\"]|require\(['\"]([^'\"]+)['\"]\))",
      "typescript":r"(?:from\s+['\"]([^'\"]+)['\"]|require\(['\"]([^'\"]+)['\"]\))",
      "java":r"^import\s+([\w.]+)","go":r"^[\t ]*[\"`]([^\"`]+)[\"`]"
    }
    pat=patterns.get(language)
    if pat:
        for m in re.finditer(pat, code, re.M): imports.append(next((g for g in m.groups() if g), ""))
    parser=_parser(language)
    symbols=[]
    if parser:
        try:
            b=code.encode(); tree=parser.parse(b); stack=[tree.root_node]; defs=DEF_NODE_TYPES.get(language,set())
            while stack:
                n=stack.pop(); stack.extend(reversed(n.children))
                if n.type in defs:
                    nn=n.child_by_field_name("name")
                    name=b[nn.start_byte:nn.end_byte].decode(errors="replace") if nn else n.type
                    symbols.append({"name":name,"type":n.type,"start_line":n.start_point[0]+1,"end_line":n.end_point[0]+1})
        except Exception: pass
    return {"symbols":symbols,"imports":imports}

def diff_ast(old_code: str, new_code: str, language: str="python") -> dict:
    old=analyze_code(old_code,language)["symbols"]; new=analyze_code(new_code,language)["symbols"]
    om={x["name"]:x for x in old}; nm={x["name"]:x for x in new}
    added=[v for k,v in nm.items() if k not in om]; removed=[v for k,v in om.items() if k not in nm]
    modified=[]
    if not _parser(language):
        return {"added":added,"removed":removed,"modified":modified}
    # Tree-Sitter symbol-level diff is intentionally conservative here.
    for k in nm.keys() & om.keys():
        if nm[k].get("start_line") != om[k].get("start_line") or new_code != old_code:
            modified.append(nm[k])
    return {"added":added,"removed":removed,"modified":modified}
