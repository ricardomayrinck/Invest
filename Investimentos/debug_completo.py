#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Debug completo da extração"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from importador_imagem import ImportadorImagem

importador = ImportadorImagem()
caminho = r'c:\Jr\Investimentos\XP1.jfif'

try:
    resultado = importador.importar_carteira(caminho)
    
    print("RESULTADO:")
    for corretora, ativos in resultado.items():
        print(f"\n{corretora}:")
        for ativo in ativos:
            print(f"  - {ativo['ativo']}: {ativo['valor_investido']}")
            
except Exception as e:
    print(f"ERRO: {e}")
    
    # Debugar manualmente
    from PIL import Image
    import pytesseract
    import re
    
    imagem = Image.open(caminho)
    if imagem.mode in ('RGBA', 'LA', 'P'):
        imagem = imagem.convert('RGB')
    
    texto = pytesseract.image_to_string(imagem, lang='por+eng')
    linhas = texto.split('\n')
    
    pattern_ticker = re.compile(r'^([A-Z]{2,6})\s*[)QA\-\s]*$')
    pattern_posicao = re.compile(r'Posi[çcg]?[ãao]*\s+USS\s+([\d.,]+)', re.IGNORECASE)
    
    ticker_atual = None
    posicao_valor = None
    ativos_encontrados = []
    
    for i, linha in enumerate(linhas):
        linha_strip = linha.strip()
        
        if not linha_strip:
            continue
        
        # Detectar ticker
        match_ticker = pattern_ticker.match(linha_strip)
        if match_ticker:
            # Salvar anterior
            if ticker_atual and posicao_valor and posicao_valor > 0:
                print(f"Salvando: {ticker_atual} = {posicao_valor}")
                ativos_encontrados.append((ticker_atual, posicao_valor))
            
            ticker_atual = match_ticker.group(1)
            posicao_valor = None
            print(f"Novo ticker: {ticker_atual}")
            continue
        
        # Detectar posição
        match_posicao = pattern_posicao.search(linha_strip)
        if match_posicao and ticker_atual:
            try:
                valor_str = match_posicao.group(1)
                valor_float = float(valor_str.replace('.', '').replace(',', '.'))
                posicao_valor = valor_float
                print(f"  Posição de {ticker_atual}: {valor_float}")
            except:
                pass
    
    # Salvar último
    if ticker_atual and posicao_valor and posicao_valor > 0:
        print(f"Salvando último: {ticker_atual} = {posicao_valor}")
        ativos_encontrados.append((ticker_atual, posicao_valor))
    
    print()
    print(f"Total encontrado: {len(ativos_encontrados)}")
    for ativo, valor in ativos_encontrados:
        print(f"  {ativo}: US$ {valor:.2f}")
