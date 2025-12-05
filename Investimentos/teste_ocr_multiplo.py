#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script para testar extração OCR de múltiplos ativos
Análisa estrutura do XP1.jfif
"""

import sys
import os

# Adicionar o diretório ao path
sys.path.insert(0, os.path.dirname(__file__))

from importador_imagem import ImportadorImagem

def testar_ocr():
    """Testa OCR no arquivo XP1.jfif"""
    importador = ImportadorImagem()
    
    caminho = os.path.join(os.path.dirname(__file__), 'XP1.jfif')
    
    if not os.path.exists(caminho):
        print(f"Arquivo não encontrado: {caminho}")
        return
    
    print("=" * 70)
    print("TESTE DE OCR - EXTRAÇÃO DE MÚLTIPLOS ATIVOS")
    print("=" * 70)
    print(f"\nArquivo: {caminho}")
    print()
    
    try:
        # Obter texto OCR bruto
        print("PASSO 1: Texto OCR bruto")
        print("-" * 70)
        
        from PIL import Image
        import pytesseract
        
        imagem = Image.open(caminho)
        if imagem.mode in ('RGBA', 'LA', 'P'):
            imagem = imagem.convert('RGB')
        
        texto = pytesseract.image_to_string(imagem, lang='por+eng')
        print(texto)
        
        print("\n" + "=" * 70)
        print("PASSO 2: Resultado da importação atual")
        print("-" * 70)
        
        # Usar função atual
        resultado = importador.importar_carteira(caminho)
        
        for corretora, ativos in resultado.items():
            print(f"\nCorretora: {corretora}")
            for ativo in ativos:
                print(f"  - {ativo['ativo']}: R$ {ativo['valor_investido']:,.2f}")
        
        print("\n" + "=" * 70)
        print("ANÁLISE:")
        print("Total de ativos extraídos:", sum(len(v) for v in resultado.values()))
        print("Esperado: Visualize na imagem e conte os ativos presentes")
        
    except Exception as e:
        print(f"Erro: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    testar_ocr()
