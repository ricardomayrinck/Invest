#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Testar padrão"""

import re

linha = 'Posigao USS 19,76'

pattern = re.compile(r'Posi[çcg]?[ãao]*\s+USS\s+([\d.,]+)', re.IGNORECASE)

match = pattern.search(linha)
if match:
    print(f"Match: {match.group(1)}")
else:
    print("Sem match")
    
# Teste com diferentes variações
testes = [
    'Posigao USS 19,76',
    'Posição USS 19,76',
    'Posicao USS 19,76',
    'Posi USS 19,76',
    'Posi gao USS 19,76',
]

print("\nTestando padrão:")
for teste in testes:
    match = pattern.search(teste)
    print(f"  '{teste}' -> {bool(match)} (match={match.group(1) if match else 'None'})")
