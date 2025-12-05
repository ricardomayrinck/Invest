#!/usr/bin/env python3
"""
Script para verificar se Tesseract está instalado e configurado corretamente
Execução: python verificar_tesseract.py
"""

import os
import sys
import subprocess
from pathlib import Path

def verificar_tesseract_instalado():
    """Verifica se Tesseract está instalado no sistema"""
    try:
        resultado = subprocess.run(
            ['tesseract', '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if resultado.returncode == 0:
            print("✅ TESSERACT DETECTADO!")
            print(f"\n{resultado.stdout}")
            return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False
    except Exception as e:
        print(f"❌ Erro ao verificar Tesseract: {e}")
        return False
    
    return False

def verificar_path_tesseract():
    """Verifica se Tesseract está no PATH do sistema"""
    caminhos_comuns = [
        r"C:\Program Files\Tesseract-OCR",
        r"C:\Program Files (x86)\Tesseract-OCR",
        r"C:\Tesseract-OCR",
    ]
    
    for caminho in caminhos_comuns:
        if Path(caminho).exists():
            exe = Path(caminho) / "tesseract.exe"
            if exe.exists():
                return True, caminho
    
    return False, None

def verificar_pytesseract():
    """Verifica se pytesseract está instalado"""
    try:
        import pytesseract
        print("✅ PYTESSERACT DETECTADO!")
        print(f"   Localização: {pytesseract.__file__}")
        return True
    except ImportError:
        print("❌ PyTesseract NÃO está instalado")
        return False

def verificar_pillow():
    """Verifica se Pillow está instalado"""
    try:
        from PIL import Image
        print("✅ PILLOW (PIL) DETECTADO!")
        return True
    except ImportError:
        print("❌ Pillow NÃO está instalado")
        return False

def verificar_opencv():
    """Verifica se OpenCV está instalado"""
    try:
        import cv2
        print("✅ OPENCV DETECTADO!")
        print(f"   Versão: {cv2.__version__}")
        return True
    except ImportError:
        print("❌ OpenCV NÃO está instalado")
        return False

def imprimir_instrucoes():
    """Imprime instruções de instalação"""
    print("\n" + "="*60)
    print("📦 GUIA DE INSTALAÇÃO")
    print("="*60)
    
    print("\n1️⃣ Instalar Tesseract Binary (Windows):")
    print("   https://github.com/UB-Mannheim/tesseract/wiki")
    print("   Baixe: tesseract-ocr-w64-setup-v5.x.x.exe")
    print("   Instale em: C:\\Program Files\\Tesseract-OCR")
    
    print("\n2️⃣ Adicionar ao PATH (Windows):")
    print("   Executar como Administrador:")
    print("   $TessPath = 'C:\\Program Files\\Tesseract-OCR'")
    print("   $CurrentPath = [Environment]::GetEnvironmentVariable('PATH', 'User')")
    print("   [Environment]::SetEnvironmentVariable('PATH', \\")
    print("   \"$CurrentPath;$TessPath\", 'User')")
    print("   Depois, feche e reabra o terminal/VS Code")
    
    print("\n3️⃣ Instalar Python Packages:")
    print("   pip install pytesseract pillow opencv-python")
    
    print("\n📚 Documentação:")
    print("   Tesseract: https://github.com/UB-Mannheim/tesseract/wiki")
    print("   PyTesseract: https://pypi.org/project/pytesseract/")
    print("   Guia completo: INSTALAR_TESSERACT.md")
    
    print("\n" + "="*60)

def main():
    """Função principal"""
    print("=" * 60)
    print("🔍 VERIFICADOR DE TESSERACT - INVESTIMENTOS APP")
    print("=" * 60)
    
    # Verificar Tesseract
    print("\n1. Verificando Tesseract Binary...")
    tesseract_ok = verificar_tesseract_instalado()
    
    if not tesseract_ok:
        print("❌ Tesseract NÃO foi detectado")
        path_existe, caminho = verificar_path_tesseract()
        if path_existe:
            print(f"   ℹ️ Encontrado em: {caminho}")
            print("   Mas não está no PATH do sistema")
        else:
            print("   Não encontrado em locais padrão")
    
    # Verificar variáveis de ambiente
    print("\n2. Verificando PATH do Sistema...")
    env_path = os.environ.get('PATH', '')
    if 'Tesseract' in env_path:
        print("✅ Tesseract está no PATH")
    else:
        print("❌ Tesseract NÃO está no PATH")
    
    # Verificar Python packages
    print("\n3. Verificando Python Packages...")
    pytesseract_ok = verificar_pytesseract()
    pillow_ok = verificar_pillow()
    opencv_ok = verificar_opencv()
    
    # Resumo
    print("\n" + "="*60)
    print("📊 RESUMO")
    print("="*60)
    
    status = {
        "Tesseract Binary": "✅" if tesseract_ok else "❌",
        "PyTesseract": "✅" if pytesseract_ok else "❌",
        "Pillow": "✅" if pillow_ok else "❌",
        "OpenCV": "✅" if opencv_ok else "❌",
    }
    
    for item, status_icon in status.items():
        print(f"{status_icon} {item}")
    
    # Recomendação
    print("\n" + "="*60)
    if all([tesseract_ok, pytesseract_ok, pillow_ok, opencv_ok]):
        print("✅ TUDO OK! Você pode usar OCR com imagens")
    else:
        print("⚠️ FALTAM INSTALAÇÕES. Siga o guia abaixo:")
        imprimir_instrucoes()
    
    print("="*60 + "\n")
    
    return 0 if all([tesseract_ok, pytesseract_ok, pillow_ok, opencv_ok]) else 1

if __name__ == "__main__":
    sys.exit(main())
