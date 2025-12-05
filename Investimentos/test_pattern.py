#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Script de debug para padrões de regex"""

import re

# Texto do OCR
texto = r"""+ A 66% 21:36

< Detalhe do Produto © =)

LLY )

Lilly(Eli) & Co
Posigao USS 19,76
Rendimentos ($) v USS 0,9
Rentabilidade (%) v 0,95%
Quantidade 0,01863 unid.
Prego Médio USS 1.070,85
Valor Aplicado USS 19,95
Prego Atual USS 1.060,51

LMT Q
aA Lockheed Martin Corp.
Posigao USS 57,58
Rendimentos ($) v USS 1,42
Rentabilidade (%) Y 2,41%
Quantidade 0,12495 unid.
Prego Médio USS 472,19
Valor Aplicado USS 59,00
Prego Atual USS 460,85"""

linhas = texto.split('\n')

pattern_ticker = re.compile(r'^([A-Z]{2,6})\s*[)QA\-\s]*$')
pattern_posicao = re.compile(r'Posi[çcg]?[ãao]*\s+USS\s+([\d.,]+)', re.IGNORECASE)

print("=" * 70)
print("DEBUG: Procurando padrões")
print("=" * 70)

ticker_atual = None
posicao_valor = None
ativos = []

for i, linha in enumerate(linhas):
    linha_strip = linha.strip()
    
    # Teste ticker
    match_ticker = pattern_ticker.match(linha_strip)
    if match_ticker:
        print(f"[{i}] TICKER: '{linha_strip}' -> {match_ticker.group(1)}")
        if ticker_atual and posicao_valor:
            print(f"    SALVAR: {ticker_atual} = {posicao_valor}")
            ativos.append((ticker_atual, posicao_valor))
        ticker_atual = match_ticker.group(1)
        posicao_valor = None
    
    # Teste posição
    match_posicao = pattern_posicao.search(linha_strip)
    if match_posicao:
        valor_str = match_posicao.group(1)
        valor_float = float(valor_str.replace('.', '').replace(',', '.'))
        print(f"[{i}] POSIÇÃO: '{linha_strip}' -> {valor_float}")
        posicao_valor = valor_float

print()
print(f"Último ticker a salvar: {ticker_atual} = {posicao_valor}")
if ticker_atual and posicao_valor:
    ativos.append((ticker_atual, posicao_valor))

print()
print("ATIVOS EXTRAÍDOS:")
for ativo, valor in ativos:
    print(f"  - {ativo}: US$ {valor:.2f}")
