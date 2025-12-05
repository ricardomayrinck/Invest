#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Debug XP1 to see why LMT is getting wrong value"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from importador_imagem import ImportadorImagem

jfif_path = "C:/Jr/Investimentos/XP1.jfif"

importador = ImportadorImagem()
temp_jpg, _ = importador._converter_jiff_para_jpg(jfif_path)

imagem = importador.Image.open(temp_jpg)
texto = importador.pytesseract.image_to_string(imagem, lang='por+eng')

linhas = texto.split('\n')

pattern_ticker = re.compile(r'^([A-Z]{2,6})$')
pattern_valor = re.compile(r'(?:USS|US\$|R\$)\s+([\d.,]+)', re.IGNORECASE)

print("="*70)
print("TICKERS ENCONTRADOS:")
print("="*70)
tickers = []
for i, linha in enumerate(linhas):
    if pattern_ticker.match(linha.strip()):
        tickers.append((i, linha.strip()))
        print(f"Line {i:2d}: '{linha.strip()}'")

print("\n" + "="*70)
print("VALORES ENCONTRADOS (com normalização):")
print("="*70)
valores = []
for i, linha in enumerate(linhas):
    match = pattern_valor.search(linha)
    if match:
        valor_str = match.group(1)
        try:
            if ',' in valor_str and '.' in valor_str:
                valor_float = float(valor_str.replace('.', '').replace(',', '.'))
            else:
                valor_float = float(valor_str.replace(',', '.'))
            
            if 10 <= valor_float <= 5000:
                valores.append((i, valor_float))
                print(f"Line {i:2d}: {valor_str:12s} → {valor_float:8.2f}")
        except Exception as e:
            print(f"Line {i:2d}: {valor_str:12s} → ERRO: {e}")

print("\n" + "="*70)
print("ASSOCIAÇÃO:")
print("="*70)

valores_usados = set()
for linha_ticker, ticker in tickers:
    print(f"\nTicker '{ticker}' at line {linha_ticker}")
    
    # Encontrar valores APÓS este ticker
    valores_apos = [(idx, (l, v)) for idx, (l, v) in enumerate(valores) if l > linha_ticker]
    print(f"  Valores após linha {linha_ticker}: {len(valores_apos)}")
    
    for idx, (l, v) in valores_apos:
        distancia = l - linha_ticker
        status = " (USED)" if idx in valores_usados else ""
        print(f"    Line {l:2d}: {v:8.2f} (distância: {distancia}){status}")
    
    # Escolher mais próximo
    valor_mais_proximo = None
    idx_valor_escolhido = None
    distancia_minima = float('inf')
    
    for idx, (l, v) in valores_apos:
        if idx not in valores_usados:
            distancia = l - linha_ticker
            if distancia < distancia_minima:
                distancia_minima = distancia
                valor_mais_proximo = v
                idx_valor_escolhido = idx
    
    if valor_mais_proximo:
        valores_usados.add(idx_valor_escolhido)
        print(f"  ✓ Escolhido: {valor_mais_proximo:.2f} (distância: {distancia_minima})")
    else:
        print(f"  ✗ Nenhum valor válido encontrado")

# Cleanup
import os
if os.path.exists(temp_jpg):
    os.remove(temp_jpg)
