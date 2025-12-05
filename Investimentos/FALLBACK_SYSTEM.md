# Sistema de Fallbacks de Mercado

## 🎯 Objetivo
Garantir que a aplicação sempre tenha acesso a preços de ativos, mesmo quando as fontes online falham.

## 📊 Arquitetura em Cascata

```
┌─────────────────────────────────────┐
│ 1. CACHE LOCAL (15 min) - Offline   │ ⚡ Mais rápido (0-2ms)
└──────┬──────────────────────────────┘
       │ (cache expirado ou forcar_online=True)
       ↓
┌──────────────────────────────────────┐
│ 2. BRAPI.DEV (Ações BR)              │ 🇧🇷 Tempo real B3
│ 3. YAHOO FINANCE (Intl)              │ 🌍 Histórico confiável
└──────┬───────────────────────────────┘
       │ (falha)
       ↓
┌──────────────────────────────────────┐
│ 4. FINNHUB (Intl) + Finnhub API     │ 🔌 Fallback online
│ 5. GOOGLE FINANCE SCRAPE            │ 📄 Parsing HTML
└──────┬───────────────────────────────┘
       │ (todas falham)
       ↓
┌──────────────────────────────────────┐
│ 6. PREÇOS OFFLINE (Banco de dados)   │ 💾 Último recurso
│    - 20+ tickers principais inclusos │    (dados desatualizados)
└──────────────────────────────────────┘
```

## ✨ Novos Métodos

### `obter_cotacao(ticker, forcar_online=False)`
Obtém preço com fallback automático.

**Exemplo:**
```python
from cotacao_ativos import cotacao_ativos

# Uso básico (com cache)
cotacao = cotacao_ativos.obter_cotacao('VALE3')
print(f"R$ {cotacao['preco']:.2f} ({cotacao['fonte']})")

# Forçar atualização online
cotacao = cotacao_ativos.obter_cotacao('VALE3', forcar_online=True)

# Verificar se é offline
if cotacao.get('offline'):
    print("Aviso: Preço pode estar desatualizado")
```

### `_buscar_google_finance(ticker)`
Scraping HTML do Google Finance como fallback.
- Extrai preço da página HTML
- Funciona sem API key
- Usado quando Brapi/Yahoo/Finnhub falham

### `_buscar_precos_offline(ticker)`
Banco de dados estático com ~20 ativos principais.
```python
precos_offline = {
    'VALE3': {'preco': 65.50, 'moeda': 'BRL', 'nome': 'Vale'},
    'MSFT': {'preco': 428.00, 'moeda': 'USD', 'nome': 'Microsoft'},
    'LLY': {'preco': 825.50, 'moeda': 'USD', 'nome': 'Eli Lilly'},
    # ... 20+ tickers
}
```

## 🔄 Monitor em Tempo Real (Novo!)

Classe `MonitorMercado` para atualizar preços em background.

### Uso:
```python
from cotacao_ativos import monitor_mercado

# Adicionar tickers a monitorar
monitor_mercado.adicionar_ticker('VALE3')
monitor_mercado.adicionar_ticker('MSFT')
monitor_mercado.adicionar_ticker('LLY')

# Registrar callback para mudanças de preço
def ao_mudar_preco(ticker, preco_novo, preco_antigo, delta_percentual):
    print(f"{ticker}: {preco_novo} ({delta_percentual:+.2f}%)")

monitor_mercado.registrar_callback(ao_mudar_preco)

# Iniciar monitoramento (thread background)
monitor_mercado.iniciar()  # Atualiza a cada 5 min (default)

# Parar quando terminar
monitor_mercado.parar()
```

### Características:
- ✅ Roda em thread daemon (não bloqueia UI)
- ✅ Intervalo configurável (default 300s = 5 min)
- ✅ Múltiplos callbacks suportados
- ✅ Thread-safe
- ✅ Trata erros silenciosamente

## 📈 Benefícios

| Antes | Depois |
|-------|--------|
| Falha sem preço | Sempre há fallback |
| Sem atualização automática | Monitor em background |
| 1 fonte = ponto único falha | Cascata de 6 fontes |
| Lento sem cache | 15 min de cache local |

## 🛠️ Integração com GUI

A GUI automáticamente usa:
1. `cotacao_ativos.obter_cotacao()` para buscar preços
2. `monitor_mercado` para atualizações em tempo real

Nenhuma mudança necessária no código da GUI - funciona transparentemente!

## 📝 Notas

- **Cache válido por 15 minutos** durante pregão
- **Banco offline** cobre ~20 tickers mais comuns
- **Google Finance** é mais lento mas mais confiável que outros scrapers
- **Thread monitor** não interfere com UI graças ao daemon thread

## 🔐 Segurança

- Sem API keys necessárias (demo token Finnhub)
- Sem credenciais armazenadas
- Timeouts em todas as requisições (5 segundos)
- Tratamento de erros silencioso (não quebra a app)

## 📊 Tickers Offline Disponíveis

### Brasil (9)
VALE3, PETR4, ITUB4, BBDC4, ABEV3, WEGE3, VALE5, BOVA11, IVVB11

### Internacional (10)
MSFT, LLY, TSM, AAPL, GOOGL, AMZN, NVDA, META, TSLA, SCHD

**Para adicionar mais:** Editar dicionário `precos_offline` em `_buscar_precos_offline()`
