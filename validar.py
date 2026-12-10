#!/usr/bin/env python3
"""Valida o banco de questões em questoes/.

Confere: JSON válido, campos obrigatórios preenchidos, 5 alternativas (A-E),
'correta' existente, ids únicos, bloco válido, texto_base_id existente,
ausência de travessão e distribuição das letras corretas por ficha.
Uso: python3 validar.py   (sai com código 1 se houver erro)
"""
import json, sys, glob, os
from collections import Counter

RAIZ = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(RAIZ, "questoes")
BLOCOS = {"Legislação e Ética", "Específicos", "Português", "Informática", "Gestão Pública"}
CARGOS = {"comum", "301", "412"}
CAMPOS = ["id", "ficha", "bloco", "assunto", "tags", "dificuldade", "texto_base_id",
          "enunciado", "alternativas", "correta", "explicacao", "artigo", "cargo"]
LETRAS = ["A", "B", "C", "D", "E"]
TRAVESSOES = ["—", "–"]  # travessão e meia-risca

erros, avisos = [], []


def carregar(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001
        erros.append(f"{os.path.basename(caminho)}: JSON inválido ({e})")
        return None


def tem_travessao(valor):
    if isinstance(valor, str):
        return any(t in valor for t in TRAVESSOES)
    if isinstance(valor, dict):
        return any(tem_travessao(v) for v in valor.values())
    if isinstance(valor, list):
        return any(tem_travessao(v) for v in valor)
    return False


textos = carregar(os.path.join(PASTA, "textos.json")) or []
ids_textos = set()
for t in textos:
    for c in ("id", "titulo", "fonte", "texto"):
        if not t.get(c):
            erros.append(f"textos.json: texto {t.get('id')} sem '{c}'")
    if t.get("id") in ids_textos:
        erros.append(f"textos.json: id repetido {t.get('id')}")
    ids_textos.add(t.get("id"))
    if tem_travessao(t.get("titulo")):
        erros.append(f"textos.json: travessão no título de {t.get('id')}")

ids = set()
por_ficha = {}
total = 0
for caminho in sorted(glob.glob(os.path.join(PASTA, "ficha-*.json"))):
    nome = os.path.basename(caminho)
    dados = carregar(caminho)
    if dados is None:
        continue
    if not isinstance(dados, list):
        erros.append(f"{nome}: o arquivo deve ser uma lista de questões")
        continue
    ficha_arquivo = nome[len("ficha-"):-len(".json")]
    cont = Counter()
    for i, q in enumerate(dados):
        ref = f"{nome}[{i}] {q.get('id', '?')}"
        for c in CAMPOS:
            if c not in q:
                erros.append(f"{ref}: falta o campo '{c}'")
            elif c != "texto_base_id" and (q[c] is None or q[c] == "" or q[c] == [] or q[c] == {}):
                erros.append(f"{ref}: campo '{c}' vazio")
        if q.get("id") in ids:
            erros.append(f"{ref}: id repetido")
        ids.add(q.get("id"))
        if q.get("ficha") != ficha_arquivo:
            erros.append(f"{ref}: ficha '{q.get('ficha')}' diferente do arquivo ({ficha_arquivo})")
        if q.get("id") and not str(q["id"]).startswith(ficha_arquivo + "-"):
            erros.append(f"{ref}: id deve começar com '{ficha_arquivo}-'")
        if q.get("bloco") not in BLOCOS:
            erros.append(f"{ref}: bloco inválido '{q.get('bloco')}'")
        if q.get("cargo") not in CARGOS:
            erros.append(f"{ref}: cargo inválido '{q.get('cargo')}' (use comum, 301 ou 412)")
        elif (q.get("bloco") == "Específicos") != (q.get("cargo") != "comum"):
            erros.append(f"{ref}: Específicos precisa de cargo 301/412; os outros blocos são 'comum'")
        if q.get("dificuldade") not in (1, 2, 3):
            erros.append(f"{ref}: dificuldade deve ser 1, 2 ou 3")
        if not isinstance(q.get("tags"), list):
            erros.append(f"{ref}: tags deve ser lista")
        alt = q.get("alternativas") or {}
        if sorted(alt.keys()) != LETRAS:
            erros.append(f"{ref}: precisa de exatamente 5 alternativas A-E (tem {sorted(alt.keys())})")
        if any(not str(v).strip() for v in alt.values()):
            erros.append(f"{ref}: alternativa vazia")
        if len(set(str(v).strip().lower() for v in alt.values())) < len(alt):
            erros.append(f"{ref}: alternativas repetidas")
        if q.get("correta") not in alt:
            erros.append(f"{ref}: correta '{q.get('correta')}' não existe nas alternativas")
        else:
            cont[q["correta"]] += 1
        tb = q.get("texto_base_id")
        if tb is not None and tb not in ids_textos:
            erros.append(f"{ref}: texto_base_id '{tb}' não existe em textos.json")
        if tem_travessao(q):
            erros.append(f"{ref}: contém travessão (use hífen)")
        total += 1
    por_ficha[ficha_arquivo] = (len(dados), cont)

print(f"Questões: {total} em {len(por_ficha)} fichas | textos-base: {len(textos)}")
print("Distribuição das corretas por ficha:")
geral = Counter()
for f, (n, cont) in por_ficha.items():
    geral.update(cont)
    linha = "  ".join(f"{l}:{cont[l]}" for l in LETRAS)
    ideal = n / 5
    desvio = max(abs(cont[l] - ideal) for l in LETRAS) if n else 0
    flag = ""
    if n >= 10 and desvio > max(2, ideal * 0.5):
        flag = "  <- desequilibrada"
        erros.append(f"ficha {f}: distribuição das corretas desequilibrada ({linha})")
    print(f"  ficha {f:>3} ({n:>3} q): {linha}{flag}")
print("  geral          : " + "  ".join(f"{l}:{geral[l]}" for l in LETRAS))

flash = os.path.join(PASTA, "flashcards.json")
if os.path.exists(flash):
    cards = carregar(flash) or []
    fids = set()
    for c in cards:
        for k in ("id", "ficha", "frente", "verso"):
            if not c.get(k):
                erros.append(f"flashcards.json: card {c.get('id')} sem '{k}'")
        if c.get("id") in fids:
            erros.append(f"flashcards.json: id repetido {c.get('id')}")
        fids.add(c.get("id"))
        if tem_travessao(c):
            erros.append(f"flashcards.json: travessão no card {c.get('id')}")
    print(f"Flashcards: {len(cards)}")

for a in avisos:
    print("AVISO:", a)
if erros:
    print(f"\n{len(erros)} ERRO(S):")
    for e in erros:
        print("  -", e)
    sys.exit(1)
print("\nOK: nenhum erro encontrado.")
