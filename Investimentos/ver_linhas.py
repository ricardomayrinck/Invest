#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Ver todas as linhas do OCR"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from PIL import Image
import pytesseract

caminho = r'c:\Jr\Investimentos\XP1.jfif'

imagem = Image.open(caminho)
if imagem.mode in ('RGBA', 'LA', 'P'):
    imagem = imagem.convert('RGB')

texto = pytesseract.image_to_string(imagem, lang='por+eng')
linhas = texto.split('\n')

print(f"Total de linhas: {len(linhas)}\n")

for i, linha in enumerate(linhas):
    print(f"[{i:2d}] {repr(linha)}")
