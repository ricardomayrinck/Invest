"""
Exemplos de Prompts para Assistente IA
Use estes exemplos para pedir análises específicas ao seu assistente IA
"""

# ============================================================================
# EXEMPLO 1: ANÁLISE GERAL DA CARTEIRA
# ============================================================================

PROMPT_ANALISE_GERAL = """
Você é um especialista em investimentos brasileiros. Analise minha carteira com base no prompt anterior.

Forneça:
1. Análise por ativo (risco/oportunidade)
2. Nível de diversificação
3. Exposição a setores
4. Recomendações de compra/venda/manter
5. Sugestões de rebalanceamento
6. Timeframe para ver retornos

Seja específico e quantifique quando possível.
"""

# ============================================================================
# EXEMPLO 2: ANÁLISE DE RISCO
# ============================================================================

PROMPT_ANALISE_RISCO = """
Analisando minha carteira, identifique:

1. RISCOS SISTÊMICOS:
   - Concentração geográfica
   - Concentração setorial
   - Concentração em ativos específicos

2. RISCOS ESPECÍFICOS POR ATIVO:
   - Risco regulatório
   - Risco político
   - Risco de negócio

3. CENÁRIOS DE CRISE:
   - Se houver recessão de 10%
   - Se houver inflação de 15%
   - Se houver câmbio em 6 reais
   - Se houver geopolítica intensificada

4. RECOMENDAÇÕES DE HEDGE:
   - Como proteger a carteira
   - Ativos defensivos para adicionar
   - Ordens de stop loss recomendadas

Quantifique perdas esperadas em cada cenário.
"""

# ============================================================================
# EXEMPLO 3: OPORTUNIDADES DE CRESCIMENTO
# ============================================================================

PROMPT_OPORTUNIDADES = """
Considerando minha carteira atual, identifique OPORTUNIDADES para crescimento:

1. ATIVOS PARA ADICIONAR:
   - Que aumentariam retorno esperado
   - Sem aumentar risco excessivamente
   - Com potencial de 15%+ em 6 meses

2. REBALANCEAMENTO RECOMENDADO:
   - Quanto vender/comprar de cada ativo
   - Novo allocation sugerida
   - Justificativa

3. TESES DE INVESTIMENTO:
   - Quais setores estão em alta
   - Quais ativos têm catalisadores
   - Quais têm avaliação atrativa

4. TIMING:
   - Melhor momento para aportes
   - Ativos em preço bom agora
   - Ativos a aguardar queda

Use dados de mercado atuais quando possível.
"""

# ============================================================================
# EXEMPLO 4: ANÁLISE DE SENTIMENTO DE MERCADO
# ============================================================================

PROMPT_SENTIMENTO_MERCADO = """
Faça uma análise de SENTIMENTO DE MERCADO considerando:

1. INDICADORES MACROECONÔMICOS:
   - SELIC atual e esperada
   - Inflação e expectativa
   - Câmbio e volatilidade
   - PIB e ciclo econômico

2. SENTIMENTO DO MERCADO:
   - Ibovespa: em qual fase do ciclo?
   - Dólar: tendência?
   - Setores: quais em favor/desfavor?
   - Índice de risco país: alto/baixo?

3. IMPACTO NA MINHA CARTEIRA:
   - Como beneficia/prejudica cada ativo
   - Qual é o "trade" principal agora?
   - Quais ativos são contra o fluxo?

4. RECOMENDAÇÕES:
   - Aumentar/reduzir exposição a renda variável?
   - Mover para defensivos temporariamente?
   - Esperar consolidação antes de aportes?

Cite indicadores específicos (SELIC, CDS, etc).
"""

# ============================================================================
# EXEMPLO 5: ANÁLISE DE NOTÍCIA ESPECÍFICA
# ============================================================================

PROMPT_NOTICIA_ESPECIFICA = """
Uma notícia recente afeta minha carteira:

[INSIRA AQUI O TÍTULO E RESUMO DA NOTÍCIA]

Analise:

1. IMPACTO POR ATIVO:
   - Quais ativos são afetados
   - Como (positivo/negativo)
   - Quão significativo (%)

2. TIMEFRAME:
   - Quando veremos o impacto
   - Será temporário ou permanente
   - Qual é o pior cenário

3. AÇÕES RECOMENDADAS:
   - Vender, comprar ou manter
   - Quanto esperar antes de agir
   - Que outras notícias monitorar

4. OPORTUNIDADES:
   - Há oportunidade de compra
   - De venda com lucro
   - De arbitragem entre ativos

Seja específico sobre timing e magnitude de impacto.
"""

# ============================================================================
# EXEMPLO 6: CONSTRUÇÃO DE CENÁRIOS
# ============================================================================

PROMPT_CENARIOS = """
Crie 3 CENÁRIOS para minha carteira nos próximos 12 meses:

CENÁRIO 1: OTIMISTA
├─ Condições econômicas:
│  - SELIC cai para 9%
│  - Inflação sob controle (5%)
│  - Câmbio em 4,80
│  - Crescimento PIB de 3%
├─ Performance esperada:
│  - Cada ativo sobe quanto?
│  - Patrimônio cresce para?
│  - Qual é o ganho % total?
└─ Probabilidade: __%

CENÁRIO 2: REALISTA
├─ Condições econômicas:
│  - SELIC em 11%
│  - Inflação em 6,5%
│  - Câmbio em 5,20
│  - Crescimento PIB de 2%
├─ Performance esperada:
│  - Cada ativo sobe/desce quanto?
│  - Patrimônio vai para?
│  - Qual é o ganho % total?
└─ Probabilidade: __%

CENÁRIO 3: PESSIMISTA
├─ Condições econômicas:
│  - SELIC sobe para 14%
│  - Inflação de 10%
│  - Câmbio em 6,50
│  - Recessão de -2%
├─ Performance esperada:
│  - Cada ativo cai quanto?
│  - Patrimônio cai para?
│  - Qual é a perda % total?
└─ Probabilidade: __%

Para cada cenário, sugira ajustes na carteira.
"""

# ============================================================================
# EXEMPLO 7: RECOMENDAÇÕES ACIONÁVEIS
# ============================================================================

PROMPT_ACOES_CONCRETAS = """
Baseado na análise da minha carteira, forneça AÇÕES CONCRETAS e específicas:

Para esta SEMANA:
□ Ação 1: _________________ → Motivo: _________________
□ Ação 2: _________________ → Motivo: _________________
□ Ação 3: _________________ → Motivo: _________________

Para este MÊS:
□ Monitorar: _________________ → Gatilho: _________________
□ Avaliar: _________________ → Gatilho: _________________
□ Revisar: _________________ → Gatilho: _________________

Para este TRIMESTRE:
□ Objetivo: _________________ → Meta: _________________
□ Rebalanceamento: _________ → Quando: _________________
□ Compra: _________________ → Preço alvo: _________________

Para este ANO:
□ Meta de rentabilidade: __%
□ Aporte planejado: R$ _______
□ Novos ativos a estudar: __________

Seja extremamente específico. Use números concretos.
Inclua preços-alvo e datas.
"""

# ============================================================================
# EXEMPLO 8: ANÁLISE COMPARATIVA
# ============================================================================

PROMPT_COMPARACAO = """
Compare minha carteira com:

1. IBOVESPA:
   - Meu retorno esperado vs Ibov
   - Meu risco vs Ibov
   - Devo seguir mais o índice?

2. CARTEIRA DEFENSIVA PADRÃO (60% RF, 40% RV):
   - Meu retorno vs essa carteira
   - Meu risco vs essa carteira
   - Vale investir em ações?

3. CARTEIRA AGRESSIVA PADRÃO (80% RV, 20% RF):
   - Meu retorno vs essa carteira
   - Meu risco vs essa carteira
   - Estou arriscando o suficiente?

4. PEERS (PROFISSIONAIS COM CARTEIRAS SIMILARES):
   - Como eu me comparo
   - O que eles fazem diferente
   - O que posso aprender

Sugira ajustes para superar benchmarks apropriados.
"""

# ============================================================================
# EXEMPLO 9: DUE DILIGENCE EM ATIVO ESPECÍFICO
# ============================================================================

PROMPT_DUE_DILIGENCE = """
Faça due diligence em [INSERIR ATIVO]:

1. FUNDAMENTALS:
   ├─ Múltiplos (P/L, P/B, EV/EBITDA)
   ├─ Crescimento esperado
   ├─ Dividendos e payout
   ├─ Dívida e solvência
   └─ Fluxo de caixa

2. COMPETITIVA:
   ├─ Posição no mercado
   ├─ Concorrentes
   ├─ Moat (vantagem competitiva)
   └─ Tendência do setor

3. RISCOS:
   ├─ Regulatório
   ├─ Competitivo
   ├─ De negócio
   └─ Geopolítico

4. CATALISTAS:
   ├─ Próximos 6 meses
   ├─ Próximo 1-2 anos
   ├─ Longo prazo
   └─ Riscos existenciais

5. VALUATION:
   ├─ Preço justo
   ├─ Preço alvo em 12m
   ├─ Upside/downside
   └─ Margem de segurança

RECOMENDAÇÃO FINAL: COMPRAR/MANTER/VENDER/ESTUDAR
"""

# ============================================================================
# EXEMPLO 10: SIMULAÇÃO DE PORTFÓLIO
# ============================================================================

PROMPT_SIMULACAO = """
Simule como minha carteira performaria em HISTÓRICOS cenários:

1. 2008 (CRISE FINANCEIRA GLOBAL):
   └─ Perderia quanto? Quanto tempo para recuperar?

2. 2020 (COVID):
   └─ Perderia quanto? Quanto tempo para recuperar?

3. 2023 (ALTAS DE TAXA):
   └─ Como teria se comportado? Por quê?

4. SE HOUVESSE CÂMBIO A 10 REAIS:
   └─ Qual seria o impacto? Quais ativos sofrem?

5. SE HOUVESSE RECESSÃO DE 20% NO IBOV:
   └─ Minha carteira caíra quanto?

Depois, sugira como PROTEGER a carteira desses cenários.
"""

# ============================================================================
# INSTRUÇÕES GERAIS
# ============================================================================

INSTRUCOES = """
COMO USAR ESTES EXEMPLOS:

1. Escolha um exemplo acima
2. Cole o PROMPT no seu assistente de IA (ChatGPT, Claude, etc)
3. Antes do prompt, INCLUA o prompt principal da sua carteira
4. Aguarde a análise completa
5. USE COMO FERRAMENTA DE SUPORTE (não como verdade absoluta)
6. Combine análises de múltiplos IAs para validação
7. Sempre faça sua própria pesquisa antes de agir

ASSISTENTES RECOMENDADOS:
✓ ChatGPT Plus (openai.com) - Melhor para análise financeira
✓ Claude 3.5 Sonnet (claude.ai) - Excelente para contexto longo
✓ Gemini Advanced (gemini.google.com) - Acesso a dados em tempo real

DICAS:
• Seja específico nos prompts
• Forneça números e contexto completo
• Peça formato de resposta estruturado
• Combine múltiplas análises
• Sempre inclua timeframe esperado
• Quantifique riscos e oportunidades

⚠️  AVISO: Análises de IA são ferramentas de SUPORTE apenas
   Não substitui análise profissional ou consultor
   Sempre faça sua própria pesquisa
   Não invista mais do que pode perder
"""

if __name__ == '__main__':
    print("EXEMPLOS DE PROMPTS PARA ASSISTENTE IA")
    print("=" * 70)
    print("\nUse os prompts acima para pedir análises específicas ao seu IA favorito")
    print("\nExemplos disponíveis:")
    print("1. PROMPT_ANALISE_GERAL - Análise completa da carteira")
    print("2. PROMPT_ANALISE_RISCO - Identificação de riscos")
    print("3. PROMPT_OPORTUNIDADES - Oportunidades de crescimento")
    print("4. PROMPT_SENTIMENTO_MERCADO - Análise de sentimento")
    print("5. PROMPT_NOTICIA_ESPECIFICA - Análise de notícia")
    print("6. PROMPT_CENARIOS - Construção de cenários")
    print("7. PROMPT_ACOES_CONCRETAS - Ações específicas")
    print("8. PROMPT_COMPARACAO - Análise comparativa")
    print("9. PROMPT_DUE_DILIGENCE - Análise profunda de ativo")
    print("10. PROMPT_SIMULACAO - Simulação de cenários históricos")
    print("\n" + INSTRUCOES)
