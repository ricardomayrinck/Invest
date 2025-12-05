"""
Analisador de Notícias para Ativos Brasileiros
Busca notícias de múltiplas fontes e analisa impacto em ativos
"""

import requests
import json
from datetime import datetime, timedelta
from typing import List, Dict
import re


class AnalisadorNoticias:
    """Busca e analisa notícias com impacto em ativos"""
    
    def __init__(self):
        self.cache_noticias = {}
        self.cache_valid_hours = 6
        
        # Mapeamento de ativos para palavras-chave
        self.ativos_keywords = {
            'VALE3': {
                'nomes': ['Vale S.A.', 'Vale', 'VALE'],
                'palavras': ['minério', 'ferro', 'commodities', 'mineração', 'produção', 'M&A']
            },
            'BBDC4': {
                'nomes': ['Bradesco', 'BBDC'],
                'palavras': ['banco', 'crédito', 'financeiro', 'empréstimo', 'fusão']
            },
            'ITUB4': {
                'nomes': ['Itaú', 'Itaú Unibanco', 'ITUB'],
                'palavras': ['banco', 'crédito', 'financeiro', 'operações']
            },
            'PETR4': {
                'nomes': ['Petrobras', 'Petrobrás', 'PETR'],
                'palavras': ['petróleo', 'gás', 'energia', 'combustível', 'produção']
            },
            'JBSS3': {
                'nomes': ['JBS', 'JBS S.A.'],
                'palavras': ['carne', 'proteína', 'alimentos', 'exportação', 'frigorífico']
            },
            'WEGE3': {
                'nomes': ['Weg', 'WEG S.A.'],
                'palavras': ['motor', 'eletromecânico', 'energia', 'exportação']
            },
            'RAIL3': {
                'nomes': ['Rumo', 'Rumo Logística'],
                'palavras': ['ferrovias', 'transporte', 'logística', 'carga']
            }
        }
        
        # Indicadores de impacto
        self.impactos_negativos = {
            'crítico': ['fraude', 'investigação criminal', 'prisão', 'confisco', 'bankruptcy'],
            'alto': ['demissão em massa', 'fechamento de fábrica', 'recall', 'sancão', 'multa pesada'],
            'médio': ['investigação', 'queda de demanda', 'perda de contrato', 'acidente'],
            'baixo': ['atraso', 'aviso do regulador', 'mudança de liderança']
        }
        
        self.impactos_positivos = {
            'crítico': ['aquisição', 'fusão estratégica', 'novo mercado grande', 'inovação disruptiva'],
            'alto': ['novo contrato grande', 'expansão significativa', 'aprovação regulatória', 'IPO'],
            'médio': ['novo produto', 'parceria estratégica', 'aumento de produção'],
            'baixo': ['promoção executiva', 'investimento em pesquisa']
        }
    
    def buscar_noticias_google_news(self, termo_busca: str, limite=10) -> List[Dict]:
        """
        Busca notícias no Google News (sem API key necessária)
        Retorna lista de notícias relevantes
        """
        try:
            # Nota: Esta é uma abordagem simplificada
            # Em produção, usar: NewsAPI, Alpha Vantage ou Finnhub
            url = f"https://news.google.com/rss/search?q={termo_busca}&hl=pt-BR&gl=BR"
            
            # Attempt to fetch (pode não funcionar sem parser RSS específico)
            # Para esta implementação, retornaremos dados simulados
            return self._noticias_simuladas(termo_busca)
        except Exception as e:
            print(f"Erro ao buscar notícias: {e}")
            return []
    
    def _noticias_simuladas(self, termo: str) -> List[Dict]:
        """Retorna notícias simuladas para demonstração"""
        return [
            {
                'titulo': f'Notícia relevante sobre {termo} em alta',
                'fonte': 'Valor Econômico',
                'data': datetime.now() - timedelta(hours=2),
                'resumo': f'Desenvolvimento significativo envolvendo {termo}...',
                'url': f'https://valor.globo.com/{termo}',
                'confiabilidade': 'alta'
            }
        ]
    
    def analisar_noticia_para_ativo(self, noticia: Dict, ativo: str) -> Dict:
        """
        Analisa uma notícia para ver impacto específico em um ativo
        Retorna score de impacto e direção (positivo/negativo)
        """
        titulo = noticia.get('titulo', '').lower()
        resumo = noticia.get('resumo', '').lower()
        texto_completo = f"{titulo} {resumo}".lower()
        
        # Verificar se notícia é relevante para o ativo
        keywords = self.ativos_keywords.get(ativo, {})
        
        relevancia = 0
        for nome in keywords.get('nomes', []):
            if nome.lower() in texto_completo:
                relevancia += 3
        
        for palavra in keywords.get('palavras', []):
            if palavra.lower() in texto_completo:
                relevancia += 1
        
        if relevancia == 0:
            return None
        
        # Analisar sentimento
        impacto_negativo = self._detectar_impacto(texto_completo, self.impactos_negativos)
        impacto_positivo = self._detectar_impacto(texto_completo, self.impactos_positivos)
        
        if impacto_negativo:
            sentimento = 'negativo'
            severidade = impacto_negativo
            score = self._score_severidade(impacto_negativo)
        elif impacto_positivo:
            sentimento = 'positivo'
            severidade = impacto_positivo
            score = self._score_severidade(impacto_positivo)
        else:
            sentimento = 'neutro'
            severidade = 'baixo'
            score = 30
        
        return {
            'ativo': ativo,
            'titulo': noticia.get('titulo', ''),
            'fonte': noticia.get('fonte', ''),
            'data': noticia.get('data', datetime.now()),
            'sentimento': sentimento,
            'severidade': severidade,
            'score_impacto': score,
            'relevancia': relevancia,
            'recomendacao': self._gerar_recomendacao(ativo, sentimento, score)
        }
    
    def _detectar_impacto(self, texto: str, impactos_dict: Dict) -> str:
        """Detecta severidade de impacto no texto"""
        for severidade, palavras in impactos_dict.items():
            for palavra in palavras:
                if palavra.lower() in texto:
                    return severidade
        return None
    
    def _score_severidade(self, severidade: str) -> float:
        """Converte severidade em score (0-100)"""
        scores = {'crítico': 95, 'alto': 75, 'médio': 50, 'baixo': 25}
        return scores.get(severidade, 25)
    
    def _gerar_recomendacao(self, ativo: str, sentimento: str, score: float) -> str:
        """Gera recomendação baseada na análise"""
        if score >= 75:
            if sentimento == 'negativo':
                return f"⚠️ AVALIAR VENDA - Notícia negativa significativa"
            else:
                return f"✓ CONSIDERAR COMPRA - Notícia positiva significativa"
        elif score >= 50:
            if sentimento == 'negativo':
                return "📊 MONITORAR - Possível pressão de preço"
            else:
                return "📈 ACOMPANHAR - Potencial de valorização"
        else:
            return "◇ NEUTRO - Monitorar desenvolvimentos futuros"
    
    def analisar_carteira(self, ativos: List[str]) -> Dict:
        """
        Análise completa: busca notícias para cada ativo da carteira
        Retorna resumo de impactos por ativo
        """
        resultado = {
            'timestamp': datetime.now().isoformat(),
            'ativos_analisados': ativos,
            'noticias_encontradas': {},
            'resumo_risco': 'MODERADO',
            'alertas_criticos': [],
            'oportunidades': []
        }
        
        for ativo in ativos:
            # Buscar notícias para cada ativo
            noticias = self.buscar_noticias_google_news(ativo, limite=5)
            
            analises = []
            for noticia in noticias:
                analise = self.analisar_noticia_para_ativo(noticia, ativo)
                if analise:
                    analises.append(analise)
                    
                    # Registrar alertas críticos
                    if analise['score_impacto'] >= 75:
                        if analise['sentimento'] == 'negativo':
                            resultado['alertas_criticos'].append({
                                'ativo': ativo,
                                'tipo': 'Risco',
                                'titulo': analise['titulo'],
                                'severidade': analise['severidade']
                            })
                        else:
                            resultado['oportunidades'].append({
                                'ativo': ativo,
                                'tipo': 'Oportunidade',
                                'titulo': analise['titulo'],
                                'severidade': analise['severidade']
                            })
            
            resultado['noticias_encontradas'][ativo] = analises
        
        # Calcular risco geral
        if resultado['alertas_criticos']:
            resultado['resumo_risco'] = 'ALTO'
        elif len(resultado['noticias_encontradas']) > 2:
            resultado['resumo_risco'] = 'MODERADO-ALTO'
        
        return resultado


# Instância global
analisador_noticias = AnalisadorNoticias()


if __name__ == '__main__':
    analisador = AnalisadorNoticias()
    
    print("=" * 70)
    print("ANALISADOR DE NOTÍCIAS")
    print("=" * 70)
    
    # Analisar carteira exemplo
    carteira = ['VALE3', 'PETR4', 'BBDC4']
    print(f"\nAnalisando carteira: {carteira}")
    
    resultado = analisador.analisar_carteira(carteira)
    
    print(f"\n📊 Risco Geral: {resultado['resumo_risco']}")
    
    if resultado['alertas_criticos']:
        print(f"\n⚠️ ALERTAS CRÍTICOS ({len(resultado['alertas_criticos'])}):")
        for alerta in resultado['alertas_criticos']:
            print(f"   • {alerta['ativo']}: {alerta['titulo'][:50]}...")
    
    if resultado['oportunidades']:
        print(f"\n✓ OPORTUNIDADES ({len(resultado['oportunidades'])}):")
        for oportunidade in resultado['oportunidades']:
            print(f"   • {oportunidade['ativo']}: {oportunidade['titulo'][:50]}...")
