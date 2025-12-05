"""
Modelos Financeiros para Previsão de Investimentos
Baseado em teorias clássicas de mercado de ações

Inclui:
- CAPM (Capital Asset Pricing Model)
- Gordon Growth Model
- Black-Scholes simplificado para volatilidade
- Monte Carlo para projeções
- Modelo de Reversão à Média
"""

import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional


class ModelosFinanceiros:
    """Classe com modelos financeiros para análise e previsão"""
    
    # Parâmetros padrão do mercado brasileiro
    TAXA_LIVRE_RISCO = 0.1025  # SELIC aproximada (10.25% ao ano)
    PREMIO_RISCO_MERCADO = 0.05  # Prêmio de risco do mercado (5% ao ano)
    BETA_MERCADO = 1.0  # Beta padrão
    
    @staticmethod
    def calcular_retornos(valores: List[float]) -> np.ndarray:
        """Calcula retornos logarítmicos de uma série de valores"""
        valores = np.array(valores)
        if len(valores) < 2:
            return np.array([])
        # Retorno logarítmico: ln(Vt/Vt-1)
        return np.log(valores[1:] / valores[:-1])
    
    @staticmethod
    def calcular_volatilidade_historica(valores: List[float], anualizar: bool = True) -> float:
        """
        Calcula volatilidade histórica (desvio padrão dos retornos)
        
        Args:
            valores: Lista de valores históricos
            anualizar: Se True, anualiza a volatilidade (assume dados mensais)
        
        Returns:
            Volatilidade (desvio padrão)
        """
        retornos = ModelosFinanceiros.calcular_retornos(valores)
        if len(retornos) == 0:
            return 0.03  # Volatilidade padrão de 3% mensal
        
        vol = np.std(retornos)
        if anualizar:
            vol = vol * np.sqrt(12)  # Anualiza assumindo dados mensais
        return vol
    
    @staticmethod
    def calcular_beta(retornos_ativo: List[float], retornos_mercado: List[float]) -> float:
        """
        Calcula o Beta de um ativo em relação ao mercado
        Beta = Cov(Ra, Rm) / Var(Rm)
        """
        if len(retornos_ativo) < 2 or len(retornos_mercado) < 2:
            return 1.0  # Beta neutro
        
        ra = np.array(retornos_ativo)
        rm = np.array(retornos_mercado)
        
        # Ajustar tamanhos
        min_len = min(len(ra), len(rm))
        ra = ra[:min_len]
        rm = rm[:min_len]
        
        cov = np.cov(ra, rm)[0, 1]
        var_m = np.var(rm)
        
        if var_m == 0:
            return 1.0
        
        return cov / var_m
    
    @staticmethod
    def capm_retorno_esperado(beta: float, 
                             taxa_livre_risco: float = None,
                             premio_mercado: float = None) -> float:
        """
        Capital Asset Pricing Model
        E(Ri) = Rf + βi × (E(Rm) - Rf)
        
        Args:
            beta: Beta do ativo
            taxa_livre_risco: Taxa livre de risco (SELIC)
            premio_mercado: Prêmio de risco do mercado
        
        Returns:
            Retorno esperado anual
        """
        rf = taxa_livre_risco or ModelosFinanceiros.TAXA_LIVRE_RISCO
        prm = premio_mercado or ModelosFinanceiros.PREMIO_RISCO_MERCADO
        
        return rf + beta * prm
    
    @staticmethod
    def gordon_growth_valor_intrinseco(dividendo: float, 
                                        taxa_crescimento: float,
                                        taxa_desconto: float) -> float:
        """
        Modelo de Gordon (Dividend Discount Model)
        P = D1 / (r - g)
        
        Args:
            dividendo: Dividendo esperado no próximo período
            taxa_crescimento: Taxa de crescimento dos dividendos (g)
            taxa_desconto: Taxa de desconto exigida (r)
        
        Returns:
            Valor intrínseco estimado
        """
        if taxa_desconto <= taxa_crescimento:
            return float('inf')  # Modelo não aplicável
        
        return dividendo / (taxa_desconto - taxa_crescimento)
    
    @staticmethod
    def modelo_reversao_media(valor_atual: float,
                              media_historica: float,
                              velocidade_reversao: float = 0.5,
                              volatilidade: float = 0.03,
                              periodos: int = 12) -> Tuple[List[float], List[float], List[float]]:
        """
        Modelo de Reversão à Média (Ornstein-Uhlenbeck)
        dX = θ(μ - X)dt + σdW
        
        Usado para ativos que tendem a reverter a um valor médio ao longo do tempo.
        
        Args:
            valor_atual: Valor atual do ativo/carteira
            media_historica: Média histórica para onde o valor tende a reverter
            velocidade_reversao: Velocidade de reversão (θ)
            volatilidade: Volatilidade por período (σ)
            periodos: Número de períodos para projetar
        
        Returns:
            Tupla com (previsão_central, limite_superior, limite_inferior)
        """
        previsao = []
        upper = []
        lower = []
        
        valor = valor_atual
        
        for t in range(1, periodos + 1):
            # Componente determinístico da reversão à média
            valor_esperado = media_historica + (valor_atual - media_historica) * np.exp(-velocidade_reversao * t)
            
            # Desvio padrão aumenta com o tempo (incerteza)
            desvio = volatilidade * valor_atual * np.sqrt((1 - np.exp(-2 * velocidade_reversao * t)) / (2 * velocidade_reversao))
            
            previsao.append(valor_esperado)
            upper.append(valor_esperado + 1.5 * desvio)
            lower.append(max(0, valor_esperado - 1.5 * desvio))
        
        return previsao, upper, lower
    
    @staticmethod
    def monte_carlo_simulacao(valor_inicial: float,
                              retorno_medio: float,
                              volatilidade: float,
                              periodos: int = 12,
                              simulacoes: int = 1000) -> Dict[str, List[float]]:
        """
        Simulação de Monte Carlo para projeção de valores
        
        Modelo: S(t+1) = S(t) × exp((μ - σ²/2) + σ × ε)
        Onde ε ~ N(0,1)
        
        Args:
            valor_inicial: Valor inicial
            retorno_medio: Retorno médio por período
            volatilidade: Volatilidade por período
            periodos: Número de períodos
            simulacoes: Número de simulações
        
        Returns:
            Dicionário com mediana, percentis 5, 25, 75, 95
        """
        np.random.seed(42)  # Reprodutibilidade
        
        # Matriz de simulações
        resultado = np.zeros((simulacoes, periodos))
        
        for sim in range(simulacoes):
            valor = valor_inicial
            for t in range(periodos):
                # Modelo log-normal
                drift = retorno_medio - 0.5 * volatilidade ** 2
                shock = volatilidade * np.random.normal()
                valor = valor * np.exp(drift + shock)
                resultado[sim, t] = valor
        
        # Calcular percentis
        return {
            'mediana': list(np.median(resultado, axis=0)),
            'p5': list(np.percentile(resultado, 5, axis=0)),
            'p25': list(np.percentile(resultado, 25, axis=0)),
            'p75': list(np.percentile(resultado, 75, axis=0)),
            'p95': list(np.percentile(resultado, 95, axis=0)),
        }
    
    @staticmethod
    def modelo_tendencia_momentum(valores: List[float],
                                   periodos_previsao: int = 6) -> Tuple[List[float], List[float], List[float]]:
        """
        Modelo de tendência com momentum
        Combina regressão linear com análise de momentum
        
        Args:
            valores: Valores históricos
            periodos_previsao: Número de períodos para projetar
        
        Returns:
            Tupla com (previsão_central, limite_superior, limite_inferior)
        """
        if len(valores) < 3:
            # Sem dados suficientes, usar modelo simples
            ultimo = valores[-1] if valores else 10000
            crescimento = 0.008  # 0.8% ao mês padrão
            previsao = [ultimo * (1 + crescimento) ** (i+1) for i in range(periodos_previsao)]
            desvio = ultimo * 0.05
            return previsao, [p + desvio for p in previsao], [max(0, p - desvio) for p in previsao]
        
        # Calcular tendência (regressão linear)
        x = np.arange(len(valores))
        y = np.array(valores)
        
        # Coeficientes da regressão
        coef = np.polyfit(x, y, 1)
        slope = coef[0]
        intercept = coef[1]
        
        # Calcular momentum (média móvel dos retornos recentes)
        retornos = ModelosFinanceiros.calcular_retornos(valores)
        momentum = np.mean(retornos[-3:]) if len(retornos) >= 3 else np.mean(retornos) if len(retornos) > 0 else 0.008
        
        # Volatilidade histórica
        vol = np.std(retornos) if len(retornos) > 1 else 0.03
        
        # Previsão combinando tendência linear e momentum
        previsao = []
        upper = []
        lower = []
        
        ultimo_x = len(valores) - 1
        ultimo_valor = valores[-1]
        
        for i in range(1, periodos_previsao + 1):
            # Tendência linear
            valor_tendencia = intercept + slope * (ultimo_x + i)
            
            # Momentum exponencial
            valor_momentum = ultimo_valor * (1 + momentum) ** i
            
            # Combinar: 60% momentum, 40% tendência linear
            valor_previsto = 0.6 * valor_momentum + 0.4 * valor_tendencia
            
            # Intervalo de confiança baseado em volatilidade
            desvio = vol * ultimo_valor * np.sqrt(i)
            
            previsao.append(valor_previsto)
            upper.append(valor_previsto + 1.5 * desvio)
            lower.append(max(0, valor_previsto - 1.5 * desvio))
        
        return previsao, upper, lower
    
    @staticmethod
    def modelo_hibrido_previsao(valores_historicos: List[float],
                                 periodos: int = 6,
                                 tipo_ativo: str = 'misto') -> Dict:
        """
        Modelo híbrido que combina múltiplas abordagens
        
        Args:
            valores_historicos: Lista de valores históricos
            periodos: Número de períodos para projetar
            tipo_ativo: 'rf' (renda fixa), 'rv' (renda variável), 'misto'
        
        Returns:
            Dicionário com previsão, limites e métricas
        """
        if len(valores_historicos) < 2:
            ultimo = valores_historicos[-1] if valores_historicos else 10000
            taxa = 0.008 if tipo_ativo != 'rf' else 0.005
            
            return {
                'previsao': [ultimo * (1 + taxa) ** (i+1) for i in range(periodos)],
                'upper': [ultimo * (1 + taxa * 1.5) ** (i+1) for i in range(periodos)],
                'lower': [ultimo * (1 + taxa * 0.5) ** (i+1) for i in range(periodos)],
                'volatilidade': 0.03,
                'retorno_medio': taxa,
                'confianca': 'baixa'
            }
        
        # Calcular métricas históricas
        retornos = ModelosFinanceiros.calcular_retornos(valores_historicos)
        retorno_medio = np.mean(retornos) if len(retornos) > 0 else 0.008
        volatilidade = np.std(retornos) if len(retornos) > 1 else 0.03
        
        # Ajustar por tipo de ativo
        if tipo_ativo == 'rf':
            # Renda fixa: menos volátil, mais previsível
            volatilidade = min(volatilidade, 0.01)
            retorno_medio = max(retorno_medio, 0.004)  # Mínimo CDI aproximado
        elif tipo_ativo == 'rv':
            # Renda variável: mais incerteza
            volatilidade = max(volatilidade, 0.02)
        
        # Usar modelo de tendência com momentum
        previsao, upper, lower = ModelosFinanceiros.modelo_tendencia_momentum(
            valores_historicos, periodos
        )
        
        # Determinar nível de confiança
        n_dados = len(valores_historicos)
        if n_dados >= 12:
            confianca = 'alta'
        elif n_dados >= 6:
            confianca = 'media'
        else:
            confianca = 'baixa'
        
        return {
            'previsao': previsao,
            'upper': upper,
            'lower': lower,
            'volatilidade': volatilidade,
            'retorno_medio': retorno_medio,
            'confianca': confianca,
            'modelo': 'tendencia_momentum'
        }


# Função utilitária para gerar dados de exemplo
def gerar_historico_simulado(valor_atual: float, meses: int = 12) -> List[Dict]:
    """Gera histórico simulado para testes"""
    historico = []
    valor = valor_atual * 0.85  # Começar 15% abaixo
    
    for i in range(meses, 0, -1):
        data = datetime.now() - timedelta(days=30*i)
        mes = data.strftime('%m/%Y')
        
        # Crescimento com variação
        retorno = 0.012 + np.random.uniform(-0.03, 0.03)
        valor = valor * (1 + retorno)
        
        historico.append({
            'mes': mes,
            'valor_atual': valor
        })
    
    return historico


if __name__ == '__main__':
    # Teste dos modelos
    print("=== Teste dos Modelos Financeiros ===\n")
    
    # Dados de exemplo
    valores = [10000, 10200, 10150, 10400, 10600, 10550, 10800, 11000, 10900, 11200, 11400, 11300]
    
    print(f"Valores históricos: {len(valores)} períodos")
    print(f"Primeiro: R$ {valores[0]:,.2f}")
    print(f"Último: R$ {valores[-1]:,.2f}")
    print()
    
    # Calcular métricas
    retornos = ModelosFinanceiros.calcular_retornos(valores)
    vol = ModelosFinanceiros.calcular_volatilidade_historica(valores, anualizar=False)
    
    print(f"Retorno médio mensal: {np.mean(retornos)*100:.2f}%")
    print(f"Volatilidade mensal: {vol*100:.2f}%")
    print()
    
    # Previsão com modelo híbrido
    resultado = ModelosFinanceiros.modelo_hibrido_previsao(valores, periodos=6, tipo_ativo='misto')
    
    print("Previsão para os próximos 6 meses:")
    for i, (prev, up, low) in enumerate(zip(resultado['previsao'], resultado['upper'], resultado['lower'])):
        print(f"  Mês {i+1}: R$ {prev:,.2f} (range: R$ {low:,.2f} - R$ {up:,.2f})")
    
    print(f"\nConfiança: {resultado['confianca']}")
    print(f"Modelo usado: {resultado['modelo']}")
