# 📦 Guia de Instalação - Tesseract OCR

Se você receber o erro **"Tesseract não está instalado ou não está no PATH"** ao tentar importar imagens, siga este guia.

## ✅ Solução Completa (Passo a Passo)

### **Passo 1: Instalar Tesseract Binary (Windows)**

1. Acesse: https://github.com/UB-Mannheim/tesseract/wiki
2. Clique em **"Downloads"** na barra lateral esquerda
3. Procure por: `tesseract-ocr-w64-setup-v5.x.x.exe` (versão mais recente para Windows 64-bit)
4. Faça download do arquivo `.exe`
5. Execute o instalador e siga as instruções
6. **IMPORTANTE:** Anote o caminho de instalação padrão:
   - Windows 64-bit: `C:\Program Files\Tesseract-OCR`
   - Windows 32-bit: `C:\Program Files (x86)\Tesseract-OCR`

### **Passo 2: Verificar Instalação**

Abra PowerShell (CMD) e execute:

```powershell
tesseract --version
```

Se você vir algo como `tesseract v5.x.x...`, a instalação foi bem-sucedida! ✅

Se receber "tesseract: comando não encontrado", vá para **Passo 3**.

### **Passo 3: Adicionar Tesseract ao PATH (se necessário)**

Se o Passo 2 falhou, você precisa adicionar Tesseract ao PATH do Windows:

#### **Método 1: Adicionar via PowerShell (Recomendado)**

```powershell
# Executar como Administrador
$TessPath = "C:\Program Files\Tesseract-OCR"
$CurrentPath = [Environment]::GetEnvironmentVariable("PATH", "User")
if ($CurrentPath -notlike "*$TessPath*") {
    [Environment]::SetEnvironmentVariable("PATH", "$CurrentPath;$TessPath", "User")
    Write-Host "✅ Tesseract adicionado ao PATH!"
}
```

Depois, **feche e abra novamente** o PowerShell.

#### **Método 2: Adicionar via GUI**

1. Clique em **Iniciar** → busque por **"Variáveis de Ambiente"**
2. Clique em **"Editar as variáveis de ambiente do sistema"**
3. Clique em **"Variáveis de Ambiente..."** (botão no canto inferior direito)
4. Na seção **"Variáveis do usuário"**, clique em **"Novo..."**
5. Preencha:
   - **Nome da variável:** `PATH`
   - **Valor da variável:** `C:\Program Files\Tesseract-OCR`
6. Clique **OK** → **OK** → **OK**
7. **Feche completamente o VS Code e qualquer terminal aberto**
8. Reabra o VS Code

### **Passo 4: Instalar Python Packages**

Abra o terminal integrado do VS Code e execute:

```powershell
pip install pytesseract pillow opencv-python
```

Ou, se usar Anaconda:

```powershell
conda install pytesseract pillow opencv-python
```

### **Passo 5: Testar a Instalação**

Crie um arquivo `teste_tesseract.py` com:

```python
import pytesseract
from PIL import Image

# Teste se Tesseract está funcionando
try:
    print("✅ Tesseract detectado!")
    print(pytesseract.get_tesseract_version())
except Exception as e:
    print(f"❌ Erro: {e}")
```

Execute no terminal:

```powershell
python teste_tesseract.py
```

Se ver `✅ Tesseract detectado!`, você está pronto! 🎉

## 🔧 Troubleshooting

### Erro: "tesseract is not installed or it's not in your PATH"

**Solução:**
1. Abra PowerShell como Administrador
2. Execute novamente o Passo 3 acima
3. Feche completamente o VS Code
4. Reabra o VS Code
5. Tente novamente

### Erro: "No module named 'pytesseract'"

**Solução:**
```powershell
pip install pytesseract pillow opencv-python --upgrade
```

### Erro: "ModuleNotFoundError: No module named 'PIL'"

**Solução:**
```powershell
pip install pillow --upgrade
```

### Erro: "ModuleNotFoundError: No module named 'cv2'"

**Solução:**
```powershell
pip install opencv-python --upgrade
```

## ✅ Verificação Final

Depois de seguir todos os passos, teste a importação de imagens no aplicativo:

1. Inicie o aplicativo: `python Investimentos_GUI.py`
2. Vá em **Arquivo** → **Importar Dados** → **Importar de Imagem**
3. Selecione uma imagem com dados de investimentos
4. Clique em **Abrir**

Se nenhuma mensagem de erro aparecer, está funcionando! ✅

## 📚 Referências

- **Tesseract Official Wiki:** https://github.com/UB-Mannheim/tesseract/wiki
- **Pytesseract Documentation:** https://pypi.org/project/pytesseract/
- **Pillow Documentation:** https://pillow.readthedocs.io/

## 🆘 Ainda não funciona?

Se ainda receber erros:

1. Execute no terminal:
   ```powershell
   $env:Path
   ```
   Procure por `Tesseract-OCR` na saída

2. Se não encontrar, adicione manualmente:
   ```powershell
   $env:Path += ";C:\Program Files\Tesseract-OCR"
   ```

3. Teste novamente:
   ```powershell
   tesseract --version
   ```

4. Se ainda não funcionar, desinstale Tesseract, delete a pasta `C:\Program Files\Tesseract-OCR` e instale novamente do zero.

---

**Dúvidas?** Consulte a seção "Common Problems" em: https://github.com/UB-Mannheim/tesseract/wiki/FAQ
