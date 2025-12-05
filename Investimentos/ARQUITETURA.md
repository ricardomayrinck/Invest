# 🏗️ Arquitetura Completa do Sistema de Cotações

## Visão Geral (3 Camadas)

```
┌─────────────────────────────────────────────────────────────┐
│ CAMADA 1: COTAÇÃO (CotacaoAtivosService)                    │
│ Busca preços com 7 fallbacks automáticos em cascata         │
└──────────────┬──────────────────────────────────────────────┘
               │
               ├─→ 1. CACHE LOCAL (15 min) ⚡
               ├─→ 2. BRAPI.DEV (ações BR) 🇧🇷
               ├─→ 3. YAHOO FINANCE (intl) 📊
               ├─→ 4. ALPHA VANTAGE (técnico) 🔧
               ├─→ 5. FINNHUB (demo) 🔌
               ├─→ 6. GOOGLE FINANCE (scrape) 📄
               └─→ 7. PREÇOS OFFLINE (bd local) 💾

┌─────────────────────────────────────────────────────────────┐
│ CAMADA 2: ANÁLISE TÉCNICA (AnaliseTecnicaService)          │
│ Indicadores RSI, MACD, Bollinger com TA-Lib/fallback       │
└──────────────┬──────────────────────────────────────────────┘
               │
               ├─→ RSI (Relative Strength Index)
               ├─→ MACD (Moving Average Convergence)
               ├─→ Bollinger Bands
               └─→ Histórico de preços (yfinance)

┌─────────────────────────────────────────────────────────────┐
│ CAMADA 3: MONITORAMENTO (MonitorMercado)                   │
│ Thread background que atualiza preços periodicamente        │
└──────────────┬──────────────────────────────────────────────┘
               │
               ├─→ Adiciona tickers para monitorar
               ├─→ Registra callbacks de mudanças
               ├─→ Roda em thread daemon (5 min default)
               └─→ Não interfere com UI
```

## 1️⃣ CAMADA 1: Cotações com Fallbacks

### Fluxo de Busca
```
obter_cotacao('VALE3')
  │
  ├─ Cache está válido?
  │   └─ SIM → Retorna cache local (0-2ms) ✨
  │
  └─ NÃO → Tenta online:
      │
      ├─ Detecta mercado (BR ou US)
      │
      ├─ SE BRASIL:
      │   ├─ Brapi.dev (200-400ms) ✓
      │   └─ Yahoo Finance (300-600ms)
      │
      └─ SE INTERNACIONAL:
          ├─ Yahoo Finance (300-600ms) ✓
          ├─ Finnhub (300-500ms)
          ├─ Alpha Vantage (400-800ms)
          ├─ Google Finance (500-1000ms)
          └─ Preços Offline (0-2ms) 💾
```

### Estrutura de Retorno
```python
{
    'ticker': 'VALE3',
    'preco': 72.17,
    'moeda': 'BRL',
    'nome': 'Vale S.A.',
    'variacao': 2.5,                  # % do dia
    'abertura': 70.50,
    'maxima': 72.50,
    'minima': 70.00,
    'volume': 1250000000,
    'fonte': 'Brapi.dev',             # Qual fonte foi usada
    'timestamp': '2025-12-04T15:30:00',
    'offline': False                  # Se foi fallback offline
}
```

### Fonte de Dados por Categoria

| Categoria | Brasil | Internacional |
|-----------|--------|----------------|
| **Primário** | Brapi | Yahoo Finance |
| **Técnico** | - | Alpha Vantage |
| **Fallback 1** | Yahoo | Finnhub |
| **Fallback 2** | - | Google |
| **Último Recurso** | Offline BD | Offline BD |

## 2️⃣ CAMADA 2: Análise Técnica

### Indicadores Disponíveis

#### RSI (Relative Strength Index)
```python
rsi = analise_tecnica.calcular_rsi('MSFT', periodo=14)
# Retorna: {rsi, sinal, fonte}
# Sinal: 'Sobrecomprado' (>70), 'Sobrevendido' (<30), 'Neutro'
```

#### MACD (Moving Average Convergence Divergence)
```python
macd = analise_tecnica.calcular_macd('MSFT')
# Retorna: {macd, signal, histogram, sinal, fonte}
# Sinal: 'Compra' (MACD > Signal), 'Venda'
```

#### Bollinger Bands
```python
bb = analise_tecnica.calcular_bollinger('MSFT', periodo=20, desvios=2.0)
# Retorna: {banda_superior, media, banda_inferior, preco_atual, posicao}
# Posição: 'Acima (venda)', 'Abaixo (compra)', 'Dentro'
```

### Fallback de TA-Lib
```
TA-Lib instalado?
  ├─ SIM: Usar cálculos otimizados C++ (rápido) ⚡
  └─ NÃO: Usar fallback Python (lento mas funcional) 🐢
         Sistema avisa no console:
         "[TA-Lib] Não instalado - usando fallback com yfinance"
```

### Histórico de Preços
```python
historico = analise_tecnica.obter_historico('MSFT', dias=100)
# Retorna: [{data, abertura, maxima, minima, fechamento, volume}, ...]
```

## 3️⃣ CAMADA 3: Monitoramento em Tempo Real

### Fluxo de Monitoramento
```
monitor_mercado.iniciar()
  │
  └─ Thread daemon inicia loop:
      │
      ├─ A cada 5 minutos (configurável):
      │   ├─ Obtém cotação de cada ticker monitorado
      │   ├─ Compara com preço anterior
      │   │
      │   ├─ SE preço mudou:
      │   │   └─ Executa todos os callbacks registrados
      │   │
      │   └─ Salva novo preço para próxima iteração
      │
      └─ Loop continua até parar()
```

### Interface
```python
# Adicionar tickers
monitor_mercado.adicionar_ticker('VALE3')
monitor_mercado.adicionar_ticker('MSFT')

# Registrar callback
def meu_callback(ticker, preco_novo, preco_antigo, delta_percentual):
    print(f"{ticker}: {preco_novo} ({delta_percentual:+.2f}%)")

monitor_mercado.registrar_callback(meu_callback)

# Iniciar/parar
monitor_mercado.iniciar()    # Thread background
monitor_mercado.parar()      # Finaliza thread
```

## 🔄 Integração Entre Camadas

```
GUI (Investimentos_GUI.py)
  │
  ├─→ Chama: cotacao_ativos.obter_cotacao('VALE3')
  │   └─ Retorna: {preco, fonte, timestamp, ...}
  │
  ├─→ Chama: analise_tecnica.calcular_rsi('VALE3')
  │   └─ Retorna: {rsi, sinal, fonte}
  │
  └─→ Usa: monitor_mercado para atualizar periodicamente
      └─ Callbacks disparam ao mudar preço
```

## 📊 Decisão de Uso

### Usar `obter_cotacao()` quando:
- ✓ Precisa do preço atual
- ✓ Quer cache (mais rápido)
- ✓ Aceita fallback offline se necessário

### Usar `analise_tecnica` quando:
- ✓ Precisa de indicadores técnicos
- ✓ Quer histórico de preços
- ✓ Faz análise comparativa

### Usar `monitor_mercado` quando:
- ✓ Quer atualização automática
- ✓ Pode tolerar delay de 5 minutos
- ✓ Quer executar ação ao mudar preço

## 🚀 Casos de Uso

### 1. Dashboard que sempre mostra preço
```python
# Mesmo offline, mostra último preço em cache
cotacao = cotacao_ativos.obter_cotacao('VALE3')
print(f"R$ {cotacao['preco']:.2f} ({cotacao['fonte']})")
```

### 2. Análise técnica para trading
```python
# Obter sinais técnicos para decisão
rsi = analise_tecnica.calcular_rsi('MSFT')
macd = analise_tecnica.calcular_macd('MSFT')

if rsi['rsi'] < 30 and macd['sinal'] == 'Compra':
    print("Sinal de compra!")
```

### 3. Alertas de mudança de preço
```python
# Monitorar e alertar ao mudar
monitor_mercado.adicionar_ticker('VALE3')
monitor_mercado.registrar_callback(
    lambda t, p_novo, p_ant, delta: print(f"ALERTA: {t} subiu {delta:+.2f}%!")
)
monitor_mercado.iniciar()
```

## 🔐 Segurança e Confiabilidade

```
┌──────────────────────────────────────────┐
│ SEM INTERNET?                             │
├──────────────────────────────────────────┤
│ ✓ Cache funciona (15 min)                │
│ ✓ Preços offline estão disponíveis       │
│ ✓ App continua 100% funcional            │
│ ⚠ Preços podem estar desatualizados      │
└──────────────────────────────────────────┘

┌──────────────────────────────────────────┐
│ UM ENDPOINT CAIR?                        │
├──────────────────────────────────────────┤
│ ✓ Sistema tenta próximo automaticamente  │
│ ✓ 6 fallbacks garantem sucesso           │
│ ✓ Sem intervenção do usuário             │
└──────────────────────────────────────────┘

┌──────────────────────────────────────────┐
│ TIMEOUT/LAG?                             │
├──────────────────────────────────────────┤
│ ✓ Cache local retorna em 0-2ms           │
│ ✓ Timeouts em 5 segundos (não congela)  │
│ ✓ Thread monitor não bloqueia UI         │
└──────────────────────────────────────────┘
```

## 📈 Performance

```
Operação                 Tempo      Fonte
─────────────────────────────────────────
Cache válido             0-2ms      RAM
Preço offline            0-2ms      Disco
Brapi (BR)              200-400ms   API
Yahoo Finance           300-600ms   API
Alpha Vantage           400-800ms   API
Finnhub                 300-500ms   API
Google Scrape          500-1000ms   Web
Análise RSI              200-300ms   Cálculo
Análise MACD             300-400ms   Cálculo
Bollinger Bands          150-200ms   Cálculo
Monitor (5 min)         Periódico   Background
```

## 🛠️ Checklist de Integração

- ✅ CotacaoAtivosService integrado
- ✅ 7 fallbacks em cascata
- ✅ Cache com 15 min de validade
- ✅ AnaliseTecnicaService com 3 indicadores
- ✅ TA-Lib suporte (com fallback Python)
- ✅ MonitorMercado em thread daemon
- ✅ Alpha Vantage API integrado (chave inclusa)
- ✅ Google Finance scraping
- ✅ Preços offline para 20+ tickers
- ✅ Testes passando
- ✅ GUI importando sem erros
- ✅ Nenhuma quebra retroativa

## 🎓 Próximos Passos Opcionais

1. Instalar TA-Lib para performance (opcional)
2. Adicionar mais tickers ao banco offline
3. Integrar alertas com email/SMS
4. Dashboard de análise técnica
5. Backtesting de estratégias
