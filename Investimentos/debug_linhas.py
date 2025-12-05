#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Script de debug para ver as linhas exatas"""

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

print("LINHAS:")
for i, linha in enumerate(linhas):
    print(f"[{i:2d}] repr: {repr(linha)}")
    print(f"     str:  '{linha.strip()}'")
    if 'osigao' in linha.lower() or 'posi' in linha.lower():
        print(f"     ^ CONTÉM POSIÇÃO")
        # Testar padrão
        pattern = re.compile(r'Posi[çc]?ao\s+USS\s+([\d.,]+)', re.IGNORECASE)
        match = pattern.search(linha.strip())
        if match:
            print(f"     MATCH: {match.group(1)}")
        else:
            print(f"     SEM MATCH")
    print()
