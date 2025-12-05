#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Debug do texto extraído após conversão JIFF->JPG"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from importador_imagem import ImportadorImagem
from PIL import Image
import pytesseract
import tempfile

caminho_jfif = r'c:\Jr\Investimentos\XP1.jfif'

# Simular o que importador faz
importador = ImportadorImagem()
caminho_jpg, temp_arquivo = importador._converter_jiff_para_jpg(caminho_jfif)

print(f"Arquivo JPG temporário: {caminho_jpg}")

# Extrair texto do JPG
imagem = Image.open(caminho_jpg)
texto = pytesseract.image_to_string(imagem, lang='por+eng')

# Ver linhas
linhas = texto.split('\n')
print(f"\nTotal de linhas: {len(linhas)}\n")

for i, linha in enumerate(linhas):
    print(f"[{i:2d}] {repr(linha)}")

# Limpar temp
try:
    os.remove(temp_arquivo)
except:
    pass
