#!/usr/bin/env python3
"""Gera index.html embutindo o banco de questões (questoes/*.json) no app.html.

Uso: python3 build.py
Depois é só abrir index.html no navegador, sem servidor.
"""
import json, glob, os, re

RAIZ = os.path.dirname(os.path.abspath(__file__))
Q = os.path.join(RAIZ, "questoes")


def ler(caminho, padrao):
    if not os.path.exists(caminho):
        return padrao
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def chave_ficha(caminho):
    nome = os.path.basename(caminho)[len("ficha-"):-len(".json")]
    m = re.match(r"(\d+)(.*)", nome)
    return (int(m.group(1)), m.group(2)) if m else (999, nome)


questoes = []
for caminho in sorted(glob.glob(os.path.join(Q, "ficha-*.json")), key=chave_ficha):
    questoes.extend(ler(caminho, []))

banco = {
    "questoes": questoes,
    "textos": ler(os.path.join(Q, "textos.json"), []),
    "flashcards": ler(os.path.join(Q, "flashcards.json"), []),
}
# "<" vira < para o JSON nunca fechar a tag <script> por engano
dados = json.dumps(banco, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

with open(os.path.join(RAIZ, "app.html"), encoding="utf-8") as f:
    modelo = f.read()
if "__BANCO__" not in modelo:
    raise SystemExit("app.html sem o marcador __BANCO__")
saida = modelo.replace("__BANCO__", dados, 1)
with open(os.path.join(RAIZ, "index.html"), "w", encoding="utf-8") as f:
    f.write(saida)
print(f"index.html gerado: {len(questoes)} questões, {len(banco['textos'])} textos, "
      f"{len(banco['flashcards'])} flashcards, {len(saida) // 1024} KB")
