#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test OCR extraction on all available .jfif files"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from importador_imagem import ImportadorImagem

def testar_arquivo(caminho):
    """Test importing a single image file"""
    print(f"\n{'='*60}")
    print(f"Testando: {Path(caminho).name}")
    print('='*60)
    
    try:
        importador = ImportadorImagem()
        resultado = importador.importar_carteira(caminho)
        
        total = sum(len(v) for v in resultado.values())
        print(f"✅ OK - {total} ativo(s) encontrado(s)")
        
        for corretora, investimentos in resultado.items():
            print(f"\n   {corretora}:")
            for inv in investimentos:
                print(f"      - {inv['ativo']}: {inv['valor_investido']:.2f} ({inv['moeda']})")
        
        return True
    except Exception as e:
        print(f"❌ ERRO: {e}")
        return False

if __name__ == "__main__":
    base_path = Path("C:/Jr/Investimentos")
    arquivos = sorted(base_path.glob("*.jfif"))
    
    resultados = {}
    for arquivo in arquivos:
        resultados[arquivo.name] = testar_arquivo(str(arquivo))
    
    print(f"\n{'='*60}")
    print("RESUMO DOS TESTES")
    print('='*60)
    
    sucesso = sum(1 for v in resultados.values() if v)
    total = len(resultados)
    
    for arquivo, ok in resultados.items():
        status = "✅" if ok else "❌"
        print(f"{status} {arquivo}")
    
    print(f"\n{sucesso}/{total} arquivos processados com sucesso")
