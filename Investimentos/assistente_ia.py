"""
Assistente IA para Análise de Investimentos
Com suporte a análise de notícias e impacto em ativos
"""

import requests
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple


class AssistenteInvestimentos:
    """Assistente IA para análise de investimentos e notícias"""
    
    def __init__(self):
        self.noticias_cache = {}
        self.analises_cache = {}
        self.cache_valido_por = timedelta(hours=6)
        
        # Ativos e palavras-chave associadas
        self.ativos_chave = {
            'VALE3': ['Vale', 'mineração', 'minério de ferro', 'commodities'],
            'BBDC4': ['Bradesco', 'banco', 'crédito', 'financeiro'],
            'ITUB4': ['Itaú', 'banco', 'financeiro', 'crédito'],
            'PETR4': ['Petrobras', 'petróleo', 'energia', 'combustível'],
            'JBSS3': ['JBS', 'carne', 'alimentos', 'proteína'],
            'WEGE3': ['Weg', 'motores', 'eletromecânico', 'energia'],
            'MGLU3': ['Magazine Luiza', 'varejo', 'e-commerce', 'comércio'],
            'LREN3': ['Lojas Renner', 'varejo', 'moda', 'comércio'],
            'GGBR4': ['Gerdau', 'aço', 'siderurgia', 'construção'],
            'RAIL3': ['Rumo', 'logística', 'ferrovias', 'transporte'],
        }
        
        # Palavras-chave de eventos impactantes
        self.palavras_impacto_negativo = [
            'fraude', 'investigação', 'escândalo', 'prejuízo',
            'demissão em massa', 'fechamento', 'bancarrota',
            'sancão', 'multa pesada', 'colapso', 'crise',
            'queda', 'recessão', 'desemprego', 'inflação alta',
            'geopolítica', 'guerra', 'sanção econômica', 'embargo'
        ]
        
        self.palavras_impacto_positivo = [
            'recuperação', 'crescimento', 'lucro', 'expansão',
            'novo contrato', 'fusão', 'aquisição', 'investimento',
            'inovação', 'parceria', 'mercado em alta', 'demanda alta',
            'novo produto', 'aprovação regulatória', 'liberação'
        ]
    
    def buscar_noticias_rss(self, limite=50):
        """
        Busca notícias de fontes de RSS (Yahoo Finance, Google News)
        Nota: Implementação simplificada para demonstração
        Em produção, usar APIs como NewsAPI ou Finnhub
        """
        try:
            # Simulação de busca de notícias
            # Em produção, integraria com APIs reais
            noticias = self._buscar_noticias_simuladas()
            
            # Armazenar em cache
            self.noticias_cache = {
                'dados': noticias,
                'timestamp': datetime.now(),
                'fonte': 'Simulação'
            }
            
            return noticias
        except Exception as e:
            print(f"Erro ao buscar notícias: {e}")
            return []
    
    def _buscar_noticias_simuladas(self):
        """Notícias simuladas para demonstração"""
        return [
            {
                'titulo': 'Vale registra aumento em produção de minério de ferro',
                'fonte': 'Bloomberg',
                'data': datetime.now() - timedelta(hours=2),
                'resumo': 'Vale anunciou aumento de 15% na produção...',
                'url': '#',
                'ativos_afetados': ['VALE3'],
                'sentimento': 'positivo',
                'severidade': 'médio'
            },
            {
                'titulo': 'Investigação fiscal atinge banco privado',
                'fonte': 'Reuters',
                'data': datetime.now() - timedelta(hours=4),
                'resumo': 'Autoridades investigam operações suspeitas...',
                'url': '#',
                'ativos_afetados': ['BBDC4', 'ITUB4'],
                'sentimento': 'negativo',
                'severidade': 'alto'
            },
            {
                'titulo': 'Petrobras anuncia novo campo de petróleo',
                'fonte': 'Agência Brasil',
                'data': datetime.now() - timedelta(hours=6),
                'resumo': 'Petrobras descobre novo campo em operações...',
                'url': '#',
                'ativos_afetados': ['PETR4'],
                'sentimento': 'positivo',
                'severidade': 'alto'
            }
        ]
    
    def analisar_impacto_noticia(self, noticia: Dict) -> Dict:
        """
        Analisa o impacto de uma notícia em ativos específicos
        Retorna score de impacto e recomendações
        """
        analise = {
            'noticia_titulo': noticia.get('titulo', ''),
            'sentimento': noticia.get('sentimento', 'neutro'),
            'severidade': noticia.get('severidade', 'baixo'),
            'ativos_afetados': [],
            'impacto_esperado': {},
            'recomendacoes': []
        }
        
        ativos_afetados = noticia.get('ativos_afetados', [])
        
        for ativo in ativos_afetados:
            impacto_score = self._calcular_score_impacto(noticia)
            
            analise['impacto_esperado'][ativo] = {
                'score': impacto_score,
                'direcao': 'alta' if noticia.get('sentimento') == 'positivo' else 'baixa',
                'probabilidade': self._calcular_probabilidade(impacto_score),
                'timeframe': self._estimar_timeframe(noticia)
            }
            
            # Gerar recomendações
            rec = self._gerar_recomendacao(ativo, noticia, impacto_score)
            if rec:
                analise['recomendacoes'].append(rec)
        
        return analise
    
    def _calcular_score_impacto(self, noticia: Dict) -> float:
        """
        Calcula score de impacto (0-100)
        Baseado em severidade, sentimento e relevância
        """
        score = 0
        
        # Severidade
        severidade_map = {'baixo': 20, 'médio': 50, 'alto': 100}
        score += severidade_map.get(noticia.get('severidade', 'baixo'), 50)
        
        # Ajuste por sentimento
        if noticia.get('sentimento') == 'negativo':
            score *= 1.2
        
        # Normalizar para 0-100
        return min(score / 2, 100)
    
    def _calcular_probabilidade(self, score: float) -> str:
        """Retorna probabilidade de impacto como string"""
        if score >= 75:
            return 'muito alta'
        elif score >= 50:
            return 'alta'
        elif score >= 25:
            return 'média'
        else:
            return 'baixa'
    
    def _estimar_timeframe(self, noticia: Dict) -> str:
        """Estima timeframe de impacto"""
        if noticia.get('severidade') == 'alto':
            return '1-2 dias'
        elif noticia.get('severidade') == 'médio':
            return '2-5 dias'
        else:
            return '1-2 semanas'
    
    def _gerar_recomendacao(self, ativo: str, noticia: Dict, score: float) -> str:
        """Gera recomendação de ação baseada na análise"""
        sentimento = noticia.get('sentimento', 'neutro')
        
        if score >= 75 and sentimento == 'negativo':
            return f"⚠️ {ativo}: CONSIDERAR REDUZIR POSIÇÃO - Notícia negativa com alto impacto"
        elif score >= 75 and sentimento == 'positivo':
            return f"✓ {ativo}: OPORTUNIDADE DE ENTRADA - Notícia positiva com alto impacto"
        elif score >= 50 and sentimento == 'negativo':
            return f"📊 {ativo}: MONITORAR - Possível pressão nos próximos dias"
        elif score >= 50 and sentimento == 'positivo':
            return f"📈 {ativo}: MONITORAR - Potencial de valorização"
        else:
            return f"◇ {ativo}: Impacto esperado baixo, continuar monitorando"
    
    def gerar_prompt_assistente(self, investimentos: Dict) -> str:
        """
        Gera prompt refinado para assistente IA analisar carteira
        Inclui contexto de notícias recentes e recomendações
        """
        prompt = """VOCÊ É UM ASSISTENTE ESPECIALIZADO EM ANÁLISE DE INVESTIMENTOS BRASILEIROS

INSTRUÇÕES:
1. Analise a carteira de investimentos fornecida
2. Considere as notícias recentes e seu impacto nos ativos
3. Forneça análises baseadas em dados reais do mercado
4. Sempre mencione o timeframe esperado para impactos
5. Quantifique riscos e oportunidades quando possível
6. Use formatação clara com emojis apropriados

CONTEXTO IMPORTANTE:
"""
        
        # Adicionar informações da carteira
        if investimentos:
            prompt += "\n📊 CARTEIRA ATUAL:\n"
            valor_total = 0
            for corretor, ativos_lista in investimentos.items():
                prompt += f"\n{corretor}:\n"
                for ativo in ativos_lista:
                    if isinstance(ativo, dict):
                        valor = ativo.get('valor_investido', 0)
                        quantidade = ativo.get('quantidade', 0)
                        valor_total += valor
                        prompt += f"  • {ativo.get('ativo', 'N/A')}: {quantidade} cotas - R$ {valor:,.2f}\n"
            prompt += f"\nVALOR TOTAL: R$ {valor_total:,.2f}\n"
        
        # Adicionar análise de notícias
        prompt += """

⚡ FATORES MACROECONÔMICOS ATUAIS:
- Acompanhe inflação, taxa SELIC e câmbio
- Monitore eventos geopolíticos com impacto em commodities
- Analise decisões de bancos centrais (especialmente FED e Banco Central Brasil)
- Considere safras agrícolas e preços internacionais

🔴 RISCOS A MONITORAR:
- Investigações fiscais em instituições financeiras
- Crises setoriais (fraudes, colapsos de demanda)
- Instabilidade geopolítica (guerras, sanções)
- Mudanças regulatórias abruptas
- Recessão econômica ou inflação descontrolada

🟢 OPORTUNIDADES:
- Empresas em recuperação após crises
- Setores em forte demanda
- Fusões e aquisições
- Aprovações regulatórias importante
- Entrada de capital estrangeiro

FORMATO DE RESPOSTA:
✓ Use análise por ativo
✓ Mencione timeframe de impacto (curto/médio/longo prazo)
✓ Quantifique potencial de ganho/perda quando possível
✓ Forneça recomendações (COMPRAR, VENDER, MANTER, REVISAR)
✓ Sempre cite a fonte de informação ou notícia relevante

IMPORTANTE: Sempre comece com a análise das notícias mais recentes que afetam a carteira, depois forneça recomendações gerais.
"""
        
        return prompt
    
    def analisar_carteira_com_noticias(self, investimentos: Dict, noticias: List = None) -> Dict:
        """
        Análise completa da carteira considerando notícias recentes
        """
        if noticias is None:
            noticias = self.buscar_noticias_rss()
        
        analise_completa = {
            'timestamp': datetime.now().isoformat(),
            'carteira': investimentos,
            'noticias_relevantes': [],
            'analises_por_ativo': {},
            'recomendacoes_gerais': [],
            'risco_geral': 'moderado'
        }
        
        # Identificar notícias relevantes para a carteira
        for noticia in noticias:
            ativos_carteira = set()
            for corretor, ativos_lista in investimentos.items():
                for ativo in ativos_lista:
                    if isinstance(ativo, dict):
                        ativos_carteira.add(ativo.get('ativo', ''))
            
            # Verificar se notícia afeta ativos da carteira
            ativos_afetados = set(noticia.get('ativos_afetados', []))
            if ativos_afetados & ativos_carteira:
                analise_noticia = self.analisar_impacto_noticia(noticia)
                analise_completa['noticias_relevantes'].append(analise_noticia)
        
        return analise_completa
    
    def obter_sentimento_mercado(self) -> Dict:
        """Retorna sentimento geral do mercado"""
        return {
            'ibovespa': 'recuperação',
            'dolar': 'estável',
            'taxa_selic': 'estável',
            'inflacao': 'controlada',
            'sentimento_geral': 'otimista com cautela'
        }


# Instância global
assistente_investimentos = AssistenteInvestimentos()


if __name__ == '__main__':
    # Teste
    assistente = AssistenteInvestimentos()
    
    print("=" * 70)
    print("ASSISTENTE DE INVESTIMENTOS - TESTE")
    print("=" * 70)
    
    # Buscar notícias
    print("\n📰 Buscando notícias...")
    noticias = assistente.buscar_noticias_rss()
    
    for noticia in noticias[:3]:
        print(f"\n📌 {noticia['titulo']}")
        print(f"   Fonte: {noticia['fonte']}")
        print(f"   Sentimento: {noticia['sentimento']}")
        
        analise = assistente.analisar_impacto_noticia(noticia)
        print(f"   Impacto esperado: {analise['impacto_esperado']}")
        for rec in analise['recomendacoes']:
            print(f"   → {rec}")
    
    # Prompt para IA
    print("\n\n🤖 PROMPT PARA ASSISTENTE IA:")
    print("=" * 70)
    prompt = assistente.gerar_prompt_assistente({
        'Minha Corretora': [
            {'ativo': 'VALE3', 'quantidade': 100, 'valor_investido': 5400},
            {'ativo': 'PETR4', 'quantidade': 50, 'valor_investido': 3500}
        ]
    })
    print(prompt)
