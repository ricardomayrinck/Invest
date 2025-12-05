# 📊 Importação de Investimentos - Guia de Uso

## ✅ Funcionalidades Implementadas

### 1. **Importação de TXT** ✓
- Suporta 5 formatos diferentes
- Detecção automática de moeda (BRL/USD/EUR)
- Classificação automática de tipo de ativo
- Parse inteligente de valores com , ou .

### 2. **Importação de Imagem (OCR)** ✓
- Extração de texto de screenshots
- Análise inteligente de estrutura
- Detecção automática de corretoras
- Requer: `pytesseract`, `pillow`, `opencv-python`

### 3. **Mescla de Dados** ✓
- Opção de mesclar com investimentos existentes
- Ou substituir completamente
- Geração automática de cores para novas corretoras

---

## 📝 Formatos Suportados para TXT

### Formato 1: CSV (Separado por Vírgulas)
```
Corretora A, VALE3, 5000
Corretora A, PETR4, 3000
Corretora B, AAPL, 2500
```

### Formato 2: Pipe-Separated
```
Corretora A | VALE3 | 5000
Corretora A | PETR4 | 3000
Corretora B | AAPL | 2500
```

### Formato 3: Linguagem Natural
```
Corretora A - VALE3: 5000
Corretora A - PETR4: 3000
Corretora B - AAPL: 2500
```

### Formato 4: Ticker-First
```
VALE3 @ Corretora A: 5000
PETR4 @ Corretora A: 3000
AAPL @ Corretora B: 2500
```

### Formato 5: Equals-Separated
```
Corretora A: VALE3 = 5000
Corretora A: PETR4 = 3000
Corretora B: AAPL = 2500
```

### Recursos Adicionais
```
# Linhas começadas com # são comentários
# Também suporta //

# Formatos de valor suportados:
5000          # Simples
5.000,00      # Brasileiro
5,000.00      # Americano
R$ 5.000      # Com símbolo
5000.00       # Ponto como decimal
```

---

## 🖼️ Importação de Imagem (OCR)

### Como Usar

1. **Abra um Screenshot** de sua corretora/carteira
2. **Menu → Importar de Imagem (OCR)**
3. Selecione a imagem
4. O sistema extrairá automaticamente:
   - Nome da corretora
   - Ativos (tickers)
   - Valores investidos

### Requisitos

```bash
pip install pytesseract pillow opencv-python
```

### Formatos Suportados
- PNG, JPG, JPEG, BMP
- Screenshots de corretoras
- Tabelas com estrutura clara
- Layouts em português e inglês

---

## 🔧 Integração com o Sistema

### Estrutura de Dados

Todos os importadores retornam dados no formato:

```python
{
    'Corretora A': [
        {
            'ativo': 'VALE3',
            'valor_investido': 5000.0,
            'valor_atual': 5000.0,
            'preco_medio': 5000.0,
            'quantidade': 1,
            'moeda': 'BRL',
            'tipo': 'Ações',
            'data_compra': '',
            'corretora': 'Corretora A',
            'observacoes': 'Importado de TXT - linha 1'
        }
    ]
}
```

### Detecção Automática

#### Moeda
- **BRL**: Ações brasileiras (VALE3, PETR4, etc.), Fundos, Tesouro
- **USD**: Ações estrangeiras (AAPL, GOOGL, etc.)
- **EUR**: Suportado, detectado por padrão

#### Tipo de Ativo
- **Tesouro Direto**: Contém "TESOURO", "SELIC", "IPCA"
- **CDB**: Contém "CDB", "LCI", "LCA"
- **Fundos**: Contém "FUNDO", "FII"
- **Ações**: Tem dígitos no final ou mais de 4 letras
- **ETF**: Contém "ETF"
- **Criptomoedas**: BTC, ETH, BNB, ADA, XRP
- **Outros**: Restante

---

## 📊 Exemplos de Uso

### Exemplo 1: Importar TXT Simples

**arquivo.txt:**
```
XP Investimentos, VALE3, 10000
XP Investimentos, PETR4, 5000
BTG Pactual, AAPL, 3000
BTG Pactual, GOOGL, 2000
```

**Resultado:**
- 2 corretoras
- 4 ativos
- 3 ativos em BRL, 2 em USD
- Cores geradas automaticamente

### Exemplo 2: Importar Imagem

**Screenshot de:**
```
┌─────────────────────────────────────┐
│ XP Investimentos                    │
├─────────────────────────────────────┤
│ VALE3       R$ 10.000,00           │
│ PETR4       R$ 5.000,00            │
│ BBAS3       R$ 3.000,00            │
└─────────────────────────────────────┘
```

**Sistema extrai:**
- Corretora: "XP Investimentos"
- Ativos: VALE3, PETR4, BBAS3
- Valores em BRL

---

## ⚙️ Configuração Avançada

### Adicionar Novo Formato

Editar `importador_txt.py`:

```python
self.padroes = [
    # ... padrões existentes
    r'^Seu padrão aqui$',  # Novo padrão
]
```

### Customizar Detecção de Moeda

Editar método `_detectar_moeda()`:

```python
def _detectar_moeda(self, ativo: str) -> str:
    ativo_upper = ativo.upper()
    
    if 'CRIPTO' in ativo_upper:
        return 'USD'  # ou 'BRL'
    
    return 'BRL'  # padrão
```

---

## 🐛 Troubleshooting

### "Pytesseract não está instalado"
```bash
pip install pytesseract pillow opencv-python
```

### "Nenhum investimento encontrado"
- Verificar formato do arquivo
- Certificar-se de que há dados de corretora/ativo/valor
- Verificar encoding (UTF-8 recomendado)

### Valores não são reconhecidos
- Verificar se usa . ou , para decimal
- Remover símbolos extras (R$, US$)
- Verificar espaçamento

---

## 📈 Próximas Melhorias

- [ ] Suporte para JSON
- [ ] Suporte para CSV personalizado
- [ ] Importação de PDF
- [ ] Validação inteligente de duplicatas
- [ ] Histórico de importações

---

## 📝 Licença

Parte do Sistema de Gerenciamento de Investimentos
© 2025 - GitHub Copilot
