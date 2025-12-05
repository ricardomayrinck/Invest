# 🤖 Assistente IA + Análise de Notícias

## 📋 Visão Geral

Sistema completo de análise de investimentos com:
- **Assistente IA**: Prompt refinado para análise detalhada da carteira
- **Analisador de Notícias**: Busca automática de notícias com impacto em ativos
- **Detecção de Riscos**: Identifica eventos críticos (fraudes, geopolítica, etc)
- **Oportunidades**: Detecta notícias positivas para cada ativo

---

## 🤖 ASSISTENTE IA

### Como Funciona

1. **Clique em "🤖 Assistente IA"** na barra de ferramentas
2. **Copie o prompt gerado** (botão "📋 Copiar Prompt")
3. **Cole em um assistente de IA**:
   - ChatGPT (chat.openai.com)
   - Claude (claude.ai)
   - Gemini (gemini.google.com)
   - Ou qualquer outro LLM

### O que o Prompt Inclui

✓ **Análise da Carteira**: Todos os seus ativos e valores
✓ **Contexto de Mercado**: Fatores macroeconômicos relevantes
✓ **Considerações**: Riscos, oportunidades e timeframes
✓ **Formato de Resposta**: Estruturado para facilitar compreensão

### Exemplo de Prompt

```
VOCÊ É UM ASSISTENTE ESPECIALIZADO EM ANÁLISE DE INVESTIMENTOS BRASILEIROS

📊 CARTEIRA ATUAL:
Minha Corretora:
  • VALE3: 100 cotas - R$ 5.400,00
  • PETR4: 50 cotas - R$ 3.500,00

VALOR TOTAL: R$ 8.900,00

⚡ FATORES MACROECONÔMICOS ATUAIS:
- Acompanhe inflação, taxa SELIC e câmbio
- Monitore eventos geopolíticos com impacto em commodities
...
```

### Tipos de Análises que o IA Pode Fazer

- 📊 Análise de rentabilidade esperada
- 🎯 Recomendações por ativo (COMPRAR/VENDER/MANTER)
- ⚠️ Identificação de riscos concentrados
- 💰 Simulações de cenários (otimista/pessimista/realista)
- 🔄 Sugestões de rebalanceamento
- 🌍 Análise de impacto de eventos globais

---

## 📰 ANÁLISE DE NOTÍCIAS

### Como Funciona

1. **Clique em "📰 Notícias"** na barra de ferramentas
2. Sistema busca notícias para seus ativos
3. Analisa impacto em cada ativo
4. Exibe resumo de riscos e oportunidades

### Exemplo de Output

```
================================================================================
ANÁLISE DE NOTÍCIAS - 23/11/2025 22:30
================================================================================

📊 Nível de Risco Geral: ALTO

⚠️ ALERTAS CRÍTICOS (2):
   • VALE3: Investigação fiscal atinge empresa de mineração
     Severidade: ALTO

   • BBDC4: Fraude detectada em operações de câmbio
     Severidade: CRÍTICO

✓ OPORTUNIDADES (1):
   • PETR4: Petrobras anuncia novo campo de petróleo
     Tipo: ALTO
```

### Categorias de Impacto

#### 🔴 Impactos Negativos
- **Crítico**: Fraude, investigação criminal, prisão, confisco
- **Alto**: Demissão em massa, fechamento, recall, sanção
- **Médio**: Investigação regulatória, queda de demanda
- **Baixo**: Atraso, aviso regulatório, mudança de liderança

#### 🟢 Impactos Positivos
- **Crítico**: Aquisição, fusão estratégica, novo mercado grande
- **Alto**: Novo contrato grande, expansão, aprovação regulatória
- **Médio**: Novo produto, parceria estratégica
- **Baixo**: Promoção executiva, investimento em pesquisa

### Ativos Monitorados

Sistema monitora automaticamente:

```
VALE3    → Mineração, commodities
BBDC4    → Banco, crédito
ITUB4    → Banco, operações
PETR4    → Petróleo, energia
JBSS3    → Carne, alimentos
WEGE3    → Motores, eletromecânico
RAIL3    → Ferrovias, logística
```

---

## ⚙️ EVENTOS CRÍTICOS MONITORADOS

### Geopolítica 🌍
- Guerras e conflitos internacionais
- Sanções econômicas
- Embargos comerciais
- Mudanças de governo

### Corporativo 🏢
- Fraude e corrupção
- Investigações fiscais
- Demissões em massa
- Falências

### Mercado 📊
- Crises setoriais
- Inflação descontrolada
- Recessão
- Quebra de demanda

### Regulatório ⚖️
- Mudanças de leis
- Novas regulamentações
- Proibições
- Aprovações importantes

---

## 💡 EXEMPLOS DE USO

### Cenário 1: Fraude em Banco
```
Notícia: "Investigação fiscal atinge Bradesco"
↓
Sistema detecta: CRÍTICO + NEGATIVO
↓
Alerta: "⚠️ AVALIAR VENDA - Notícia negativa significativa"
Ação: Considere revisar posição BBDC4
```

### Cenário 2: Novo Contrato
```
Notícia: "Petrobras assina contrato bilionário"
↓
Sistema detecta: ALTO + POSITIVO
↓
Alerta: "✓ CONSIDERAR COMPRA - Notícia positiva significativa"
Ação: Possível opportunity para PETR4
```

### Cenário 3: Evento Geopolítico
```
Notícia: "Embargo a exportações de minério"
↓
Sistema detecta: CRÍTICO + NEGATIVO
↓
Afeta: VALE3, GGBR4
↓
Alerta: "⚠️ RISCO SISTÊMICO - Pode afetar setor de commodities"
```

---

## 🔧 CONFIGURAÇÃO AVANÇADA

### Customizar Ativos Monitorados

Editar `assistente_ia.py`:

```python
self.ativos_chave = {
    'SUA_ACAO': ['palavra-chave1', 'palavra-chave2'],
    'OUTRA_ACAO': ['palavra-chave3'],
}
```

### Adicionar Palavras-chave de Impacto

```python
self.palavras_impacto_negativo.append('sua_palavra_chave')
self.palavras_impacto_positivo.append('sua_palavra_chave')
```

---

## 📚 RECURSOS COMPLEMENTARES

### Assistentes IA Recomendados

1. **ChatGPT Plus** (OpenAI)
   - Melhor para análise completa
   - Suporta análise financeira

2. **Claude 3.5 Sonnet** (Anthropic)
   - Excelente para contexto longo
   - Análise detalhada

3. **Gemini Advanced** (Google)
   - Acesso a dados em tempo real
   - Integração com Google Finance

### Dicas para Melhor Análise

✓ Use o prompt completo sem alterações
✓ Adicione notícias recentes importantes
✓ Mencione seu horizonte de investimento
✓ Informe seu perfil de risco (conservador/moderado/agressivo)
✓ Peça cenários: otimista, realista e pessimista

---

## ✅ CHECKLIST DE USO

- [ ] Abra "🤖 Assistente IA"
- [ ] Copie o prompt gerado
- [ ] Acesse um assistente de IA (ChatGPT, Claude, etc)
- [ ] Cole o prompt
- [ ] Peça análise detalhada
- [ ] Use as recomendações como base (não como verdade absoluta)
- [ ] Cheque "📰 Notícias" semanalmente
- [ ] Rebalanceie conforme necessário

---

## ⚠️ AVISO IMPORTANTE

Este sistema é uma **ferramenta de suporte**, não substitui aconselhamento profissional.

- **Sempre** faça sua própria pesquisa
- **Consulte** um consultor financeiro
- **Diversifique** seu portfólio
- **Não** invista mais do que pode perder
- Resultados passados ≠ resultados futuros

---

**Status**: ✅ IMPLEMENTADO E PRONTO PARA USO
**Última Atualização**: 23/11/2025
