#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Debug na extração real"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from importador_imagem import ImportadorImagem
from PIL import Image
import pytesseract

caminho = r'c:\Jr\Investimentos\XP1.jfif'

# Obter texto do OCR
imagem = Image.open(caminho)
if imagem.mode in ('RGBA', 'LA', 'P'):
    imagem = imagem.convert('RGB')

texto = pytesseract.image_to_string(imagem, lang='por+eng')

# Debugar cada linha
import re

linhas = texto.split('\n')

pattern_ticker = re.compile(r'^([A-Z]{2,6})\s*[)QA\-\s]*$')
pattern_posicao = re.compile(r'Posi[çcg]?[ãao]*\s+USS\s+([\d.,]+)', re.IGNORECASE)

print("=" * 70)
print("LINHAS COM POTENCIAL DE PADRÃO:")
print("=" * 70)

for i, linha in enumerate(linhas):
    linha_strip = linha.strip()
    
    # Test ticker
    if pattern_ticker.match(linha_strip):
        print(f"[{i:2d}] TICKER: repr={repr(linha_strip)} | str='{linha_strip}'")
        print(f"         Match: {pattern_ticker.match(linha_strip).group(1)}")
    
    # Test posição
    if pattern_posicao.search(linha_strip):
        print(f"[{i:2d}] POSIÇÃO: repr={repr(linha_strip)} | str='{linha_strip}'")
        m = pattern_posicao.search(linha_strip)
        print(f"         Match: {m.group(1)}")
