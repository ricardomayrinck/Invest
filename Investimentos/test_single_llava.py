#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test LLaVA on single image"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from importador_visao_ia import ImportadorVisaoIA

caminho = "C:/Jr/Investimentos/XP1.jfif"

print(f"Testando com Visão IA: {Path(caminho).name}")
print("="*70)

try:
    importador = ImportadorVisaoIA()
    
    print("Enviando imagem para LLaVA...")
    resultado = importador.importar_carteira(caminho)
    
    total = sum(len(v) for v in resultado.values())
    print(f"✅ OK - {total} ativo(s) encontrado(s)\n")
    
    for corretora, investimentos in resultado.items():
        print(f"{corretora}:")
        for inv in investimentos:
            print(f"  - {inv['ativo']}: {inv['valor_investido']:.2f} {inv['moeda']}")

except Exception as e:
    print(f"❌ ERRO: {e}")
    import traceback
    traceback.print_exc()
