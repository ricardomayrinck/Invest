# 📈 Gerenciador de Investimentos

Sistema completo de gerenciamento de investimentos com interface gráfica (GUI) em Python/Tkinter.

## 🚀 Iniciando a Aplicação

### Windows (Método Recomendado)
```bash
Iniciar_Investimentos.bat
```

### Terminal/PowerShell
```bash
cd Investimentos
python Investimentos_GUI.py
```

## 📋 Requisitos

- Python 3.13+
- Bibliotecas (instaladas automaticamente):
  - tkinter (GUI)
  - yfinance (cotações)
  - pandas (análise)
  - requests (API)
  - beautifulsoup4 (web scraping)
  - brfinance (Tesouro Direto)

## 📊 Funcionalidades

✅ **Gerenciamento de Carteira**
- Múltiplas corretoras
- Diversos tipos de ativos (Ações, ETF, Tesouro Direto, FII, etc)
- Acompanhamento de rentabilidade

✅ **Cotações em Tempo Real**
- Atualização automática a cada 10 minutos
- Fallback para 7 fontes de dados diferentes
- Cache inteligente

✅ **Análise Técnica**
- RSI, MACD, Bollinger Bands
- Gráficos interativos (donut, linha)
- Previsões com IA

✅ **Dashboard Inteligente**
- Resumo por corretora
- Divisão RF/RV
- Análise por moeda
- Comparativo de rentabilidade

## 📁 Estrutura

```
Investimentos/
├── Investimentos_GUI.py       # Aplicação principal
├── cotacao_ativos.py          # Integração com cotações
├── metricas.py                # Cálculo de métricas
├── assistente_ia.py           # Análise com IA (Ollama)
├── analisador_noticias.py     # Análise de notícias
├── perfis_corretora.py        # Configurações por corretora
└── investimentos_dados.json   # Base de dados (JSON)

config.json                      # Configurações globais
cotacoes_cache.json             # Cache de cotações (atualizado automaticamente)
```

## ⚙️ Configuração

Editar `Investimentos/investimentos_dados.json` para adicionar seus investimentos:

```json
{
  "corretora_nome": {
    "investimentos": [
      {
        "ativo": "PETR4",
        "quantidade": 100,
        "preco_medio": 25.50,
        "preco_mercado": 26.30,
        "valor_investido": 2550.00,
        "valor_atual": 2630.00,
        "tipo": "Ações",
        "data_aquisicao": "2024-01-15"
      }
    ]
  }
}
```

## 🔧 Troubleshooting

**Problema:** Cotações não atualizando
- Verificar conexão de internet
- Limpar cache: `cotacoes_cache.json`
- Reiniciar aplicação

**Problema:** Splash screen não aparecendo
- Executar em modo compatibilidade
- Verificar drivers de vídeo

**Problema:** IA não respondendo
- Verificar se Ollama está rodando: `ollama serve`
- Modelo padrão: `llama3`

## 📞 Suporte

Para reportar bugs ou sugerir melhorias, consulte a documentação técnica em `Investimentos/`.

---

**Versão:** 1.0  
**Data:** Dezembro 2025  
**Última Atualização:** 2025-12-04
