"""
Módulo de Métricas de Investimentos
Cálculos de rentabilidade, risco e performance para RF e RV
"""

from datetime import datetime, timedelta
from typing import Dict, List, Any
import math


class MetricasInvestimentos:
    """Calcula métricas financeiras para investimentos"""
    
    @staticmethod
    def calcular_rentabilidade_simples(valor_inicial, valor_final):
        """Rentabilidade percentual simples"""
        if valor_inicial == 0:
            return 0.0
        return ((valor_final - valor_inicial) / valor_inicial) * 100
    
    @staticmethod
    def calcular_rentabilidade_anualizada(valor_inicial, valor_final, dias):
        """Rentabilidade anualizada (considerando dias úteis)"""
        if valor_inicial == 0 or dias == 0:
            return 0.0
        
        rentabilidade = (valor_final / valor_inicial)
        return (math.pow(rentabilidade, 252 / dias) - 1) * 100
    
    @staticmethod
    def calcular_cdi_acumulado(taxa_cdi_anual, dias):
        """Calcula CDI acumulado no período"""
        # CDI diário a partir do anual
        cdi_diario = math.pow(1 + (taxa_cdi_anual / 100), 1/252) - 1
        return (math.pow(1 + cdi_diario, dias) - 1) * 100
    
    @staticmethod
    def calcular_percentual_cdi(rentabilidade, cdi_acumulado):
        """Calcula % do CDI"""
        if cdi_acumulado == 0:
            return 0.0
        return (rentabilidade / cdi_acumulado) * 100
    
    @staticmethod
    def projecao_rentabilidade_fixa(valor_atual, taxa_anual, meses):
        """Projeção de crescimento para renda fixa"""
        projecao = []
        valor = valor_atual
        taxa_mensal = math.pow(1 + (taxa_anual / 100), 1/12) - 1
        
        for mes in range(meses + 1):
            projecao.append({
                'mes': mes,
                'valor': round(valor, 2),
                'rendimento': round(valor - valor_atual, 2)
            })
            valor *= (1 + taxa_mensal)
        
        return projecao
    
    @staticmethod
    def projecao_aporte_mensal(valor_inicial, aporte_mensal, taxa_anual, meses):
        """Projeção com aportes mensais"""
        projecao = []
        saldo = valor_inicial
        taxa_mensal = math.pow(1 + (taxa_anual / 100), 1/12) - 1
        total_aportado = valor_inicial
        
        for mes in range(meses + 1):
            projecao.append({
                'mes': mes,
                'saldo': round(saldo, 2),
                'total_aportado': round(total_aportado, 2),
                'rendimento': round(saldo - total_aportado, 2)
            })
            
            # Aplicar rendimento e aporte
            saldo *= (1 + taxa_mensal)
            if mes < meses:  # Não aporta no último mês
                saldo += aporte_mensal
                total_aportado += aporte_mensal
        
        return projecao
    
    @staticmethod
    def calcular_dividend_yield(dividendos_12m, preco_atual):
        """Calcula Dividend Yield"""
        if preco_atual == 0:
            return 0.0
        return (dividendos_12m / preco_atual) * 100
    
    @staticmethod
    def calcular_preco_teto(dividendo_anual, yield_desejado):
        """Calcula preço teto para ações baseado em DY"""
        if yield_desejado == 0:
            return 0.0
        return dividendo_anual / (yield_desejado / 100)
    
    @staticmethod
    def calcular_patrimonio_liquido(investimentos: List[Dict[str, Any]]):
        """Calcula patrimônio líquido total"""
        total_investido = sum(inv.get('valor_investido', 0) for inv in investimentos)
        valor_atual = sum(inv.get('valor_atual', 0) for inv in investimentos)
        rentabilidade = MetricasInvestimentos.calcular_rentabilidade_simples(
            total_investido, valor_atual
        )
        
        return {
            'total_investido': total_investido,
            'valor_atual': valor_atual,
            'rendimento': valor_atual - total_investido,
            'rentabilidade_percent': rentabilidade
        }
    
    @staticmethod
    def agrupar_por_tipo(investimentos: List[Dict[str, Any]]):
        """Agrupa investimentos por tipo"""
        grupos = {}
        
        for inv in investimentos:
            tipo = inv.get('tipo', 'Outros')
            if tipo not in grupos:
                grupos[tipo] = {
                    'investimentos': [],
                    'total_investido': 0,
                    'valor_atual': 0,
                    'quantidade': 0
                }
            
            grupos[tipo]['investimentos'].append(inv)
            grupos[tipo]['total_investido'] += inv.get('valor_investido', 0)
            grupos[tipo]['valor_atual'] += inv.get('valor_atual', 0)
            grupos[tipo]['quantidade'] += 1
        
        # Calcular rentabilidade de cada grupo
        for tipo, dados in grupos.items():
            if dados['total_investido'] > 0:
                dados['rentabilidade_percent'] = MetricasInvestimentos.calcular_rentabilidade_simples(
                    dados['total_investido'], dados['valor_atual']
                )
            else:
                dados['rentabilidade_percent'] = 0.0
        
        return grupos
    
    @staticmethod
    def agrupar_por_corretora(investimentos: List[Dict[str, Any]]):
        """Agrupa investimentos por corretora"""
        grupos = {}
        
        for inv in investimentos:
            corretora = inv.get('corretora', 'Não especificada')
            if corretora not in grupos:
                grupos[corretora] = {
                    'investimentos': [],
                    'total_investido': 0,
                    'valor_atual': 0,
                    'quantidade': 0
                }
            
            grupos[corretora]['investimentos'].append(inv)
            grupos[corretora]['total_investido'] += inv.get('valor_investido', 0)
            grupos[corretora]['valor_atual'] += inv.get('valor_atual', 0)
            grupos[corretora]['quantidade'] += 1
        
        for corretora, dados in grupos.items():
            if dados['total_investido'] > 0:
                dados['rentabilidade_percent'] = MetricasInvestimentos.calcular_rentabilidade_simples(
                    dados['total_investido'], dados['valor_atual']
                )
            else:
                dados['rentabilidade_percent'] = 0.0
        
        return grupos
    
    @staticmethod
    def calcular_diversificacao(investimentos: List[Dict[str, Any]]):
        """Calcula índice de diversificação (HHI - Herfindahl-Hirschman Index)"""
        if not investimentos:
            return 0
        
        valor_total = sum(inv.get('valor_atual', 0) for inv in investimentos)
        if valor_total == 0:
            return 0
        
        # HHI: soma dos quadrados das participações percentuais
        hhi = sum(
            math.pow((inv.get('valor_atual', 0) / valor_total) * 100, 2)
            for inv in investimentos
        )
        
        # Normalizar para 0-100 (100 = diversificado, 0 = concentrado)
        # HHI varia de 10000 (tudo em 1) até 10000/n (perfeitamente distribuído)
        n = len(investimentos)
        hhi_max = 10000
        hhi_min = 10000 / n if n > 0 else 10000
        
        if hhi_max == hhi_min:
            return 100
        
        diversificacao = 100 - ((hhi - hhi_min) / (hhi_max - hhi_min)) * 100
        return max(0, min(100, diversificacao))
    
    @staticmethod
    def sugerir_rebalanceamento(investimentos: List[Dict[str, Any]], meta_rf_percent=50):
        """Sugere rebalanceamento entre RF e RV"""
        rf_total = sum(
            inv.get('valor_atual', 0) 
            for inv in investimentos 
            if inv.get('classe', '').lower() in ['renda fixa', 'rf', 'tesouro', 'cdb', 'lci', 'lca']
        )
        
        rv_total = sum(
            inv.get('valor_atual', 0) 
            for inv in investimentos 
            if inv.get('classe', '').lower() in ['renda variável', 'rv', 'ações', 'acoes', 'fii', 'etf']
        )
        
        total = rf_total + rv_total
        if total == 0:
            return None
        
        rf_atual_percent = (rf_total / total) * 100
        rv_atual_percent = (rv_total / total) * 100
        
        diferenca_rf = meta_rf_percent - rf_atual_percent
        diferenca_rv = (100 - meta_rf_percent) - rv_atual_percent
        
        sugestao = {
            'rf_atual': rf_total,
            'rf_atual_percent': rf_atual_percent,
            'rf_meta_percent': meta_rf_percent,
            'rv_atual': rv_total,
            'rv_atual_percent': rv_atual_percent,
            'rv_meta_percent': 100 - meta_rf_percent,
            'rebalancear': abs(diferenca_rf) > 5  # Rebalancear se diferença > 5%
        }
        
        if sugestao['rebalancear']:
            if diferenca_rf > 0:
                sugestao['acao'] = f'Aumentar RF em {abs(diferenca_rf):.1f}%'
                sugestao['valor_mover'] = (abs(diferenca_rf) / 100) * total
            else:
                sugestao['acao'] = f'Aumentar RV em {abs(diferenca_rv):.1f}%'
                sugestao['valor_mover'] = (abs(diferenca_rv) / 100) * total
        else:
            sugestao['acao'] = 'Carteira balanceada'
            sugestao['valor_mover'] = 0
        
        return sugestao


if __name__ == '__main__':
    # Testes
    print("=== Testes de Métricas ===\n")
    
    # Rentabilidade
    print("Rentabilidade simples (1000 -> 1200):", 
          f"{MetricasInvestimentos.calcular_rentabilidade_simples(1000, 1200):.2f}%")
    
    # Projeção
    print("\nProjeção RF (10000, 12% aa, 12 meses):")
    projecao = MetricasInvestimentos.projecao_rentabilidade_fixa(10000, 12, 12)
    print(f"  Início: R$ {projecao[0]['valor']:.2f}")
    print(f"  12 meses: R$ {projecao[-1]['valor']:.2f}")
    print(f"  Rendimento: R$ {projecao[-1]['rendimento']:.2f}")
    
    # Dividend Yield
    print(f"\nDividend Yield (R$ 120/ano, preço R$ 2000): "
          f"{MetricasInvestimentos.calcular_dividend_yield(120, 2000):.2f}%")
