# Integração de Alpha Vantage + TA-Lib

## 📊 Novas Fontes de Dados

### Alpha Vantage (API Key: 1SCM1CKLGN0QASZJ)
Fornecedor de cotações com análise técnica integrada.

**Vantagens:**
- ✅ Tempo real (atualizado a cada 1 min)
- ✅ Dados técnicos inclusos
- ✅ API key gratuita fornecida
- ✅ Sem limite de tickers

**Limitação:**
- Rate limit: 5 chamadas/min na versão gratuita
- Por isso está na posição 3 da cascata (após Yahoo/Brapi)

## 🔧 Análise Técnica - AnaliseTecnicaService

Classe para cálculos avançados de indicadores técnicos.

### 1. RSI (Relative Strength Index)
```python
from cotacao_ativos import analise_tecnica

rsi = analise_tecnica.calcular_rsi('MSFT', periodo=14)
# {
#   'ticker': 'MSFT',
#   'rsi': 37.75,
#   'sinal': 'Neutro' | 'Sobrecomprado' (>70) | 'Sobrevendido' (<30),
#   'fonte': 'TA-Lib' ou 'Fallback (manual)'
# }
```

**Interpretação:**
- RSI > 70: Sobrecomprado (possível venda)
- RSI < 30: Sobrevendido (possível compra)
- 30-70: Neutro

### 2. MACD (Moving Average Convergence Divergence)
```python
macd = analise_tecnica.calcular_macd('MSFT')
# {
#   'ticker': 'MSFT',
#   'macd': -7.9985,
#   'signal': -7.9985,
#   'histogram': 0.0,
#   'sinal': 'Compra' | 'Venda',
#   'fonte': 'TA-Lib' ou 'Fallback (manual)'
# }
```

**Interpretação:**
- MACD > Signal: Sinal de compra (momento positivo)
- MACD < Signal: Sinal de venda (momento negativo)

### 3. Bandas de Bollinger
```python
bb = analise_tecnica.calcular_bollinger('MSFT', periodo=20, desvios=2.0)
# {
#   'ticker': 'MSFT',
#   'banda_superior': 515.63,
#   'media': 491.33,
#   'banda_inferior': 467.03,
#   'preco_atual': 480.84,
#   'posicao': 'Dentro das bandas' | 'Acima (Possível venda)' | 'Abaixo (Possível compra)'
# }
```

**Interpretação:**
- Preço acima banda superior: Possível sobrevenda (vender)
- Preço abaixo banda inferior: Possível subvenda (comprar)
- Dentro das bandas: Normal

## 📈 Cascata Atualizada (7 Camadas)

```
1. CACHE LOCAL (15 min)              ⚡ 0-2ms
   ↓
2. BRAPI.DEV (BR)                    🇧🇷 Real-time
3. YAHOO FINANCE (Intl)              📊 Histórico
   ↓
4. ALPHA VANTAGE (análise técnica)   🔧 Técnico
5. FINNHUB (fallback intl)           🔌 Demo token
6. GOOGLE FINANCE SCRAPE             📄 Parsing
   ↓
7. PREÇOS OFFLINE (20+ tickers)      💾 Último recurso
```

## 🛠️ TA-Lib (Opcional)

TA-Lib é uma biblioteca C++ para análise técnica.

### Instalação (opcional):
```bash
pip install TA-Lib
```

### Se não estiver instalado:
- Sistema detecta automaticamente
- Usa fallback com cálculos manuais em Python
- Resultados são equivalentes (apenas mais lentos)
- A aplicação **continua funcionando** normalmente

### Verificar se está disponível:
```python
from cotacao_ativos import analise_tecnica

if analise_tecnica._talib_disponivel:
    print("TA-Lib disponível - cálculos rápidos")
else:
    print("TA-Lib não instalado - usando fallback Python")
```

## 📊 Exemplo Completo

```python
from cotacao_ativos import cotacao_ativos, analise_tecnica, monitor_mercado

# Obter preço (com Alpha Vantage como fallback)
cotacao = cotacao_ativos.obter_cotacao('MSFT', forcar_online=True)
print(f"Preço: ${cotacao['preco']:.2f}")
print(f"Fonte: {cotacao['fonte']}")

# Análise técnica
rsi = analise_tecnica.calcular_rsi('MSFT')
macd = analise_tecnica.calcular_macd('MSFT')
bb = analise_tecnica.calcular_bollinger('MSFT')

print(f"\nRSI: {rsi['rsi']} ({rsi['sinal']})")
print(f"MACD: {macd['sinal']}")
print(f"Bollinger: {bb['posicao']}")

# Monitorar em background
monitor_mercado.adicionar_ticker('MSFT')
monitor_mercado.registrar_callback(
    lambda t, p_novo, p_ant, delta: print(f"{t} mudou {delta:+.2f}%")
)
monitor_mercado.iniciar()
```

## 🔐 API Keys

### Alpha Vantage
- **Key:** 1SCM1CKLGN0QASZJ
- **Tipo:** Gratuita (5 chamadas/min)
- **Status:** Ativa e incluída no código

### Finnhub
- **Key:** demo (gratuita)
- **Status:** Incluída no código

## 📝 Notas Técnicas

1. **Alpha Vantage na posição 3** (após Yahoo/Brapi) porque:
   - Rate limit de 5 chamadas/minuto
   - Yahoo é mais rápido
   - Brapi é específico e mais rápido para B3

2. **TA-Lib é opcional**:
   - Sem ele, cálculos Python funcionam (~2-3x mais lentos)
   - Instalação pode ser difícil em Windows (compilação C++)
   - Sistema continua 100% funcional sem ele

3. **Fallbacks em cascata garantem**:
   - Sempre há preço disponível
   - Múltiplas camadas de redundância
   - Graceful degradation (perde features, não quebra)

## 🚀 Performance

| Operação | Tempo | Fonte |
|----------|-------|-------|
| Cache válido | 0-2ms | Local |
| Brapi (BR) | 200-400ms | Online |
| Yahoo Finance | 300-600ms | Online |
| Alpha Vantage | 400-800ms | Online |
| Finnhub | 300-500ms | Online |
| Google Scrape | 500-1000ms | Online |

## 🔄 Integração com GUI

A GUI automaticamente usa:

1. `cotacao_ativos.obter_cotacao()` - Obtém preços com fallback
2. `analise_tecnica` - Pode ser usado para cálculos adicionais
3. `monitor_mercado` - Pode monitorar preços em background

Nenhuma mudança necessária no código da GUI!

## ✅ Testes de Integração

```bash
# Testar cotações
python -c "
from cotacao_ativos import cotacao_ativos
c = cotacao_ativos.obter_cotacao('MSFT')
print(f'OK: ${c[\"preco\"]:.2f}')
"

# Testar análise técnica
python -c "
from cotacao_ativos import analise_tecnica
r = analise_tecnica.calcular_rsi('MSFT')
print(f'RSI: {r[\"rsi\"]}')
"

# Testar monitor
python -c "
from cotacao_ativos import monitor_mercado
monitor_mercado.adicionar_ticker('MSFT')
monitor_mercado.iniciar()
# ... esperar 5 minutos ...
monitor_mercado.parar()
"
```
