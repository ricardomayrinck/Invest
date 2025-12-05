#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sys
sys.path.insert(0, "C:/Jr/Investimentos")

from importador_imagem import ImportadorImagem
from pathlib import Path

importador = ImportadorImagem()

# Test XP1 (simpler case)
print("Testing XP1.jfif...")
try:
    resultado = importador.importar_carteira("C:/Jr/Investimentos/XP1.jfif")
    total = sum(len(v) for v in resultado.values())
    print(f"OK - {total} ativo(s) encontrado(s)")
    for corretora, ativos in resultado.items():
        print(f"\n  {corretora}:")
        for ativo in ativos:
            print(f"    - {ativo['ativo']}: {ativo['valor_investido']:.2f} ({ativo['moeda']})")
except Exception as e:
    print(f"ERRO: {e}")
    import traceback
    traceback.print_exc()
