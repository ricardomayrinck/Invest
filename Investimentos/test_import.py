#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Teste de importação"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

print("Teste 1: Importar classe")
try:
    from importador_imagem import ImportadorImagem
    print("  OK")
except Exception as e:
    print(f"  ERRO: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("Teste 2: Criar instância")
try:
    importador = ImportadorImagem()
    print("  OK")
except Exception as e:
    print(f"  ERRO: {e}")
    sys.exit(1)

print("Teste 3: Verificar método _processar_texto_ocr")
if hasattr(importador, '_processar_texto_ocr'):
    print("  OK - método existe")
else:
    print("  ERRO - método não existe")
    sys.exit(1)

print("Teste 4: Chamar importar_carteira")
try:
    resultado = importador.importar_carteira(r'c:\Jr\Investimentos\XP1.jfif')
    print(f"  OK - {sum(len(v) for v in resultado.values())} ativos encontrados")
    for corretora, ativos in resultado.items():
        print(f"    {corretora}:")
        for ativo in ativos:
            print(f"      - {ativo['ativo']}: {ativo['valor_investido']}")
except Exception as e:
    print(f"  ERRO: {e}")
    import traceback
    traceback.print_exc()
