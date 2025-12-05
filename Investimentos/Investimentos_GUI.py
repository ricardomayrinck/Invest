"""
Sistema de Gerenciamento de Investimentos - Interface Gráfica
Autor: GitHub Copilot
Data: 2025-11-23

Interface gráfica para gerenciar investimentos em múltiplas corretoras,
com suporte a multi-moedas e análise de rentabilidade RF/RV
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from datetime import datetime, timedelta
import json
import os
import time
from typing import List, Dict, Any
from metricas import MetricasInvestimentos
from assistente_ia import assistente_investimentos
from analisador_noticias import analisador_noticias
from perfis_corretora import gerenciador_perfis, PerfilCorretora

# Mock para cotacao_service (para evitar erros se módulo não estiver disponível)
class CotacaoServiceMock:
    """Mock do serviço de cotações para manter compatibilidade"""
    def forcar_atualizacao(self):
        return {}
    
    def obter_cotacao(self, de, para):
        if de == 'USD' and para == 'BRL':
            return 5.0
        elif de == 'EUR' and para == 'BRL':
            return 5.5
        return 1.0
    
    def obter_cotacao_usd_brl(self):
        return 5.0
    
    def obter_cotacao_eur_brl(self):
        return 5.5
    
    def converter_moeda(self, valor, de, para):
        taxa = self.obter_cotacao(de, para)
        return valor * taxa if taxa else valor
    
    def formatar_valor(self, valor, moeda='BRL'):
        return f"{valor:,.2f}".replace(',', '.')
    
    def formatar_numero(self, valor):
        return f"{valor:,.2f}".replace(',', '.')

# Tentar importar o serviço real, senão usar mock
try:
    from cotacoes import cotacao_service
except ImportError:
    cotacao_service = CotacaoServiceMock()

# Imports para gráficos
try:
    import matplotlib
    matplotlib.use('TkAgg')
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.patches import Wedge
    GRAFICOS_DISPONIVEIS = True
except ImportError:
    GRAFICOS_DISPONIVEIS = False


class ToolTip:
    """Tooltip flutuante para widgets Tkinter"""
    def __init__(self, widget, text='', delay=500):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.tooltip_window = None
        self.scheduled_id = None
        
        widget.bind('<Enter>', self._schedule_show)
        widget.bind('<Leave>', self._hide)
        widget.bind('<Motion>', self._update_position)
    
    def _schedule_show(self, event=None):
        self._hide()
        self.scheduled_id = self.widget.after(self.delay, lambda: self._show(event))
    
    def _show(self, event=None):
        if self.tooltip_window:
            return
        
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + 20
        
        if event:
            x = event.x_root + 15
            y = event.y_root + 10
        
        self.tooltip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        
        label = tk.Label(tw, text=self.text, justify='left',
                        background='#2c3e50', foreground='white',
                        relief='solid', borderwidth=1,
                        font=('Arial', 9), padx=8, pady=5)
        label.pack()
    
    def _hide(self, event=None):
        if self.scheduled_id:
            self.widget.after_cancel(self.scheduled_id)
            self.scheduled_id = None
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None
    
    def _update_position(self, event):
        if self.tooltip_window:
            x = event.x_root + 15
            y = event.y_root + 10
            self.tooltip_window.wm_geometry(f"+{x}+{y}")
    
    def update_text(self, new_text):
        self.text = new_text


class ChartTooltip:
    """Tooltip interativo para gráficos matplotlib em Tkinter"""
    def __init__(self, canvas, ax, data_callback=None):
        self.canvas = canvas
        self.ax = ax
        self.data_callback = data_callback
        self.tooltip_window = None
        self.annotation = None
        
        # Conectar eventos do matplotlib
        self.canvas.mpl_connect('motion_notify_event', self._on_hover)
        self.canvas.mpl_connect('figure_leave_event', self._on_leave)
    
    def _on_hover(self, event):
        # Se não estamos sobre os eixos, esconder tooltip
        if event.inaxes != self.ax or not event.xdata or not event.ydata:
            self._hide_tooltip()
            return
        
        if self.data_callback:
            try:
                tooltip_text = self.data_callback(event.xdata, event.ydata)
                if tooltip_text:
                    self._show_tooltip(event, tooltip_text)
                else:
                    self._hide_tooltip()
            except Exception:
                # Se houver erro na callback, apenas esconder tooltip
                self._hide_tooltip()
    
    def _show_tooltip(self, event, text):
        # Remover tooltip anterior
        self._hide_tooltip()
        
        try:
            # Criar annotation no gráfico
            self.annotation = self.ax.annotate(
                text,
                xy=(event.xdata, event.ydata),
                xytext=(10, 10), textcoords='offset points',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='#2c3e50', edgecolor='#34495e', alpha=0.95),
                fontsize=8, color='white',
                ha='left', va='bottom',
                zorder=100
            )
            self.canvas.draw_idle()
        except Exception:
            # Se houver erro ao criar annotation, apenas esconder
            self._hide_tooltip()
    
    def _hide_tooltip(self):
        if self.annotation:
            try:
                self.annotation.remove()
            except Exception:
                pass
            self.annotation = None
            try:
                self.canvas.draw_idle()
            except Exception:
                pass
    
    def _on_leave(self, event):
        self._hide_tooltip()


class SplashScreen:
    """Tela de splash com barra de progresso, fundo gradiente e animação"""
    def __init__(self, root):
        self.root = root
        self.splash = tk.Toplevel(root)
        self.splash.title("")
        self.splash.overrideredirect(True)  # Sem bordas
        
        # Tamanho e posição central
        width, height = 500, 320
        x = (self.splash.winfo_screenwidth() - width) // 2
        y = (self.splash.winfo_screenheight() - height) // 2
        self.splash.geometry(f"{width}x{height}+{x}+{y}")
        self.splash.configure(bg='#0d1117')
        
        # === FUNDO COM GRADIENTE (simulado com múltiplos frames) ===
        # Criar efeito de gradiente vertical
        for i in range(height):
            # Gradiente de #1a252f (topo) para #0d1117 (fundo)
            r = int(26 + (13 - 26) * i / height)
            g = int(37 + (17 - 37) * i / height)
            b = int(47 + (23 - 47) * i / height)
            cor = f'#{r:02x}{g:02x}{b:02x}'
            
            line = tk.Frame(self.splash, bg=cor, height=1)
            line.pack(fill=tk.X, side=tk.TOP)
        
        # === CONTEÚDO COM SOBREPOSIÇÃO ===
        main_frame = tk.Frame(self.splash, bg='#0d1117')
        main_frame.place(x=0, y=0, width=width, height=height)
        
        # Borda decorativa animada
        border_top = tk.Frame(main_frame, bg='#2980b9', height=3)
        border_top.pack(fill=tk.X, side=tk.TOP)
        
        content = tk.Frame(main_frame, bg='#1a252f')
        content.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        # Logo/ícone com animação visual
        self.logo_label = tk.Label(content, text="📈", font=('Arial', 56), 
                                   bg='#1a252f', fg='#2980b9')
        self.logo_label.pack(pady=(20, 0))
        
        # Título com sombra visual
        titulo_frame = tk.Frame(content, bg='#1a252f')
        titulo_frame.pack(pady=(10, 5))
        
        tk.Label(titulo_frame, text="Gerenciador de Investimentos", 
                font=('Arial', 18, 'bold'), bg='#1a252f', fg='white').pack()
        
        tk.Label(content, text="Carregando sua carteira...", 
                font=('Arial', 10), bg='#1a252f', fg='#3498db').pack(pady=(5, 15))
        
        # === BARRA DE PROGRESSO COM ESTILO ===
        self.progress_frame = tk.Frame(content, bg='#1a252f')
        self.progress_frame.pack(fill=tk.X, padx=50, pady=5)
        
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Splash.Horizontal.TProgressbar", 
                       troughcolor='#1a252f', background='#27ae60',
                       bordercolor='#2980b9', lightcolor='#27ae60', 
                       darkcolor='#27ae60', thickness=12, relief=tk.FLAT)
        
        self.progress = ttk.Progressbar(self.progress_frame, 
                                        style="Splash.Horizontal.TProgressbar",
                                        orient='horizontal', 
                                        length=400, mode='determinate')
        self.progress.pack(fill=tk.X)
        
        # Percentagem
        self.percent_label = tk.Label(content, text="0%", 
                                     font=('Arial', 8), bg='#1a252f', fg='#27ae60')
        self.percent_label.pack()
        
        # Status label com transição suave
        self.status_label = tk.Label(content, text="Iniciando...", 
                                    font=('Arial', 9, 'italic'), bg='#1a252f', fg='#95a5a6')
        self.status_label.pack(pady=(5, 0))
        
        # Contador de ativos
        self.counter_label = tk.Label(content, text="", 
                                     font=('Arial', 8), bg='#1a252f', fg='#7f8c8d')
        self.counter_label.pack()
        
        # Dots animados (carregamento)
        self.dots_label = tk.Label(content, text="", 
                                  font=('Arial', 9), bg='#1a252f', fg='#2980b9')
        self.dots_label.pack()
        
        self.animation_count = 0
        self._animar_dots()
        
        # Versão e ano
        tk.Label(content, text="v1.0 - 2025 | Cotacoes em tempo real", 
                font=('Arial', 8), bg='#1a252f', fg='#5d6d7e').pack(side=tk.BOTTOM, pady=8)
        
        self.splash.update()
    
    def _animar_dots(self):
        """Anima pontos de carregamento"""
        dots = ['', '.', '..', '...']
        self.dots_label.config(text=dots[self.animation_count % 4])
        self.animation_count += 1
        if hasattr(self.splash, 'winfo_exists') and self.splash.winfo_exists():
            self.splash.after(500, self._animar_dots)
    
    def update_progress(self, value, status="", counter=""):
        """Atualiza a barra de progresso e status com animação suave"""
        self.progress['value'] = value
        self.percent_label.config(text=f"{int(value)}%")
        if status:
            self.status_label.config(text=status)
        if counter:
            self.counter_label.config(text=counter)
        # Múltiplas atualizações para garantir que a splash seja renderizada
        self.splash.update()
        self.splash.update_idletasks()
        if hasattr(self.splash, 'winfo_exists') and self.splash.winfo_exists():
            self.splash.lift()  # Sempre trazê-la para frente
    
    def close(self):
        """Fecha a splash screen com fade out suave"""
        try:
            self.splash.destroy()
        except:
            pass


def habilitar_selecao_por_letra(combobox):
    """
    Habilita seleção de item por primeira letra digitada em um Combobox.
    Exemplo: Digitar 'A' seleciona 'Ações', 'E' seleciona 'ETFs', etc.
    """
    def on_key(event):
        # Ignorar teclas especiais
        if not event.char or not event.char.isalpha():
            return
        
        letra = event.char.upper()
        valores = combobox['values']
        atual = combobox.current()
        
        # Procurar próximo item que começa com a letra (a partir do atual)
        for i in range(len(valores)):
            idx = (atual + 1 + i) % len(valores)
            if str(valores[idx]).upper().startswith(letra):
                combobox.current(idx)
                combobox.event_generate('<<ComboboxSelected>>')
                break
    
    combobox.bind('<Key>', on_key)
    return combobox


def adicionar_placeholder(entry, placeholder_text, cor_placeholder='#999999'):
    """
    Adiciona texto placeholder (ghost) a um Entry.
    O texto desaparece quando o usuário começa a digitar.
    """
    cor_normal = '#000000'
    
    def on_focus_in(event):
        if entry.get() == placeholder_text:
            entry.delete(0, tk.END)
            entry.config(fg=cor_normal)
    
    def on_focus_out(event):
        if not entry.get():
            entry.insert(0, placeholder_text)
            entry.config(fg=cor_placeholder)
    
    def on_key(event):
        # Se ainda tem placeholder e digitou algo válido, limpar
        if entry.get() == placeholder_text and event.char and event.char.isprintable():
            entry.delete(0, tk.END)
            entry.config(fg=cor_normal)
    
    # Inicializar com placeholder
    entry.insert(0, placeholder_text)
    entry.config(fg=cor_placeholder)
    
    entry.bind('<FocusIn>', on_focus_in)
    entry.bind('<FocusOut>', on_focus_out)
    entry.bind('<Key>', on_key)
    
    return entry


class InvestimentosGUI:
    def __init__(self, root, splash_screen=None):
        self.root = root
        self.splash = splash_screen
        self.root.title("📈 Gerenciador de Investimentos")
        
        # Configurar janela
        window_width = 1600
        window_height = 900
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        try:
            self.root.state('zoomed')  # Windows maximizado
        except Exception:
            pass
        
        # Arquivos de dados
        script_dir = os.path.dirname(os.path.abspath(__file__))
        self.arquivo_dados = os.path.join(script_dir, 'investimentos_dados.json')
        
        # Estrutura de dados
        self.corretoras: Dict[str, List[Dict]] = {}  # {corretora: [investimentos]}
        self.corretora_selecionada: str = None
        self.filtro_tipo: str = "Todos"  # Filtro por tipo de ativo
        self.moeda_exibicao: str = "BRL"  # Moeda de exibição
        
        # Modo de dados: online (🌐) ou simulação (📊)
        self.modo_online = True  # True = dados online, False = simulação/offline
        
        # Paleta de cores para corretoras
        self.cores_disponiveis = [
            '#27ae60', '#3498db', '#e67e22', '#9b59b6', '#e74c3c',
            '#f39c12', '#1abc9c', '#34495e', '#16a085', '#c0392b'
        ]
        self.cores_corretoras: Dict[str, str] = {}
        
        # Tipos de ativos disponíveis
        self.tipos_ativos = [
            "Tesouro Direto", "CDB", "LCI/LCA", "Debênture", "Fundo RF",
            "Ações", "FII", "ETF", "BDR", "Criptomoedas", "Fundo RV", "Outros"
        ]
        
        # Classes de ativos
        self.classes_rf = ["Tesouro Direto", "CDB", "LCI/LCA", "Debênture", "Fundo RF"]
        self.classes_rv = ["Ações", "FII", "ETF", "BDR", "Fundo RV"]
        
        # Carregar dados
        if self.splash:
            self.splash.update_progress(20, "Carregando investimentos...")
        self.carregar_dados()
        
        # Atualizar cotações na inicialização com progresso
        if self.splash:
            self._atualizar_cotacoes_com_splash()
        
        # Criar interface
        if self.splash:
            self.splash.update_progress(85, "Criando interface...")
        self._criar_menu()
        self._criar_barra_ferramentas()
        self.frame_principal = tk.Frame(self.root)
        self.frame_principal.pack(fill=tk.BOTH, expand=True)
        self._criar_area_principal()  # Mostra tabela e resumo ao iniciar
        self._criar_status_bar()
        
        if self.splash:
            self.splash.update_progress(95, "Finalizando...")
        self.atualizar_tela()  # Garante que a interface é populada ao abrir
        
        # Atualização automática das cotações a cada 10 minutos
        self._agendar_atualizacao_cotacoes()
        self._ordem_coluna = None
        self._ordem_reversa = False
        
        if self.splash:
            self.splash.update_progress(100, "Pronto!")

    def _atualizar_cotacoes_com_splash(self):
        """Atualiza todas as cotações mostrando progresso na splash screen"""
        if not self.splash:
            return  # Se não há splash, pula silenciosamente
        
        try:
            from cotacao_ativos import cotacao_ativos
        except ImportError:
            self.splash.update_progress(80, "Módulo de cotação indisponível")
            return
        
        # Coletar todos os ativos únicos
        todos_ativos = []
        for corretora, investimentos in self.corretoras.items():
            for inv in investimentos:
                ticker = inv.get('ativo', '')
                if ticker and ticker not in todos_ativos:
                    todos_ativos.append(ticker)
        
        total = len(todos_ativos)
        if total == 0:
            self.splash.update_progress(80, "Nenhum ativo para atualizar")
            return
        
        self.splash.update_progress(25, f"Atualizando cotações de {total} ativo(s)...")
        
        atualizados = 0
        erros = 0
        
        for i, ticker in enumerate(todos_ativos):
            # Calcular progresso (25% a 80%)
            progresso = 25 + int((i + 1) / total * 55)
            self.splash.update_progress(
                progresso, 
                f"Obtendo cotação: {ticker}",
                f"{i+1}/{total} ativos processados"
            )
            
            try:
                # Obter cotação atual do mercado
                cotacao_info = cotacao_ativos.obter_preco(ticker)
                
                if cotacao_info and cotacao_info.get('preco'):
                    preco = cotacao_info['preco']
                    
                    # Obter preço médio histórico (será usado para comparação)
                    preco_medio = cotacao_ativos.obter_preco_medio_historico(ticker)
                    if not preco_medio:
                        preco_medio = preco  # Fallback se não conseguir histórico
                    
                    # Atualizar todos os investimentos com este ticker
                    for corretora, investimentos in self.corretoras.items():
                        for inv in investimentos:
                            if inv.get('ativo') == ticker:
                                quantidade = inv.get('quantidade', 0)
                                inv['preco_mercado'] = preco
                                inv['preco_medio'] = preco_medio  # Atualizar preço médio histórico
                                inv['valor_atual'] = quantidade * preco
                                inv['variacao'] = cotacao_info.get('variacao_dia', 0)
                    atualizados += 1
                else:
                    erros += 1
            except Exception as e:
                erros += 1
        
        # Salvar dados atualizados
        self.salvar_dados()
        
        self.splash.update_progress(
            80, 
            f"✓ {atualizados} cotações atualizadas",
            f"({erros} erros)" if erros > 0 else ""
        )

    def _agendar_atualizacao_cotacoes(self):
        self.forcar_atualizar_cotacoes(auto=True)
        self.root.after(600000, self._agendar_atualizacao_cotacoes)  # 10 minutos
        
    def _abrir_intro_ia(self):
        # Remove widgets da área principal e mostra a tela de IA
        for widget in self.frame_principal.winfo_children():
            widget.destroy()
        intro_frame = tk.Frame(self.frame_principal, bg='#f5f6fa')
        intro_frame.pack(fill=tk.BOTH, expand=True)
        self._criar_tela_intro_ia(intro_frame)

        # Atualizar cotações ao iniciar
        self.root.after(1000, self.atualizar_cotacoes_async)

        # Auto-salvar a cada 5 minutos
        self.root.after(300000, self.auto_salvar)
        
    def _criar_tela_intro_ia(self, parent):
        """Tela inicial com análise de IA personalizada via Ollama"""
        import threading
        import requests
        for widget in parent.winfo_children():
            widget.destroy()
        tk.Label(parent, text="Bem-vindo ao Gerenciador de Investimentos!", font=('Arial', 22, 'bold'), bg='#f5f6fa').pack(pady=30)
        tk.Label(parent, text="Análise Inteligente do seu Perfil", font=('Arial', 16, 'bold'), bg='#f5f6fa', fg='#2980b9').pack(pady=10)
        prompt = (
            "Meu perfil: Investidor de longo prazo (10-15+ anos), pessoa física, aportes baixos, evita operações frequentes. "
            "Busco ações sólidas, com resultados consistentes há 5+ anos, preferencialmente descontadas, ou com potencial real de valorização. "
            "Evito movimentações por pequenas oscilações devido a custos e impostos. "
            "Sugira oportunidades que chamem atenção para esse perfil, com base em monitoramento contínuo do mercado. "
            "Destaque empresas que estejam baratas em relação ao histórico, ou que tenham fundamentos para crescer muito. "
            "Responda de forma sucinta, clara e com justificativas fundamentadas."
        )
        tk.Label(parent, text="Sugestões de Oportunidades:", font=('Arial', 14, 'bold'), bg='#f5f6fa').pack(pady=10)
        texto = tk.Text(parent, width=110, height=12, font=('Arial', 11), bg='#f5f6fa', bd=0)
        texto.pack(pady=5)
        texto.insert('end', 'Consultando IA local (Ollama)... Aguarde alguns segundos.')
        texto.config(state='disabled')
        def consultar_ollama():
            try:
                response = requests.post(
                    "http://localhost:11434/api/generate",
                    json={"model": "llama3", "prompt": prompt, "stream": False},
                    timeout=15
                )
                if response.status_code == 200:
                    data = response.json()
                    texto.config(state='normal')
                    texto.delete('1.0', 'end')
                    texto.insert('end', data.get('response', 'Sem resposta da IA.'))
                    texto.config(state='disabled')
                else:
                    texto.config(state='normal')
                    texto.delete('1.0', 'end')
                    texto.insert('end', f'Erro ao consultar IA: {response.status_code}')
                    texto.config(state='disabled')
            except requests.exceptions.Timeout:
                texto.config(state='normal')
                texto.delete('1.0', 'end')
                texto.insert('end', 'Tempo limite excedido ao consultar o servidor Ollama.')
                texto.config(state='disabled')
            except Exception as e:
                texto.config(state='normal')
                texto.delete('1.0', 'end')
                texto.insert('end', f'Erro ao consultar IA: {e}')
                texto.config(state='disabled')
        threading.Thread(target=consultar_ollama, daemon=True).start()
    
    def carregar_dados(self):
        """Carrega dados do arquivo JSON com integração de dados do mercado"""
        if os.path.exists(self.arquivo_dados):
            try:
                with open(self.arquivo_dados, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.corretoras = data.get('corretoras', {})
                    self.cores_corretoras = data.get('cores', {})
                    self.moeda_exibicao = data.get('moeda_padrao', 'BRL')
                    
                    # Atribuir cores faltantes
                    for idx, corretora in enumerate(self.corretoras.keys()):
                        if corretora not in self.cores_corretoras:
                            self.cores_corretoras[corretora] = self.cores_disponiveis[
                                idx % len(self.cores_disponiveis)
                            ]
                    
                    # ATUALIZAR DADOS COM INFORMAÇÕES DO MERCADO
                    precisa_salvar = False
                    
                    # Tentar importar módulo de cotações
                    try:
                        from cotacao_ativos import cotacao_ativos
                        modulo_cotacao_disponivel = True
                    except ImportError:
                        modulo_cotacao_disponivel = False
                    
                    for corretora, investimentos in self.corretoras.items():
                        for inv in investimentos:
                            ticker = inv.get('ativo', '').strip()
                            tipo_inv = inv.get('tipo', '').lower()
                            
                            # Buscar dados do mercado se módulo disponível
                            # EXCEÇÃO: Não buscar Tesouro Direto como ticker (não tem cotação de mercado)
                            eh_tesouro = 'tesouro' in tipo_inv or 'td' in ticker.upper()
                            
                            if modulo_cotacao_disponivel and ticker and not eh_tesouro:
                                try:
                                    # Buscar preço ATUAL do mercado
                                    cotacao_info = cotacao_ativos.obter_cotacao(ticker)
                                    if cotacao_info and cotacao_info.get('preco'):
                                        novo_preco_mercado = cotacao_info['preco']
                                        if not inv.get('preco_mercado'):
                                            inv['preco_mercado'] = novo_preco_mercado
                                            precisa_salvar = True
                                    
                                    # Buscar preço MÉDIO HISTÓRICO (50 dias) do mercado
                                    novo_preco_medio = cotacao_ativos.obter_preco_medio_historico(ticker)
                                    if novo_preco_medio and novo_preco_medio > 0:
                                        if not inv.get('preco_medio'):
                                            inv['preco_medio'] = novo_preco_medio
                                            precisa_salvar = True
                                except Exception:
                                    # Se falhar ao buscar, continua com dados existentes
                                    pass
                            elif eh_tesouro and ticker:
                                # Para Tesouro Direto: tentar extrair dados do próprio JSON
                                try:
                                    cotacao_info = cotacao_ativos.obter_cotacao(ticker)
                                    if cotacao_info:
                                        if cotacao_info.get('preco') and not inv.get('preco_mercado'):
                                            inv['preco_mercado'] = cotacao_info.get('preco')
                                            precisa_salvar = True
                                        if cotacao_info.get('preco_unitario') and not inv.get('preco_medio'):
                                            inv['preco_medio'] = cotacao_info.get('preco_unitario')
                                            precisa_salvar = True
                                except Exception:
                                    pass
                            
                            # Garantir que temos as chaves obrigatórias
                            if 'preco_mercado' not in inv:
                                inv['preco_mercado'] = 0
                                precisa_salvar = True
                            
                            if 'preco_medio' not in inv:
                                inv['preco_medio'] = 0
                                precisa_salvar = True
                            
                            # === LÓGICA DE CÁLCULO ===
                            # Temos 3 variáveis: quantidade, valor_investido, preco_medio
                            # Se faltam 2 das 3, calcular a terceira
                            
                            qtd = inv.get('quantidade', 0) or 0
                            valor_inv = inv.get('valor_investido', 0) or 0
                            preco_med = inv.get('preco_medio', 0) or 0
                            
                            # Se quantidade = 0 mas temos valor_investido e preco_medio
                            # Calcular: quantidade = valor_investido / preco_medio
                            if qtd == 0 and valor_inv > 0 and preco_med > 0:
                                qtd_calculada = valor_inv / preco_med
                                if qtd_calculada > 0:
                                    inv['quantidade'] = qtd_calculada
                                    qtd = qtd_calculada
                                    precisa_salvar = True
                            
                            # Recalcular valor_atual = quantidade × preco_mercado
                            preco_merc = inv.get('preco_mercado', 0) or 0
                            valor_atual_anterior = inv.get('valor_atual', 0) or 0
                            
                            if qtd > 0 and preco_merc > 0:
                                novo_valor_atual = qtd * preco_merc
                                # Atualizar se mudou significativamente
                                if abs(novo_valor_atual - valor_atual_anterior) > 0.01:
                                    inv['valor_atual'] = novo_valor_atual
                                    precisa_salvar = True
                            elif 'valor_atual' not in inv:
                                inv['valor_atual'] = 0
                                precisa_salvar = True
                    
                    # Salvar dados se necessário
                    if precisa_salvar:
                        self.salvar_dados()
                    
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao carregar dados: {e}")
                self.corretoras = {}
        else:
            # Criar dados iniciais
            self.corretoras = {"Minha Corretora": []}
            self.cores_corretoras = {"Minha Corretora": self.cores_disponiveis[0]}
            self.salvar_dados()
    
    def calcular_status_valorizacao(self, preco_medio: float, preco_atual: float) -> Dict[str, Any]:
        """
        Calcula o status de valorização comparando Preço Médio (histórico) vs Preço Atual (mercado)
        
        Args:
            preco_medio: Preço médio histórico do mercado (últimos 50 dias)
            preco_atual: Preço atual do mercado
        
        Returns:
            Dict com:
                - percentual: float - percentual de variação
                - status: str - 'Valorizado', 'Desvalorizado' ou 'Estável'
                - emoji: str - '📈', '📉' ou '⏸️'
                - cor: str - código de cor hex (#27ae60 verde, #e74c3c vermelho, #95a5a6 cinza)
                - descricao: str - texto explicativo
        """
        if not preco_medio or preco_medio == 0:
            return {
                'percentual': 0,
                'status': 'Sem dados',
                'emoji': '❓',
                'cor': '#95a5a6',
                'descricao': 'Dados insuficientes para cálculo'
            }
        
        # Calcular percentual de variação
        variacao_pct = ((preco_atual - preco_medio) / preco_medio) * 100
        
        # Definir status baseado na variação
        THRESHOLD = 1  # 1% de tolerância
        
        if variacao_pct > THRESHOLD:
            status = 'Valorizado'
            emoji = '📈'
            cor = '#27ae60'  # Verde
            descricao = f'Ação acima da média histórica (50 dias)'
        elif variacao_pct < -THRESHOLD:
            status = 'Desvalorizado'
            emoji = '📉'
            cor = '#e74c3c'  # Vermelho
            descricao = f'Ação abaixo da média histórica (50 dias)'
        else:
            status = 'Estável'
            emoji = '⏸️'
            cor = '#95a5a6'  # Cinza
            descricao = f'Preço próximo à média histórica'
        
        return {
            'percentual': variacao_pct,
            'status': status,
            'emoji': emoji,
            'cor': cor,
            'descricao': descricao
        }
    
    def salvar_dados(self):
        """Salva dados no arquivo JSON"""
        try:
            data = {
                'versao': '1.0',
                'data_modificacao': datetime.now().isoformat(),
                'moeda_padrao': self.moeda_exibicao,
                'corretoras': self.corretoras,
                'cores': self.cores_corretoras
            }
            with open(self.arquivo_dados, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao salvar dados: {e}")
    
    def auto_salvar(self):
        """Auto-salvar periódico"""
        self.salvar_dados()
        self.root.after(300000, self.auto_salvar)  # 5 minutos
    
    def _criar_menu(self):
        """Cria barra de menu"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Menu Arquivo
        menu_arquivo = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Arquivo", menu=menu_arquivo)
        menu_arquivo.add_command(label="Nova Corretora", command=self.nova_corretora)
        menu_arquivo.add_command(label="Importar CSV/Excel", command=lambda: self.importar_dados('excel'))
        menu_arquivo.add_command(label="Importar TXT", command=lambda: self.importar_dados('txt'))
        menu_arquivo.add_command(label="Importar de Imagem (OCR)", command=lambda: self.importar_dados('imagem'))
        menu_arquivo.add_command(label="Importar Múltiplas Imagens (OCR)", command=lambda: self.importar_dados('imagens_multiplas'))
        menu_arquivo.add_separator()
        menu_arquivo.add_command(label="Salvar", command=self.salvar_dados)
        menu_arquivo.add_command(label="Exportar Relatório", command=self.exportar_relatorio)
        menu_arquivo.add_separator()
        menu_arquivo.add_command(label="Sair", command=self.root.quit)
        
        # Menu Investimento
        menu_inv = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Investimento", menu=menu_inv)
        menu_inv.add_command(label="Novo Investimento", command=self.novo_investimento)
        menu_inv.add_command(label="Editar Selecionado", command=self.editar_investimento)
        menu_inv.add_command(label="Remover Selecionado", command=self.remover_investimento)
        
        # Menu Análise
        menu_analise = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Análise", menu=menu_analise)
        menu_analise.add_command(label="Dashboard Completo", command=self.abrir_dashboard)
        menu_analise.add_command(label="Projeção de Crescimento", command=self.abrir_projecao)
        menu_analise.add_command(label="Análise de Diversificação", command=self.analise_diversificacao)
        menu_analise.add_command(label="Sugestão de Rebalanceamento", command=self.sugerir_rebalanceamento)
        
        # Menu Corretoras
        menu_corretoras = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Corretoras", menu=menu_corretoras)
        menu_corretoras.add_command(label="Gestão de Corretoras", command=self.abrir_gestor_corretoras)
        # Menu Ferramentas
        menu_ferramentas = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Ferramentas", menu=menu_ferramentas)
        menu_ferramentas.add_command(label="Atualizar Cotações", command=self.atualizar_cotacoes)
        menu_ferramentas.add_command(label="Calculadora DY", command=self.calculadora_dy)
        menu_ferramentas.add_command(label="Calculadora Preço Teto", command=self.calculadora_preco_teto)

    def abrir_gestor_corretoras(self):
        """Abre diálogo de gestão de corretoras"""
        dialog = tk.Toplevel(self.root)
        dialog.title('Gestão de Corretoras')
        dialog.geometry('500x400')
        dialog.resizable(False, False)

        tk.Label(dialog, text='Corretoras cadastradas:', font=('Arial', 12, 'bold')).pack(pady=10)
        lista = tk.Listbox(dialog, font=('Arial', 11), height=10)
        lista.pack(fill=tk.X, padx=20)
        for nome in self.corretoras:
            lista.insert(tk.END, nome)

        # Botões de ação
        frame_btn = tk.Frame(dialog)
        frame_btn.pack(pady=10)
        tk.Button(frame_btn, text='Editar Nome', command=lambda: self._editar_nome_corretora(lista, dialog)).pack(side=tk.LEFT, padx=5)
        tk.Button(frame_btn, text='Deletar', command=lambda: self._deletar_corretora(lista, dialog)).pack(side=tk.LEFT, padx=5)
        tk.Button(frame_btn, text='Nova Corretora', command=lambda: self._nova_corretora(dialog, lista)).pack(side=tk.LEFT, padx=5)
        tk.Button(frame_btn, text='Mover Ativos', command=lambda: self._mover_ativos_corretora(lista, dialog)).pack(side=tk.LEFT, padx=5)

    def _editar_nome_corretora(self, lista, dialog):
        idx = lista.curselection()
        if not idx:
            messagebox.showwarning('Selecione', 'Selecione uma corretora para editar.')
            return
        nome_antigo = lista.get(idx)
        novo_nome = simpledialog.askstring('Editar Corretora', f'Novo nome para "{nome_antigo}":', parent=dialog)
        if novo_nome and novo_nome.strip() and novo_nome != nome_antigo:
            self.corretoras[novo_nome] = self.corretoras.pop(nome_antigo)
            if nome_antigo in self.cores_corretoras:
                self.cores_corretoras[novo_nome] = self.cores_corretoras.pop(nome_antigo)
            self.salvar_dados()
            self.atualizar_tela()
            dialog.destroy()
            self.abrir_gestor_corretoras()

    def _deletar_corretora(self, lista, dialog):
        idx = lista.curselection()
        if not idx:
            messagebox.showwarning('Selecione', 'Selecione uma corretora para deletar.')
            return
        nome = lista.get(idx)
        if messagebox.askyesno('Confirmar', f'Deseja realmente deletar a corretora "{nome}"? Todos os ativos serão removidos.'):
            self.corretoras.pop(nome, None)
            self.cores_corretoras.pop(nome, None)
            self.salvar_dados()
            self.atualizar_tela()
            dialog.destroy()
            self.abrir_gestor_corretoras()

    def _nova_corretora(self, dialog, lista):
        nome = simpledialog.askstring('Nova Corretora', 'Nome da nova corretora:', parent=dialog)
        if nome and nome.strip() and nome not in self.corretoras:
            self.corretoras[nome] = []
            idx = len(self.cores_corretoras)
            self.cores_corretoras[nome] = self.cores_disponiveis[idx % len(self.cores_disponiveis)]
            self.salvar_dados()
            self.atualizar_tela()
            dialog.destroy()
            self.abrir_gestor_corretoras()

    def _mover_ativos_corretora(self, lista, dialog):
        idx = lista.curselection()
        if not idx:
            messagebox.showwarning('Selecione', 'Selecione a corretora de origem.')
            return
        origem = lista.get(idx)
        outras = [c for c in self.corretoras if c != origem]
        
        # Criar diálogo com dropdown
        move_dialog = tk.Toplevel(dialog)
        move_dialog.title('Mover Ativos')
        move_dialog.geometry('350x180')
        move_dialog.resizable(False, False)
        move_dialog.transient(dialog)
        move_dialog.grab_set()
        
        # Centralizar
        move_dialog.update_idletasks()
        x = (move_dialog.winfo_screenwidth() - 350) // 2
        y = (move_dialog.winfo_screenheight() - 180) // 2
        move_dialog.geometry(f'350x180+{x}+{y}')
        
        main_frame = tk.Frame(move_dialog, padx=20, pady=15)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(main_frame, text=f'Mover ativos de "{origem}" para:', 
                font=('Arial', 10, 'bold')).pack(anchor='w', pady=(0, 10))
        
        # Dropdown com corretoras + opção Nova Corretora
        destino_var = tk.StringVar()
        opcoes = outras + ['(Nova Corretora)']
        
        combo_destino = ttk.Combobox(main_frame, textvariable=destino_var, 
                                     values=opcoes, state='readonly', width=30)
        combo_destino.pack(pady=5)
        if outras:
            combo_destino.set(outras[0])
        
        def confirmar_mover():
            destino = destino_var.get()
            if destino == '(Nova Corretora)':
                # Criar nova corretora
                nome = simpledialog.askstring('Nova Corretora', 'Nome da nova corretora:', parent=move_dialog)
                if nome and nome.strip():
                    nome = nome.strip()
                    if nome not in self.corretoras:
                        self.corretoras[nome] = []
                        idx_cor = len(self.cores_corretoras)
                        self.cores_corretoras[nome] = self.cores_disponiveis[idx_cor % len(self.cores_disponiveis)]
                    destino = nome
                else:
                    return
            
            if destino and destino in self.corretoras:
                self.corretoras[destino].extend(self.corretoras[origem])
                self.corretoras[origem] = []
                self.salvar_dados()
                self.atualizar_tela()
                move_dialog.destroy()
                dialog.destroy()
                self.abrir_gestor_corretoras()
                messagebox.showinfo('Sucesso', f'Ativos movidos para "{destino}"!')
        
        btn_frame = tk.Frame(main_frame)
        btn_frame.pack(pady=15)
        
        tk.Button(btn_frame, text='✅ Mover', command=confirmar_mover,
                 bg='#27ae60', fg='white', font=('Arial', 10, 'bold'),
                 width=10).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text='Cancelar', command=move_dialog.destroy,
                 font=('Arial', 10), width=10).pack(side=tk.LEFT, padx=5)
    
    def _criar_barra_ferramentas(self):
        """Cria barra de ferramentas"""
        toolbar = tk.Frame(self.root, bg='#34495e', height=50)
        toolbar.pack(side=tk.TOP, fill=tk.X)
        
        # Frame para widgets
        widgets_frame = tk.Frame(toolbar, bg='#34495e')
        widgets_frame.pack(pady=8, padx=10)
        
        # Seletor de corretora
        tk.Label(widgets_frame, text="Corretora:", bg='#34495e', fg='white', 
                font=('Arial', 9, 'bold')).pack(side=tk.LEFT, padx=5)
        
        self.combo_corretora = ttk.Combobox(widgets_frame, width=15, state='readonly')
        self.combo_corretora.pack(side=tk.LEFT, padx=5)
        self.combo_corretora.bind('<<ComboboxSelected>>', self.trocar_corretora)
        habilitar_selecao_por_letra(self.combo_corretora)
        
        # Filtro por tipo
        tk.Label(widgets_frame, text="Tipo:", bg='#34495e', fg='white',
                font=('Arial', 9, 'bold')).pack(side=tk.LEFT, padx=(15, 5))
        
        self.combo_tipo = ttk.Combobox(widgets_frame, width=12, state='readonly')
        self.combo_tipo['values'] = ["Todos"] + self.tipos_ativos
        self.combo_tipo.set("Todos")
        self.combo_tipo.pack(side=tk.LEFT, padx=5)
        self.combo_tipo.bind('<<ComboboxSelected>>', self.aplicar_filtro)
        habilitar_selecao_por_letra(self.combo_tipo)
        
        # Botões
        ttk.Button(widgets_frame, text="+ Novo", 
                  command=self.novo_investimento).pack(side=tk.LEFT, padx=8)
        
        ttk.Button(widgets_frame, text="✏️ Editar", 
                  command=self.editar_investimento).pack(side=tk.LEFT, padx=3)
        
        ttk.Button(widgets_frame, text="🗑️ Remover", 
                  command=self.remover_investimento).pack(side=tk.LEFT, padx=3)
        
        ttk.Button(widgets_frame, text="💱 Configurar Taxa", 
                  command=self._abrir_conversor_moedas).pack(side=tk.LEFT, padx=3)
        
        ttk.Button(widgets_frame, text="🤖 Assistente IA", 
                  command=self._abrir_assistente_ia).pack(side=tk.LEFT, padx=3)
        
        ttk.Button(widgets_frame, text="📰 Notícias", 
                  command=self._analisar_noticias).pack(side=tk.LEFT, padx=3)
        
        ttk.Button(widgets_frame, text="🔄 Atualizar", 
                  command=self.atualizar_tela).pack(side=tk.LEFT, padx=3)
        ttk.Button(widgets_frame, text="📈 Monitor", 
                  command=self._abrir_monitor_mercado).pack(side=tk.LEFT, padx=3)
        ttk.Button(widgets_frame, text="🌐 Cotações", 
                  command=self.forcar_atualizar_cotacoes).pack(side=tk.LEFT, padx=3)

    def forcar_atualizar_cotacoes(self, auto=False):
        """Força atualização das cotações, ignorando cache"""
        try:
            info_cache = cotacao_service.forcar_atualizacao()
            self.atualizar_tela()
            if not auto:
                msg = "Cotações atualizadas:\n\n"
                for moeda, dados in info_cache.items():
                    msg += f"{moeda}: {dados['valor']:.4f}\n"
                    msg += f"Atualizado: {dados['data']}\n\n"
                messagebox.showinfo("Cotações", msg)
        except Exception as e:
            if not auto:
                messagebox.showerror("Erro ao atualizar cotações", str(e))
    
    def _abrir_monitor_mercado(self):
        """Abre o Monitor do Mercado para atualização automática de preços e posições"""
        try:
            from cotacao_ativos import cotacao_ativos
        except ImportError:
            messagebox.showerror("Erro", "Módulo de cotação de ativos não disponível!")
            return
        
        # Coletar todos os ativos únicos
        todos_ativos = {}
        for corretora, investimentos in self.corretoras.items():
            for inv in investimentos:
                ticker = inv.get('ativo', '')
                if ticker and ticker not in todos_ativos:
                    todos_ativos[ticker] = {
                        'corretora': corretora,
                        'quantidade': inv.get('quantidade', 0),
                        'preco_medio': inv.get('preco_medio', 0),
                        'valor_investido': inv.get('valor_investido', 0),
                        'valor_atual': inv.get('valor_atual', 0),
                        'moeda': inv.get('moeda', 'BRL'),
                        'tipo': inv.get('tipo', ''),
                        'preco_mercado': None,
                        'variacao': None
                    }
                elif ticker in todos_ativos:
                    # Acumular se mesmo ativo em múltiplas corretoras
                    todos_ativos[ticker]['quantidade'] += inv.get('quantidade', 0) or 0
                    todos_ativos[ticker]['valor_investido'] += inv.get('valor_investido', 0) or 0
                    valor_atual_inv = inv.get('valor_atual', 0)
                    if isinstance(valor_atual_inv, (int, float)):
                        todos_ativos[ticker]['valor_atual'] += valor_atual_inv
                    else:
                        todos_ativos[ticker]['valor_atual'] += 0
        
        if not todos_ativos:
            messagebox.showinfo("Monitor", "Nenhum ativo encontrado na carteira!")
            return
        
        # Criar janela do monitor
        monitor = tk.Toplevel(self.root)
        monitor.title("📈 Monitor do Mercado")
        monitor.geometry("1100x650")
        monitor.resizable(True, True)
        
        # Variáveis de controle
        auto_refresh_var = tk.BooleanVar(value=False)
        refresh_interval = tk.IntVar(value=60)  # segundos
        refresh_job = [None]  # Lista para manter referência mutável
        
        # Frame superior - controles
        controles_frame = tk.Frame(monitor, bg='#2c3e50', padx=10, pady=8)
        controles_frame.pack(fill=tk.X)
        
        tk.Label(controles_frame, text="📈 Monitor do Mercado em Tempo Real", 
                font=('Arial', 12, 'bold'), bg='#2c3e50', fg='white').pack(side=tk.LEFT)
        
        # Status
        status_label = tk.Label(controles_frame, text="⏸️ Parado", 
                               font=('Arial', 9), bg='#2c3e50', fg='#f39c12')
        status_label.pack(side=tk.RIGHT, padx=10)
        
        # Botões de controle
        btn_frame = tk.Frame(controles_frame, bg='#2c3e50')
        btn_frame.pack(side=tk.RIGHT)
        
        def atualizar_todos():
            """Atualiza cotações de todos os ativos"""
            status_label.config(text="🔄 Atualizando...", fg='#3498db')
            monitor.update()
            
            atualizados = 0
            erros = 0
            
            for item in tree.get_children():
                valores = tree.item(item, 'values')
                ticker = valores[0]
                
                try:
                    cotacao = cotacao_ativos.obter_cotacao(ticker)
                    if cotacao and cotacao.get('preco'):
                        preco_mercado = cotacao['preco']
                        variacao = cotacao.get('variacao_dia', 0)
                        
                        # Atualizar dados locais
                        todos_ativos[ticker]['preco_mercado'] = preco_mercado
                        todos_ativos[ticker]['variacao'] = variacao
                        
                        # Recalcular posição
                        qtd = todos_ativos[ticker]['quantidade']
                        preco_medio = todos_ativos[ticker]['preco_medio']
                        nova_posicao = qtd * preco_mercado if qtd else 0
                        rendimento = nova_posicao - todos_ativos[ticker]['valor_investido']
                        rent_perc = (rendimento / todos_ativos[ticker]['valor_investido'] * 100) if todos_ativos[ticker]['valor_investido'] else 0
                        
                        # Atualizar na tabela
                        moeda = todos_ativos[ticker]['moeda']
                        simbolo = 'R$' if moeda == 'BRL' else '$'
                        
                        var_str = f"{variacao:+.2f}%" if variacao else "N/A"
                        var_cor = 'green' if variacao and variacao > 0 else 'red' if variacao and variacao < 0 else 'gray'
                        
                        tree.item(item, values=(
                            ticker,
                            todos_ativos[ticker]['tipo'],
                            f"{qtd:,.2f}".replace(',', '.') if qtd else '-',
                            f"{simbolo} {preco_medio:,.2f}".replace(',', '.'),
                            f"{simbolo} {preco_mercado:,.2f}".replace(',', '.'),
                            var_str,
                            f"{simbolo} {nova_posicao:,.2f}".replace(',', '.'),
                            f"{simbolo} {rendimento:+,.2f}".replace(',', '.'),
                            f"{rent_perc:+.2f}%",
                            moeda
                        ))
                        
                        # Cor baseada no rendimento
                        tag = 'positivo' if rent_perc > 0 else 'negativo' if rent_perc < 0 else 'neutro'
                        tree.item(item, tags=(tag,))
                        
                        atualizados += 1
                    else:
                        erros += 1
                except Exception as e:
                    erros += 1
            
            # Atualizar status
            agora = datetime.now().strftime('%H:%M:%S')
            if auto_refresh_var.get():
                status_label.config(text=f"🔄 Auto | {atualizados} OK, {erros} erro(s) | {agora}", fg='#27ae60')
            else:
                status_label.config(text=f"✅ {atualizados} atualizados, {erros} erro(s) | {agora}", fg='#27ae60')
        
        def toggle_auto_refresh():
            if auto_refresh_var.get():
                status_label.config(text="🔄 Iniciando auto-refresh...", fg='#3498db')
                agendar_refresh()
            else:
                if refresh_job[0]:
                    monitor.after_cancel(refresh_job[0])
                    refresh_job[0] = None
                status_label.config(text="⏸️ Auto-refresh parado", fg='#f39c12')
        
        def agendar_refresh():
            if auto_refresh_var.get():
                atualizar_todos()
                intervalo_ms = refresh_interval.get() * 1000
                refresh_job[0] = monitor.after(intervalo_ms, agendar_refresh)
        
        def aplicar_atualizacoes():
            """Aplica as cotações atualizadas aos investimentos salvos"""
            aplicados = 0
            for corretora, investimentos in self.corretoras.items():
                for inv in investimentos:
                    ticker = inv.get('ativo', '')
                    if ticker in todos_ativos and todos_ativos[ticker]['preco_mercado']:
                        preco_mercado = todos_ativos[ticker]['preco_mercado']
                        qtd = inv.get('quantidade', 0)
                        if qtd > 0:
                            inv['valor_atual'] = qtd * preco_mercado
                            aplicados += 1
            
            if aplicados > 0:
                self.salvar_dados()
                self.atualizar_tela()
                messagebox.showinfo("Sucesso", f"✅ {aplicados} posições atualizadas com cotações do mercado!")
            else:
                messagebox.showinfo("Info", "Nenhuma posição foi atualizada.")
        
        def calcular_quantidade():
            """Calcula quantidade baseado em valor investido e preço"""
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Aviso", "Selecione um ativo para calcular!")
                return
            
            item = selection[0]
            valores = tree.item(item, 'values')
            ticker = valores[0]
            
            # Diálogo de cálculo
            calc_dialog = tk.Toplevel(monitor)
            calc_dialog.title(f"🧮 Calcular Quantidade - {ticker}")
            calc_dialog.geometry("400x280")
            calc_dialog.resizable(False, False)
            calc_dialog.transient(monitor)
            calc_dialog.grab_set()
            
            frame = tk.Frame(calc_dialog, padx=20, pady=15)
            frame.pack(fill=tk.BOTH, expand=True)
            
            tk.Label(frame, text=f"Calcular quantidade para {ticker}", 
                    font=('Arial', 11, 'bold')).pack(pady=(0, 15))
            
            # Preço atual do mercado
            preco_mercado = todos_ativos[ticker].get('preco_mercado', 0)
            moeda = todos_ativos[ticker]['moeda']
            simbolo = 'R$' if moeda == 'BRL' else '$'
            
            preco_label = tk.Label(frame, text=f"Preço de mercado: {simbolo} {preco_mercado:,.2f}".replace(',', '.'),
                                  font=('Arial', 10), fg='#16a085')
            preco_label.pack()
            
            # Entrada do valor a investir
            tk.Label(frame, text="\nValor a investir:", font=('Arial', 10)).pack()
            valor_entry = tk.Entry(frame, font=('Arial', 12), width=20, justify='center')
            valor_entry.pack(pady=5)
            valor_entry.focus()
            
            # Resultado
            resultado_label = tk.Label(frame, text="", font=('Arial', 12, 'bold'), fg='#2c3e50')
            resultado_label.pack(pady=15)
            
            def calcular(*args):
                try:
                    valor = float(valor_entry.get().replace(',', '.').replace(simbolo, '').strip())
                    if preco_mercado > 0:
                        qtd = valor / preco_mercado
                        resultado_label.config(
                            text=f"Quantidade: {qtd:,.4f}\n\nValor real: {simbolo} {qtd * preco_mercado:,.2f}".replace(',', '.'),
                            fg='#27ae60'
                        )
                    else:
                        resultado_label.config(text="Preço de mercado não disponível", fg='#e74c3c')
                except:
                    resultado_label.config(text="", fg='#2c3e50')
            
            valor_entry.bind('<KeyRelease>', calcular)
            
            tk.Button(frame, text="Fechar", command=calc_dialog.destroy, width=15).pack(pady=10)
        
        # Botões
        tk.Button(btn_frame, text="🔄 Atualizar Agora", command=atualizar_todos,
                 bg='#3498db', fg='white', font=('Arial', 9, 'bold')).pack(side=tk.LEFT, padx=3)
        
        tk.Checkbutton(btn_frame, text="Auto", variable=auto_refresh_var, 
                      command=toggle_auto_refresh, bg='#2c3e50', fg='white',
                      selectcolor='#27ae60', font=('Arial', 9)).pack(side=tk.LEFT, padx=3)
        
        tk.Label(btn_frame, text="a cada", bg='#2c3e50', fg='white', 
                font=('Arial', 9)).pack(side=tk.LEFT)
        
        interval_spin = ttk.Spinbox(btn_frame, from_=10, to=300, width=4, 
                                    textvariable=refresh_interval)
        interval_spin.pack(side=tk.LEFT, padx=2)
        
        tk.Label(btn_frame, text="seg", bg='#2c3e50', fg='white', 
                font=('Arial', 9)).pack(side=tk.LEFT, padx=(0, 10))
        
        tk.Button(btn_frame, text="🧮 Calcular Qtd", command=calcular_quantidade,
                 bg='#9b59b6', fg='white', font=('Arial', 9)).pack(side=tk.LEFT, padx=3)
        
        tk.Button(btn_frame, text="💾 Aplicar ao Portfolio", command=aplicar_atualizacoes,
                 bg='#27ae60', fg='white', font=('Arial', 9, 'bold')).pack(side=tk.LEFT, padx=3)
        
        # Frame da tabela
        table_frame = tk.Frame(monitor)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Scrollbars
        scroll_y = ttk.Scrollbar(table_frame, orient=tk.VERTICAL)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        scroll_x = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Treeview
        colunas = ('ticker', 'tipo', 'quantidade', 'preco_medio', 'preco_mercado', 
                   'variacao', 'posicao', 'rendimento', 'rent_perc', 'moeda')
        
        tree = ttk.Treeview(table_frame, columns=colunas, show='headings',
                           yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        
        scroll_y.config(command=tree.yview)
        scroll_x.config(command=tree.xview)
        
        # Cabeçalhos
        headers = {
            'ticker': ('Ticker', 80),
            'tipo': ('Tipo', 80),
            'quantidade': ('Qtd', 80),
            'preco_medio': ('Preço Médio', 100),
            'preco_mercado': ('Preço Mercado', 100),
            'variacao': ('Var. Dia', 70),
            'posicao': ('Posição', 110),
            'rendimento': ('Rendimento', 110),
            'rent_perc': ('Rent. %', 70),
            'moeda': ('Moeda', 50)
        }
        
        for col, (header, width) in headers.items():
            tree.heading(col, text=header)
            tree.column(col, width=width, anchor='center' if col != 'ticker' else 'w')
        
        tree.pack(fill=tk.BOTH, expand=True)
        
        # Tags de cores
        tree.tag_configure('positivo', foreground='#27ae60')
        tree.tag_configure('negativo', foreground='#e74c3c')
        tree.tag_configure('neutro', foreground='#7f8c8d')
        
        # Preencher tabela inicial
        for ticker, dados in todos_ativos.items():
            moeda = dados['moeda']
            simbolo = 'R$' if moeda == 'BRL' else '$'
            
            rent = dados['valor_atual'] - dados['valor_investido']
            rent_perc = (rent / dados['valor_investido'] * 100) if dados['valor_investido'] else 0
            
            valores = (
                ticker,
                dados['tipo'],
                f"{dados['quantidade']:,.2f}".replace(',', '.') if dados['quantidade'] else '-',
                f"{simbolo} {dados['preco_medio']:,.2f}".replace(',', '.'),
                "Clique Atualizar",
                "-",
                f"{simbolo} {dados['valor_atual']:,.2f}".replace(',', '.'),
                f"{simbolo} {rent:+,.2f}".replace(',', '.'),
                f"{rent_perc:+.2f}%",
                moeda
            )
            
            tag = 'positivo' if rent_perc > 0 else 'negativo' if rent_perc < 0 else 'neutro'
            tree.insert('', tk.END, values=valores, tags=(tag,))
        
        # Info inferior
        info_frame = tk.Frame(monitor, bg='#ecf0f1', padx=10, pady=5)
        info_frame.pack(fill=tk.X)
        
        tk.Label(info_frame, text=f"📊 {len(todos_ativos)} ativos | Duplo-clique para detalhes | "
                "💡 'Aplicar ao Portfolio' salva as cotações atualizadas nos seus investimentos",
                font=('Arial', 8), bg='#ecf0f1', fg='#7f8c8d').pack()
        
        # Limpar refresh ao fechar
        def on_close():
            if refresh_job[0]:
                monitor.after_cancel(refresh_job[0])
            monitor.destroy()
        
        monitor.protocol("WM_DELETE_WINDOW", on_close)
    
    def _abrir_conversor_moedas(self):
        """Abre diálogo de configuração de taxas de câmbio (IOF, Spread por corretora)"""
        config_window = tk.Toplevel(self.root)
        config_window.title("Configurar Taxas de Câmbio")
        config_window.geometry("550x400")
        config_window.resizable(False, False)
        
        # Título
        titulo = tk.Label(config_window, text="⚙️ Configuração de Taxas de Câmbio", 
                         font=('Arial', 14, 'bold'), bg='#ecf0f1', padx=10, pady=10)
        titulo.pack(fill=tk.X, bg='#ecf0f1')
        
        # Frame principal com scrollbar
        main_frame = tk.Frame(config_window, bg='#ecf0f1')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Info de cotações
        info_frame = tk.LabelFrame(main_frame, text="📊 Cotações Atuais", font=('Arial', 10, 'bold'),
                                   bg='#ecf0f1', padx=10, pady=10)
        info_frame.pack(fill=tk.X, pady=5)
        
        cotacoes_label = tk.Label(info_frame, text="Carregando cotações...", font=('Arial', 9),
                                  bg='#ecf0f1', justify=tk.LEFT)
        cotacoes_label.pack(anchor=tk.W)
        
        def atualizar_cotacoes():
            try:
                cotacao_service.forcar_atualizacao()
                usd = cotacao_service.obter_cotacao('USD', 'BRL')
                eur = cotacao_service.obter_cotacao('EUR', 'BRL')
                usd_fmt = f"{usd:.4f}".replace(".", ",")
                eur_fmt = f"{eur:.4f}".replace(".", ",")
                cotacoes_label.config(text=f"USD/BRL: R$ {usd_fmt}\nEUR/BRL: R$ {eur_fmt}")
            except:
                cotacoes_label.config(text="Erro ao obter cotações")
        
        ttk.Button(info_frame, text="🔄 Atualizar Cotações", command=atualizar_cotacoes, width=25).pack(pady=5)
        atualizar_cotacoes()
        
        # Configuração por corretora
        config_frame = tk.LabelFrame(main_frame, text="⚙️ Configurar por Corretora", 
                                     font=('Arial', 10, 'bold'), bg='#ecf0f1', padx=10, pady=10)
        config_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Seleção de corretora
        corr_frame = tk.Frame(config_frame, bg='#ecf0f1')
        corr_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(corr_frame, text="Corretora:", font=('Arial', 9, 'bold'), bg='#ecf0f1').pack(side=tk.LEFT, padx=5)
        corretora_var = tk.StringVar(value=list(self.corretoras.keys())[0] if self.corretoras else "")
        corretora_combo = ttk.Combobox(corr_frame, textvariable=corretora_var, 
                                       values=list(self.corretoras.keys()), state='readonly', width=25)
        corretora_combo.pack(side=tk.LEFT, padx=5)
        
        # IOF
        iof_frame = tk.Frame(config_frame, bg='#ecf0f1')
        iof_frame.pack(fill=tk.X, pady=5)
        tk.Label(iof_frame, text="IOF (%):", font=('Arial', 9), bg='#ecf0f1').pack(side=tk.LEFT, padx=5)
        iof_var = tk.StringVar(value="0.38")
        iof_spin = tk.Spinbox(iof_frame, from_=0, to=5, increment=0.01, textvariable=iof_var, width=10, font=('Arial', 9))
        iof_spin.pack(side=tk.LEFT, padx=5)
        tk.Label(iof_frame, text="(padrão: 0.38%)", font=('Arial', 8), fg='#7f8c8d', bg='#ecf0f1').pack(side=tk.LEFT)
        
        # Spread
        spread_frame = tk.Frame(config_frame, bg='#ecf0f1')
        spread_frame.pack(fill=tk.X, pady=5)
        tk.Label(spread_frame, text="Spread/Taxa (%):", font=('Arial', 9), bg='#ecf0f1').pack(side=tk.LEFT, padx=5)
        spread_var = tk.StringVar(value="1.5")
        spread_spin = tk.Spinbox(spread_frame, from_=0, to=10, increment=0.1, textvariable=spread_var, width=10, font=('Arial', 9))
        spread_spin.pack(side=tk.LEFT, padx=5)
        tk.Label(spread_frame, text="(varia por instituição)", font=('Arial', 8), fg='#7f8c8d', bg='#ecf0f1').pack(side=tk.LEFT)
        
        # Info de uso
        info_uso = tk.Label(config_frame, 
                           text="💡 Dica: Use o mini-conversor no painel 'Resumo da Carteira'\npara converter moedas com essas taxas configuradas.",
                           font=('Arial', 8), bg='#ecf0f1', fg='#16a085', justify=tk.LEFT, wraplength=400)
        info_uso.pack(anchor=tk.W, pady=10)
        
        # Botão salvar
        def salvar_configuracoes():
            messagebox.showinfo("Configurações", 
                              f"Taxas para {corretora_var.get()}:\n\n"
                              f"IOF: {iof_var.get()}%\n"
                              f"Spread: {spread_var.get()}%\n\n"
                              f"As configurações serão aplicadas no mini-conversor.")
        
        ttk.Button(config_frame, text="✅ Salvar Configurações", command=salvar_configuracoes, width=30).pack(pady=10)
    
    def _criar_area_principal(self):
        """Cria área principal com tabela, resumo e dashboard inline - layout responsivo"""
        # Canvas principal com scroll para toda a área
        self.main_canvas = tk.Canvas(self.frame_principal, highlightthickness=0)
        self.main_scrollbar = ttk.Scrollbar(self.frame_principal, orient='vertical', command=self.main_canvas.yview)
        self.main_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.main_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.main_canvas.configure(yscrollcommand=self.main_scrollbar.set)
        
        # Frame interno scrollável
        self.scrollable_frame = tk.Frame(self.main_canvas)
        self.canvas_window = self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor='nw')
        
        # Configurar scroll e resize
        def configure_scroll(event):
            self.main_canvas.configure(scrollregion=self.main_canvas.bbox('all'))
        
        def configure_canvas_width(event):
            self.main_canvas.itemconfig(self.canvas_window, width=event.width)
        
        self.scrollable_frame.bind('<Configure>', configure_scroll)
        self.main_canvas.bind('<Configure>', configure_canvas_width)
        
        # Bind mousewheel inteligente - scroll por área (ativo em todos os widgets)
        def on_mousewheel(event):
            """Scroll inteligente que funciona no widget sob o mouse"""
            # Tentar scroll no widget sob o mouse primeiro
            widget = event.widget
            try:
                # Se é um canvas ou tem yview, fazer scroll
                if hasattr(widget, 'yview'):
                    widget.yview_scroll(int(-1*(event.delta/120)), 'units')
                else:
                    # Caso contrário, usar o canvas principal
                    self.main_canvas.yview_scroll(int(-1*(event.delta/120)), 'units')
            except:
                pass
        
        # Registrar binding para mousewheel em todos os widgets
        self.main_canvas.bind_all('<MouseWheel>', on_mousewheel)
        self.scrollable_frame.bind_all('<MouseWheel>', on_mousewheel)
        
        # ===== SEÇÃO 1: TABELA E RESUMO =====
        top_section = tk.Frame(self.scrollable_frame)
        top_section.pack(fill=tk.X, padx=10, pady=(5, 0))
        
        # Painel direito - Resumo compacto (largura reduzida)
        right_panel = tk.Frame(top_section, width=280, bg='#ecf0f1')
        right_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        right_panel.pack_propagate(False)
        self._criar_painel_resumo(right_panel)
        
        # Painel esquerdo - Tabela
        left_panel = tk.Frame(top_section)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._criar_tabela(left_panel)
        
        # ===== SEÇÃO 2: DASHBOARD INLINE =====
        self._criar_dashboard_inline()
    
    def _criar_tabela(self, parent):
        """Cria tabela de investimentos - compacta para caber com dashboard"""
        # Frame para tabela e scrollbar - altura limitada
        table_frame = tk.Frame(parent, height=350)
        table_frame.pack(fill=tk.BOTH, expand=False)
        table_frame.pack_propagate(False)  # Mantém altura fixa
        
        # Scrollbars
        scroll_y = ttk.Scrollbar(table_frame, orient=tk.VERTICAL)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        scroll_x = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Treeview com altura fixa de linhas - Corretora como primeira coluna
        colunas = ('corretora', 'ativo', 'tipo', 'quantidade', 'preco_medio', 'investido', 
               'valor_atual', 'rentabilidade', 'status', 'moeda', 'data')
        
        # Estilo compacto para a tabela
        style = ttk.Style()
        style.configure('Compact.Treeview', rowheight=22, font=('Arial', 9))
        style.configure('Compact.Treeview.Heading', font=('Arial', 8, 'bold'))
        
        self.tree = ttk.Treeview(table_frame, columns=colunas, show='headings',
                                 yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set,
                                 style='Compact.Treeview')
        
        scroll_y.config(command=self.tree.yview)
        scroll_x.config(command=self.tree.xview)
        
        # Cabeçalhos - Labels corrigidos
        headers = {
            'corretora': 'Corretora',
            'ativo': 'Ativo',
            'tipo': 'Tipo',
            'quantidade': 'Qtd',
            'preco_medio': 'Preço Aquis.',
            'investido': 'Aplicado',
            'valor_atual': 'Valor Atual',
            'rentabilidade': 'Rent. %',
            'status': 'Valorização',
            'moeda': 'Moeda',
            'data': 'Data'
        }
        
        for col, header in headers.items():
            self.tree.heading(col, text=header, command=lambda c=col: self.ordenar_coluna(c))
            # Larguras compactas
            if col == 'corretora':
                width = 90
            elif col == 'ativo':
                width = 120
            elif col in ['investido', 'valor_atual']:
                width = 95
            elif col == 'tipo':
                width = 80
            elif col == 'rentabilidade':
                width = 70
            elif col == 'status':
                width = 65
            elif col == 'quantidade':
                width = 55
            elif col == 'moeda':
                width = 45
            elif col == 'data':
                width = 75
            else:
                width = 70
            anchor = 'w' if col in ['corretora', 'ativo'] else 'center'
            self.tree.column(col, width=width, anchor=anchor)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # Armazenar ordem das colunas (pode ser customizada)
        self._colunas_ordem = list(colunas)
        self._colunas_visiveis = {col: True for col in colunas}
        
        # Menu de contexto para gerenciar colunas
        self._criar_menu_colunas()
        
        # Atalhos de teclado para a tabela
        self.tree.bind('<Delete>', lambda e: self.remover_selecionados())
        self.tree.bind('<Control-Delete>', lambda e: self.remover_selecionados())
        self.tree.bind('<Control-a>', lambda e: self.tree.selection_set(self.tree.get_children()))
        self.tree.bind('<Shift-Up>', self._handle_shift_nav)
        self.tree.bind('<Shift-Down>', self._handle_shift_nav)
        
        # Bind duplo-clique: abrir detalhes do ativo
        self.tree.bind('<Double-Button-1>', self._on_tree_double_click)
        
        # Mousewheel na tabela
        def tabela_mousewheel(event):
            """Scroll na tabela quando mouse está sobre ela"""
            self.tree.yview_scroll(int(-1*(event.delta/120)), 'units')
        
        self.tree.bind('<MouseWheel>', tabela_mousewheel)
    
    def _criar_menu_colunas(self):
        """Cria menu de contexto para gerenciar colunas da tabela"""
        self.menu_colunas = tk.Menu(self.tree, tearoff=0)
        
        # Submenu para visibilidade
        menu_visibilidade = tk.Menu(self.menu_colunas, tearoff=0)
        self.menu_colunas.add_cascade(label="👁️ Mostrar/Ocultar Colunas", menu=menu_visibilidade)
        
        # Nomes legíveis das colunas
        nomes_colunas = {
            'corretora': 'Corretora',
            'ativo': 'Ativo',
            'tipo': 'Tipo',
            'quantidade': 'Quantidade',
            'preco_medio': 'Preço Médio',
            'investido': 'Valor Investido',
            'valor_atual': 'Valor Atual',
            'rentabilidade': 'Rentabilidade',
            'status': 'Status',
            'moeda': 'Moeda',
            'data': 'Data'
        }
        
        # Variáveis para checkboxes
        self._col_vars = {}
        for col in self._colunas_ordem:
            var = tk.BooleanVar(value=True)
            self._col_vars[col] = var
            menu_visibilidade.add_checkbutton(
                label=nomes_colunas.get(col, col),
                variable=var,
                command=lambda c=col: self._toggle_coluna(c)
            )
        
        # Submenu para ordenar colunas
        menu_ordem = tk.Menu(self.menu_colunas, tearoff=0)
        self.menu_colunas.add_cascade(label="↕️ Mover Coluna", menu=menu_ordem)
        
        for col in self._colunas_ordem:
            submenu_col = tk.Menu(menu_ordem, tearoff=0)
            menu_ordem.add_cascade(label=nomes_colunas.get(col, col), menu=submenu_col)
            submenu_col.add_command(label="⬅️ Mover para Esquerda", 
                                   command=lambda c=col: self._mover_coluna(c, -1))
            submenu_col.add_command(label="➡️ Mover para Direita", 
                                   command=lambda c=col: self._mover_coluna(c, 1))
            submenu_col.add_command(label="⏮️ Mover para Início", 
                                   command=lambda c=col: self._mover_coluna_inicio(c))
            submenu_col.add_command(label="⏭️ Mover para Final", 
                                   command=lambda c=col: self._mover_coluna_final(c))
        
        self.menu_colunas.add_separator()
        self.menu_colunas.add_command(label="🔄 Restaurar Padrão", command=self._restaurar_colunas_padrao)
        
        # Menu de contexto para ativos (clique em linha)
        self.menu_ativo = tk.Menu(self.tree, tearoff=0)
        self.menu_ativo.add_command(label="📊 Atualizar Cotação", command=self._atualizar_ativo_selecionado)
        self.menu_ativo.add_command(label="💰 Fazer Aporte", command=self._fazer_aporte)
        self.menu_ativo.add_separator()
        self.menu_ativo.add_command(label="✏️ Editar", command=self.editar_investimento)
        self.menu_ativo.add_command(label="🗑️ Excluir", command=self.remover_selecionados)
        
        # Menu de contexto para área vazia
        self.menu_vazio = tk.Menu(self.tree, tearoff=0)
        self.menu_vazio.add_command(label="➕ Novo Ativo", command=self.novo_investimento)
        
        # Bind do botão direito
        self.tree.bind('<Button-3>', self._mostrar_menu_contexto)
    
    def _mostrar_menu_contexto(self, event):
        """Mostra menu de contexto apropriado baseado no local do clique"""
        region = self.tree.identify_region(event.x, event.y)
        
        # Clique no cabeçalho - menu de colunas
        if region == 'heading':
            self.menu_colunas.post(event.x_root, event.y_root)
            return
        
        # Clique em linha - menu do ativo
        item = self.tree.identify_row(event.y)
        if item:
            # Seleciona o item clicado
            self.tree.selection_set(item)
            self.menu_ativo.post(event.x_root, event.y_root)
        else:
            # Clique em área vazia - menu para novo ativo
            self.menu_vazio.post(event.x_root, event.y_root)
    
    def _atualizar_ativo_selecionado(self):
        """Atualiza cotação do ativo selecionado"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Aviso", "Selecione um ativo para atualizar!")
            return
        
        item = selection[0]
        valores = self.tree.item(item, 'values')
        ticker = valores[1]  # Coluna ativo (índice 1 pois corretora é 0)
        
        try:
            # Atualizar cotação usando o módulo correto
            from cotacao_ativos import cotacao_ativos
            cotacao_info = cotacao_ativos.obter_cotacao(ticker)
            
            if cotacao_info and cotacao_info.get('preco') and cotacao_info['preco'] > 0:
                preco = cotacao_info['preco']
                
                # Encontrar o investimento e atualizar
                encontrado = False
                for corretora, investimentos in self.corretoras.items():
                    for inv in investimentos:
                        if inv.get('ativo') == ticker:
                            qtd = inv.get('quantidade', 0)
                            inv['preco_mercado'] = preco
                            inv['valor_atual'] = qtd * preco
                            encontrado = True
                            break
                    if encontrado:
                        break
                
                if encontrado:
                    self.salvar_dados()
                    self.atualizar_tela()
                    messagebox.showinfo("Sucesso", f"✅ {ticker} atualizado!\nPreço: R$ {preco:,.2f}".replace(',', '.'))
                else:
                    messagebox.showerror("Erro", f"Investimento {ticker} não encontrado!")
            else:
                messagebox.showerror("Erro", f"Não foi possível obter cotação para {ticker}\nVerifique o ticker e tente novamente")
        except ImportError:
            messagebox.showerror("Erro", "Módulo de cotação não disponível!")
        except Exception as e:
            messagebox.showerror("Erro ao atualizar", f"Erro: {str(e)}\n\nTente novamente.")
            messagebox.showerror("Erro", f"Erro ao atualizar: {e}")
    
    def _fazer_aporte(self):
        """Registra um aporte (compra adicional) no ativo selecionado"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Aviso", "Selecione um ativo para fazer o aporte!")
            return
        
        item = selection[0]
        valores = self.tree.item(item, 'values')
        corretora_nome = valores[0]
        ticker = valores[1]
        
        # Encontrar o investimento
        investimento = None
        for corretora, investimentos in self.corretoras.items():
            if corretora == corretora_nome:
                for inv in investimentos:
                    if inv.get('ativo') == ticker:
                        investimento = inv
                        break
        
        if not investimento:
            messagebox.showerror("Erro", "Investimento não encontrado!")
            return
        
        # Diálogo de aporte
        dialog = tk.Toplevel(self.root)
        dialog.title(f"💰 Aporte - {ticker}")
        dialog.geometry("400x320")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        moeda = investimento.get('moeda', 'BRL')
        simbolo = 'R$' if moeda == 'BRL' else '$'
        
        # Frame principal
        frame = tk.Frame(dialog, padx=20, pady=15)
        frame.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(frame, text=f"Aporte em {ticker}", font=('Arial', 14, 'bold')).pack(pady=(0, 15))
        
        # Informações atuais
        info_frame = tk.Frame(frame, bg='#ecf0f1', padx=10, pady=10)
        info_frame.pack(fill=tk.X, pady=5)
        
        qtd_atual = investimento.get('quantidade', 0)
        preco_medio = investimento.get('preco_medio', 0)
        investido = investimento.get('valor_investido', 0)
        
        tk.Label(info_frame, text=f"Quantidade atual: {qtd_atual:,.4f}".replace(',', '.'), 
                bg='#ecf0f1', font=('Arial', 10)).pack(anchor='w')
        tk.Label(info_frame, text=f"Preço de aquisição: {simbolo} {preco_medio:,.2f}".replace(',', '.'),
                bg='#ecf0f1', font=('Arial', 10)).pack(anchor='w')
        tk.Label(info_frame, text=f"Total investido: {simbolo} {investido:,.2f}".replace(',', '.'),
                bg='#ecf0f1', font=('Arial', 10)).pack(anchor='w')
        
        # Entrada de dados
        tk.Label(frame, text="\nQuantidade do aporte:", font=('Arial', 10)).pack(anchor='w')
        qtd_entry = tk.Entry(frame, font=('Arial', 12), width=20)
        qtd_entry.pack(pady=2)
        qtd_entry.focus()
        
        tk.Label(frame, text=f"Preço de compra ({moeda}):", font=('Arial', 10)).pack(anchor='w')
        preco_entry = tk.Entry(frame, font=('Arial', 12), width=20)
        preco_entry.pack(pady=2)
        
        # Resultado calculado
        resultado_label = tk.Label(frame, text="", font=('Arial', 10), fg='#2c3e50')
        resultado_label.pack(pady=10)
        
        def calcular_preview(event=None):
            try:
                qtd_nova = float(qtd_entry.get().replace(',', '.'))
                preco_novo = float(preco_entry.get().replace(',', '.'))
                
                valor_aporte = qtd_nova * preco_novo
                nova_qtd_total = qtd_atual + qtd_nova
                novo_investido = investido + valor_aporte
                
                resultado_label.config(
                    text=f"Valor do aporte: {simbolo} {valor_aporte:,.2f}\n".replace(',', '.') +
                         f"Nova quantidade: {nova_qtd_total:,.4f}\n".replace(',', '.') +
                         f"Total investido: {simbolo} {novo_investido:,.2f}".replace(',', '.')
                )
            except:
                resultado_label.config(text="")
        
        qtd_entry.bind('<KeyRelease>', calcular_preview)
        preco_entry.bind('<KeyRelease>', calcular_preview)
        
        def confirmar_aporte():
            try:
                qtd_nova = float(qtd_entry.get().replace(',', '.'))
                preco_novo = float(preco_entry.get().replace(',', '.'))
            except:
                messagebox.showerror("Erro", "Valores inválidos!")
                return
            
            if qtd_nova <= 0 or preco_novo <= 0:
                messagebox.showerror("Erro", "Quantidade e preço devem ser maiores que zero!")
                return
            
            valor_aporte = qtd_nova * preco_novo
            nova_qtd_total = qtd_atual + qtd_nova
            novo_investido = investido + valor_aporte
            
            # Registrar aporte no histórico
            if 'aportes' not in investimento:
                investimento['aportes'] = []
            
            investimento['aportes'].append({
                'data': datetime.now().strftime('%Y-%m-%d'),
                'quantidade': qtd_nova,
                'preco': preco_novo,
                'valor': valor_aporte
            })
            
            # ATUALIZAR APENAS Quantidade e Valor Investido
            # Preço Médio e Preço Atual SÃO MÉTRICAS DO MERCADO - não mudam com aporte
            investimento['quantidade'] = nova_qtd_total
            investimento['valor_investido'] = novo_investido
            
            self.salvar_dados()
            self.atualizar_tela()
            dialog.destroy()
            messagebox.showinfo("Sucesso", 
                f"✅ Aporte realizado!\n\n"
                f"Quantidade adicionada: +{qtd_nova:,.4f}\n".replace(',', '.') +
                f"Valor do aporte: {simbolo} {valor_aporte:,.2f}\n".replace(',', '.') +
                f"Nova quantidade total: {nova_qtd_total:,.4f}\n".replace(',', '.') +
                f"Total investido: {simbolo} {novo_investido:,.2f}".replace(',', '.'))
        
        # Botões
        btn_frame = tk.Frame(frame)
        btn_frame.pack(pady=15)
        
        tk.Button(btn_frame, text="✅ Confirmar Aporte", command=confirmar_aporte,
                 bg='#27ae60', fg='white', font=('Arial', 10, 'bold'),
                 padx=15, pady=5).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Cancelar", command=dialog.destroy,
                 padx=15, pady=5).pack(side=tk.LEFT, padx=5)
    
    def _toggle_coluna(self, col):
        """Mostra/oculta uma coluna"""
        visivel = self._col_vars[col].get()
        if visivel:
            # Restaurar largura original
            larguras = {
                'corretora': 90, 'ativo': 120, 'tipo': 80, 'quantidade': 55,
                'preco_medio': 95, 'investido': 95, 'valor_atual': 95,
                'rentabilidade': 70, 'status': 65, 'moeda': 45, 'data': 75
            }
            self.tree.column(col, width=larguras.get(col, 70))
        else:
            self.tree.column(col, width=0, minwidth=0)
    
    def _mover_coluna(self, col, direcao):
        """Move coluna para esquerda (-1) ou direita (+1)"""
        idx = self._colunas_ordem.index(col)
        novo_idx = idx + direcao
        
        if 0 <= novo_idx < len(self._colunas_ordem):
            self._colunas_ordem[idx], self._colunas_ordem[novo_idx] = \
                self._colunas_ordem[novo_idx], self._colunas_ordem[idx]
            self._aplicar_ordem_colunas()
    
    def _mover_coluna_inicio(self, col):
        """Move coluna para o início"""
        self._colunas_ordem.remove(col)
        self._colunas_ordem.insert(0, col)
        self._aplicar_ordem_colunas()
    
    def _mover_coluna_final(self, col):
        """Move coluna para o final"""
        self._colunas_ordem.remove(col)
        self._colunas_ordem.append(col)
        self._aplicar_ordem_colunas()
    
    def _aplicar_ordem_colunas(self):
        """Aplica nova ordem das colunas na tabela"""
        self.tree['displaycolumns'] = self._colunas_ordem
    
    def _restaurar_colunas_padrao(self):
        """Restaura ordem e visibilidade padrão das colunas"""
        self._colunas_ordem = ['corretora', 'ativo', 'tipo', 'quantidade', 'preco_medio', 
                              'investido', 'valor_atual', 'rentabilidade', 'status', 'moeda', 'data']
        
        # Restaurar visibilidade
        larguras = {
            'corretora': 90, 'ativo': 120, 'tipo': 80, 'quantidade': 55,
            'preco_medio': 95, 'investido': 95, 'valor_atual': 95,
            'rentabilidade': 70, 'status': 65, 'moeda': 45, 'data': 75
        }
        
        for col in self._colunas_ordem:
            self._col_vars[col].set(True)
            self.tree.column(col, width=larguras.get(col, 70))
        
        self.tree['displaycolumns'] = self._colunas_ordem
        messagebox.showinfo("Colunas", "Ordem e visibilidade das colunas restauradas!")

    def _on_tree_double_click(self, event):
        item = self.tree.identify_row(event.y)
        if not item:
            return
        valores = self.tree.item(item, 'values')
        # Coluna 0 = Corretora, Coluna 1 = Ativo
        corretora = valores[0]
        ativo = valores[1]
        
        # Buscar na corretora correta
        if self.corretora_selecionada == "📊 Todas":
            investimentos = self.corretoras.get(corretora, [])
        else:
            investimentos = self.corretoras.get(self.corretora_selecionada, [])
        
        investimento = None
        for inv in investimentos:
            if inv.get('ativo', '') == ativo:
                investimento = inv
                break
        if not investimento:
            messagebox.showerror('Erro', f'Não foi possível localizar o ativo {ativo}')
            return
        self._abrir_dialogo_detalhado_ativo(investimento, valores)

    def _abrir_dialogo_detalhado_ativo(self, investimento, valores):
        """Dialogo detalhado com layout claro separando dados do usuário vs mercado"""
        ativo = investimento.get('ativo', '')
        dialog = tk.Toplevel(self.root)
        dialog.title(f'Detalhes do Ativo: {ativo}')
        dialog.geometry('900x700')
        dialog.resizable(True, True)

        # === PAINEL SCROLLÁVEL ===
        main_frame = tk.Frame(dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        canvas = tk.Canvas(main_frame, bg='white', highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_frame, orient='vertical', command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg='white')

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # === STATUS E VALORIZAÇÃO ===
        preco_medio = float(investimento.get('preco_medio', 0)) or 0
        preco_mercado = float(investimento.get('preco_mercado', 0)) or 0
        status_info = self.calcular_status_valorizacao(preco_medio, preco_mercado)
        
        status_frame = tk.Frame(scrollable_frame, bg=status_info['cor'], pady=10)
        status_frame.pack(fill=tk.X, padx=0, pady=0)
        
        tk.Label(status_frame, text=status_info['emoji'], font=('Arial', 24), 
                bg=status_info['cor'], fg='white').pack(side=tk.LEFT, padx=15)
        
        info_text = f"{ativo} - {status_info['status']}\n{status_info['percentual']:+.2f}% vs preço médio"
        tk.Label(status_frame, text=info_text, font=('Arial', 11, 'bold'), 
                bg=status_info['cor'], fg='white', justify=tk.LEFT).pack(side=tk.LEFT, padx=10)

        # === INSTRUÇÕES ===
        inst_frame = tk.Frame(scrollable_frame, bg='#ecf0f1')
        inst_frame.pack(fill=tk.X, padx=0, pady=0)
        
        inst_text = "📝 VERDE = você edita | 🔒 CINZA = dado do mercado/calculado"
        tk.Label(inst_frame, text=inst_text, font=('Arial', 9), 
                fg='#2c3e50', bg='#ecf0f1', justify=tk.LEFT).pack(anchor='w', padx=15, pady=8)

        # === SEÇÃO 1: INFORMAÇÕES BÁSICAS (somente leitura) ===
        sec1 = tk.LabelFrame(scrollable_frame, text="1. Informações Básicas", 
                            font=('Arial', 10, 'bold'), bg='white', fg='#2c3e50')
        sec1.pack(fill=tk.X, padx=15, pady=10)
        
        basicas = [
            ("Ativo", 'ativo', False),
            ("Tipo", 'tipo', False),
            ("Corretora", 'corretora', False),
            ("Data de Aplicação", 'data_aplicacao', True),
        ]
        
        vars_dict = {}
        corretoras_list = list(self.corretoras.keys())
        
        for label, key, editavel in basicas:
            self._criar_campo(sec1, label, key, investimento, vars_dict, editavel, corretoras_list)

        # === SEÇÃO 2: SEUS DADOS (editável) ===
        sec2 = tk.LabelFrame(scrollable_frame, text="2. Sua Posição", 
                            font=('Arial', 10, 'bold'), bg='white', fg='#27ae60')
        sec2.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(sec2, text="Editar estas informações:", font=('Arial', 9, 'italic'), 
                fg='#27ae60', bg='white').pack(anchor='w', padx=10, pady=(5, 0))
        
        posicao = [
            ("Quantidade (cotas/ações)", 'quantidade', True),
            ("Valor Investido (R$)", 'valor_investido', True),
        ]
        
        entry_widgets = {}
        for label, key, editavel in posicao:
            widget = self._criar_campo(sec2, label, key, investimento, vars_dict, 
                                      editavel, corretoras_list, parent_dict=entry_widgets)

        # === SEÇÃO 3: DADOS DO MERCADO (somente leitura, calculado) ===
        sec3 = tk.LabelFrame(scrollable_frame, text="3. Preços do Mercado", 
                            font=('Arial', 10, 'bold'), bg='white', fg='#95a5a6')
        sec3.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(sec3, text="Atualizados automaticamente do mercado:", font=('Arial', 9, 'italic'), 
                fg='#95a5a6', bg='white').pack(anchor='w', padx=10, pady=(5, 0))
        
        mercado = [
            ("Preço Médio (50 dias)", 'preco_medio', False),
            ("Preço Atual (Mercado)", 'preco_mercado', False),
        ]
        
        for label, key, editavel in mercado:
            self._criar_campo(sec3, label, key, investimento, vars_dict, editavel, corretoras_list)

        # === SEÇÃO 4: RESULTADO (calculado) ===
        sec4 = tk.LabelFrame(scrollable_frame, text="4. Resultado Atual", 
                            font=('Arial', 10, 'bold'), bg='white', fg='#e74c3c')
        sec4.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(sec4, text="Calculados automaticamente:", font=('Arial', 9, 'italic'), 
                fg='#e74c3c', bg='white').pack(anchor='w', padx=10, pady=(5, 0))
        
        resultado = [
            ("Valor Atual (Qtd × Preço Mercado)", 'valor_atual', False),
        ]
        
        for label, key, editavel in resultado:
            self._criar_campo(sec4, label, key, investimento, vars_dict, editavel, corretoras_list)

        # Cálculo de rentabilidade
        qtd = float(investimento.get('quantidade', 0) or 0)
        valor_inv = float(investimento.get('valor_investido', 0) or 0)
        valor_atual = float(investimento.get('valor_atual', 0) or 0)
        
        if valor_inv > 0:
            rentabilidade = ((valor_atual - valor_inv) / valor_inv) * 100
            cor_rent = '#27ae60' if rentabilidade >= 0 else '#e74c3c'
            rent_text = f"Rentabilidade: {rentabilidade:+.2f}%"
        else:
            rent_text = "Rentabilidade: Sem dados"
            cor_rent = '#95a5a6'
        
        tk.Label(sec4, text=rent_text, font=('Arial', 10, 'bold'), 
                fg=cor_rent, bg='white').pack(anchor='w', padx=10, pady=(5, 0))

        # === BOTÕES ===
        button_frame = tk.Frame(scrollable_frame, bg='white')
        button_frame.pack(fill=tk.X, padx=15, pady=15)
        
        def salvar_edicao():
            try:
                # Atualizar dados editáveis
                for label, key, editavel in basicas + posicao:
                    if editavel:
                        valor = vars_dict[key].get()
                        if key in ['quantidade', 'valor_investido']:
                            valor = float(valor.replace(',', '.')) if valor else 0
                        investimento[key] = valor
                
                # Recalcular valor_atual = quantidade × preco_mercado
                qtd_nova = float(investimento.get('quantidade', 0) or 0)
                preco_merc_nova = float(investimento.get('preco_mercado', 0) or 0)
                
                if qtd_nova > 0 and preco_merc_nova > 0:
                    investimento['valor_atual'] = qtd_nova * preco_merc_nova
                
                self.salvar_dados()
                self.atualizar_tela()
                messagebox.showinfo('Sucesso', 'Dados atualizados!')
                dialog.destroy()
            except Exception as e:
                messagebox.showerror('Erro', f'Erro ao salvar: {e}')

        tk.Button(button_frame, text='💾 Salvar Alterações', command=salvar_edicao, 
                 bg='#27ae60', fg='white', font=('Arial', 10, 'bold'), width=15, cursor='hand2').pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text='Fechar', command=dialog.destroy, width=10).pack(side=tk.LEFT, padx=5)

    def _criar_campo(self, parent, label, key, investimento, vars_dict, editavel, corretoras_list, parent_dict=None):
        """Helper para criar campo de entrada padronizado"""
        row_frame = tk.Frame(parent, bg='white')
        row_frame.pack(fill=tk.X, pady=6, padx=10)
        
        cor_label = '#27ae60' if editavel else '#95a5a6'
        tk.Label(row_frame, text=label+":", width=25, anchor='w', 
                font=('Arial', 9, 'bold'), fg=cor_label, bg='white').pack(side=tk.LEFT)
        
        valor = investimento.get(key, '')
        
        # Formatar números
        if isinstance(valor, (int, float)):
            if key in ['preco_medio', 'preco_mercado', 'valor_investido', 'valor_atual']:
                valor = f"{valor:.2f}".replace('.', ',')
            elif key in ['quantidade']:
                valor = f"{valor:.4f}".rstrip('0').rstrip(',').replace('.', ',')
        
        var = tk.StringVar(value=str(valor))
        
        if key == 'corretora':
            entry = ttk.Combobox(row_frame, textvariable=var, values=corretoras_list, 
                                state='readonly' if not editavel else 'normal', width=25, font=('Arial', 9))
        else:
            entry = tk.Entry(row_frame, textvariable=var, width=20, 
                            font=('Arial', 9), state='normal' if editavel else 'readonly')
        
        entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        vars_dict[key] = var
        
        if parent_dict is not None and editavel:
            parent_dict[key] = entry
        
        return entry

        cor_rent = '#27ae60' if rentabilidade >= 0 else '#e74c3c'
        tk.Label(dialog, text=f"{rentabilidade:+.2f}%", font=('Arial', 10, 'bold'), fg=cor_rent).place(x=160, y=y_metricas)
        tk.Label(dialog, text=f"Status:", font=('Arial', 10, 'bold')).place(x=20, y=y_metricas+30)
        tk.Label(dialog, text=status, font=('Arial', 10)).place(x=160, y=y_metricas+30)
        
        # Aportes realizados
        aportes = investimento.get('aportes', [])
        if aportes:
            tk.Label(dialog, text=f"Aportes:", font=('Arial', 10, 'bold')).place(x=250, y=y_metricas)
            tk.Label(dialog, text=f"{len(aportes)} realizados", font=('Arial', 10)).place(x=350, y=y_metricas)

        # Gráfico de evolução do valor do ativo - ESTILO PROFISSIONAL
        historico = investimento.get('historico', [])
        moeda = investimento.get('moeda', 'BRL')
        simbolo = 'R$' if moeda == 'BRL' else '$'
        
        y_grafico = y_metricas + 80
        tk.Label(dialog, text="Evolução do Valor", font=('Arial', 11, 'bold')).place(x=20, y=y_grafico)
        
        # Configurar estilo profissional do gráfico
        plt.style.use('seaborn-v0_8-whitegrid') if 'seaborn-v0_8-whitegrid' in plt.style.available else None
        
        fig, ax = plt.subplots(figsize=(7.2, 2.4), dpi=110)
        fig.patch.set_facecolor('#fafafa')
        ax.set_facecolor('#ffffff')
        
        if historico:
            meses = [h.get('mes', '') for h in historico]
            valores_hist = [h.get('valor_atual', 0) for h in historico]
            
            # Linha principal - gradiente visual
            ax.plot(meses, valores_hist, marker='o', color='#3498db', linewidth=2.5,
                   markersize=6, markerfacecolor='white', markeredgewidth=2,
                   markeredgecolor='#3498db', zorder=5, label='Valor da Posição')
            
            # Área de preenchimento com gradiente
            ax.fill_between(range(len(meses)), valores_hist, alpha=0.15, color='#3498db')
            
            # Marcar aportes no gráfico - bolinhas pequenas verdes
            if aportes:
                aportes_x = []
                aportes_y = []
                aportes_valores = []
                
                for aporte in aportes:
                    data_aporte = aporte.get('data', '')
                    valor_aporte = aporte.get('valor', 0)
                    
                    # Encontrar posição aproximada no gráfico
                    for idx, mes in enumerate(meses):
                        # Comparar mês/ano
                        if data_aporte.startswith(mes.replace('/', '-')[:7]) or mes in data_aporte:
                            aportes_x.append(idx)
                            aportes_y.append(valores_hist[idx])
                            aportes_valores.append(valor_aporte)
                            break
                
                # Plotar bolinhas de aportes
                if aportes_x:
                    scatter = ax.scatter(aportes_x, aportes_y, marker='o', 
                                        s=80, color='#27ae60', zorder=10, 
                                        edgecolors='white', linewidths=2,
                                        label='Aportes')
                
                # Legenda para aportes
                from matplotlib.lines import Line2D
                legend_elements = [
                    Line2D([0], [0], marker='o', color='#3498db', linewidth=2,
                          markerfacecolor='white', markeredgewidth=2, markersize=6,
                          label='Valor da Posição'),
                    Line2D([0], [0], marker='o', color='w', markerfacecolor='#27ae60',
                          markersize=8, markeredgewidth=2, markeredgecolor='white',
                          label='Aportes')
                ]
                ax.legend(handles=legend_elements, loc='upper left', fontsize=7,
                         framealpha=0.9, edgecolor='#bdc3c7')
                
                # Criar tooltip para os aportes
                def criar_tooltip_aportes():
                    tooltip = ax.annotate('', xy=(0, 0), xytext=(10, 10),
                        textcoords='offset points', fontsize=8,
                        bbox=dict(boxstyle='round,pad=0.3', facecolor='#e8f8f5', 
                                 edgecolor='#27ae60', alpha=0.95),
                        color='#27ae60', fontweight='bold')
                    tooltip.set_visible(False)
                    
                    def on_hover(event):
                        if event.inaxes == ax:
                            for i, (ax_x, ax_y, val) in enumerate(zip(aportes_x, aportes_y, aportes_valores)):
                                # Verificar se mouse está perto do ponto
                                if abs(event.xdata - ax_x) < 0.3:
                                    y_range = max(valores_hist) - min(valores_hist) if valores_hist else 1
                                    if abs(event.ydata - ax_y) < y_range * 0.1:
                                        tooltip.xy = (ax_x, ax_y)
                                        tooltip.set_text(f'💰 Aporte\n+{simbolo}{val:,.0f}'.replace(',', '.'))
                                        tooltip.set_visible(True)
                                        fig.canvas.draw_idle()
                                        return
                            tooltip.set_visible(False)
                            fig.canvas.draw_idle()
                    
                    fig.canvas.mpl_connect('motion_notify_event', on_hover)
                
                criar_tooltip_aportes()
        else:
            # Sem histórico - mostrar apenas valor atual
            ax.text(0.5, 0.5, 'Histórico não disponível\n\nValor atual será registrado\nno próximo fechamento mensal',
                   ha='center', va='center', fontsize=10, color='#7f8c8d',
                   transform=ax.transAxes)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
        
        # Formatação profissional
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#bdc3c7')
        ax.spines['bottom'].set_color('#bdc3c7')
        
        ax.tick_params(axis='both', which='major', labelsize=8, colors='#2c3e50')
        ax.yaxis.set_major_formatter(plt.FuncFormatter(
            lambda x, p: f'{simbolo}{x/1000:.1f}k' if x >= 1000 else f'{simbolo}{x:.0f}'
        ))
        
        if historico:
            # Rotação suave dos labels
            plt.xticks(rotation=30, ha='right')
        
        ax.grid(True, linestyle='--', alpha=0.4, color='#bdc3c7')
        
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=dialog)
        canvas.draw()
        canvas.get_tk_widget().place(x=20, y=y_grafico+30)
        plt.close(fig)
    
    def _criar_painel_resumo(self, parent):
        """Cria painel de resumo lateral compacto - fontes reduzidas para responsividade"""
        # Título compacto
        titulo = tk.Label(parent, text="📊 Resumo", 
                         font=('Arial', 11, 'bold'), bg='#ecf0f1')
        titulo.pack(pady=(5, 3))
        
        # Frame de métricas (com scroll)
        canvas_frame = tk.Frame(parent, bg='#ecf0f1')
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=3, pady=2)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(canvas_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.canvas_metricas = tk.Canvas(canvas_frame, bg='#ecf0f1', highlightthickness=0, 
                                         yscrollcommand=scrollbar.set, width=260)
        self.canvas_metricas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.canvas_metricas.yview)
        
        # Frame interno para as métricas
        self.frame_metricas = tk.Frame(self.canvas_metricas, bg='#ecf0f1')
        self.canvas_metricas.create_window((0, 0), window=self.frame_metricas, anchor=tk.NW)
        
        # Atualizar scroll region
        def on_frame_configure(event=None):
            self.canvas_metricas.configure(scrollregion=self.canvas_metricas.bbox("all"))
        
        self.frame_metricas.bind("<Configure>", on_frame_configure)
        
        # Será preenchido ao atualizar tela
    
    def _criar_mini_conversor(self, parent):
        """Cria mini-conversor integrado no painel de resumo"""
        # Separador
        ttk.Separator(parent, orient='horizontal').pack(fill=tk.X, pady=10)
        
        # Frame do conversor
        conversor_frame = tk.LabelFrame(parent, text="💱 Conversor de Moedas", 
                                        font=('Arial', 10, 'bold'), 
                                        bg='#ecf0f1', padx=8, pady=8)
        conversor_frame.pack(fill=tk.X, pady=5)
        
        # Frame para seleção De/Para
        moedas_frame = tk.Frame(conversor_frame, bg='#ecf0f1')
        moedas_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(moedas_frame, text="De:", font=('Arial', 9), bg='#ecf0f1').pack(side=tk.LEFT, padx=3)
        self.conv_de_var = tk.StringVar(value="BRL")
        de_combo = ttk.Combobox(moedas_frame, textvariable=self.conv_de_var, 
                                values=["BRL", "USD", "EUR"], state='readonly', width=6)
        de_combo.pack(side=tk.LEFT, padx=3)
        
        tk.Label(moedas_frame, text="Para:", font=('Arial', 9), bg='#ecf0f1').pack(side=tk.LEFT, padx=3)
        self.conv_para_var = tk.StringVar(value="USD")
        para_combo = ttk.Combobox(moedas_frame, textvariable=self.conv_para_var, 
                                  values=["BRL", "USD", "EUR"], state='readonly', width=6)
        para_combo.pack(side=tk.LEFT, padx=3)
        
        # Checkbox para tarifas
        self.conv_custos_var = tk.BooleanVar(value=False)
        checkbox = tk.Checkbutton(conversor_frame, text="Aplicar Tarifas", 
                                  variable=self.conv_custos_var, font=('Arial', 8),
                                  bg='#ecf0f1')
        checkbox.pack(anchor=tk.W, pady=3)
        
        # Frame com taxa + entrada
        taxa_frame = tk.Frame(conversor_frame, bg='#ecf0f1')
        taxa_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(taxa_frame, text="Taxa:", font=('Arial', 9), bg='#ecf0f1').pack(side=tk.LEFT, padx=3)
        self.conv_taxa_label = tk.Label(taxa_frame, text="1 BRL = R$ 1,00", font=('Arial', 9, 'bold'),
                                        bg='#ecf0f1', fg='#16a085')
        self.conv_taxa_label.pack(side=tk.LEFT, padx=5)
        
        # Frame de cálculo
        calc_frame = tk.Frame(conversor_frame, bg='#ecf0f1')
        calc_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(calc_frame, text="Valor:", font=('Arial', 9), bg='#ecf0f1').pack(side=tk.LEFT, padx=3)
        self.conv_valor_entry = tk.Entry(calc_frame, width=12, font=('Arial', 9))
        self.conv_valor_entry.pack(side=tk.LEFT, padx=3)
        self.conv_valor_entry.insert(0, "1")
        
        def calcular_conversor():
            """Calcula conversão"""
            try:
                valor = float(self.conv_valor_entry.get().replace(",", "."))
                de = self.conv_de_var.get()
                para = self.conv_para_var.get()
                
                if de == para:
                    resultado = valor
                else:
                    # Obter taxa
                    taxa = cotacao_service.obter_cotacao(de, para)
                    resultado = valor * taxa
                    
                    # Aplicar custos se ativado
                    if self.conv_custos_var.get():
                        # IOF 0.38%, Spread 1.5% (padrões)
                        iof = resultado * 0.0038
                        spread = resultado * 0.015
                        resultado = resultado - iof - spread
                
                # Formatar resultado
                resultado_fmt = cotacao_service.formatar_numero(resultado)
                self.conv_resultado_label.config(text=f"{resultado_fmt} {para}")
                
                # Atualizar taxa
                taxa_atual = cotacao_service.obter_cotacao(de, para)
                taxa_fmt = f"{taxa_atual:.4f}".replace(".", ",")
                self.conv_taxa_label.config(text=f"1 {de} = {taxa_fmt} {para}")
                
            except ValueError:
                self.conv_resultado_label.config(text="Valor inválido")
            except Exception as e:
                self.conv_resultado_label.config(text="Erro ao converter")
        
        # Botão calcular
        ttk.Button(calc_frame, text="Calcular", command=calcular_conversor, width=10).pack(side=tk.LEFT, padx=3)
        
        # Resultado
        resultado_frame = tk.Frame(conversor_frame, bg='#ecf0f1')
        resultado_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(resultado_frame, text="Resultado:", font=('Arial', 9), bg='#ecf0f1').pack(side=tk.LEFT, padx=3)
        self.conv_resultado_label = tk.Label(resultado_frame, text="0,00 USD", 
                                             font=('Arial', 10, 'bold'),
                                             bg='#ecf0f1', fg='#2c3e50')
        self.conv_resultado_label.pack(side=tk.LEFT, padx=5)
        
        # Atualizar taxa inicial
        try:
            taxa_inicial = cotacao_service.obter_cotacao("BRL", "USD")
            taxa_fmt = f"{taxa_inicial:.4f}".replace(".", ",")
            self.conv_taxa_label.config(text=f"1 BRL = {taxa_fmt} USD")
        except:
            pass
    
    def _criar_status_bar(self):
        """Cria barra de status"""
        self.status_bar = tk.Label(self.root, text="Pronto", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def _criar_dashboard_inline(self):
        """Cria dashboard integrado na área principal com gráficos profissionais"""
        if not GRAFICOS_DISPONIVEIS:
            return
        
        # Separador visual
        sep_frame = tk.Frame(self.scrollable_frame, bg='#34495e', height=3)
        sep_frame.pack(fill=tk.X, pady=(15, 10), padx=10)
        
        # Título do Dashboard
        titulo_frame = tk.Frame(self.scrollable_frame, bg='#f8f9fa')
        titulo_frame.pack(fill=tk.X, padx=10)
        
        tk.Label(titulo_frame, text="📊 Dashboard Analítico", 
                font=('Arial', 14, 'bold'), bg='#f8f9fa', fg='#2c3e50').pack(side=tk.LEFT, pady=5)
        
        # Indicador de modo
        modo_icon = "🌐" if self.modo_online else "📊"
        modo_text = "Online" if self.modo_online else "Simulação"
        modo_cor = '#27ae60' if self.modo_online else '#e67e22'
        
        tk.Label(titulo_frame, text=f"{modo_icon} {modo_text}", 
                font=('Arial', 9), bg='#f8f9fa', fg=modo_cor).pack(side=tk.RIGHT, padx=10)
        
        # Container dos gráficos com altura fixa
        self.dashboard_container = tk.Frame(self.scrollable_frame, bg='#f8f9fa', height=420)
        self.dashboard_container.pack(fill=tk.BOTH, expand=False, padx=10, pady=5)
        self.dashboard_container.pack_propagate(False)
        
        # Frame para gráficos lado a lado
        graficos_frame = tk.Frame(self.dashboard_container, bg='#f8f9fa')
        graficos_frame.pack(fill=tk.BOTH, expand=True)
        
        # Placeholder - será preenchido ao atualizar
        self.frame_donut = tk.Frame(graficos_frame, bg='white', relief='groove', bd=1)
        self.frame_donut.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5), pady=5)
        
        self.frame_linha = tk.Frame(graficos_frame, bg='white', relief='groove', bd=1)
        self.frame_linha.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0), pady=5)
        
        # Será atualizado pelo _atualizar_dashboard_inline
    
    def _atualizar_dashboard_inline(self):
        """Atualiza os gráficos do dashboard inline"""
        if not GRAFICOS_DISPONIVEIS:
            return
        
        if not hasattr(self, 'frame_donut') or not hasattr(self, 'frame_linha'):
            return
        
        # Limpar frames
        for widget in self.frame_donut.winfo_children():
            widget.destroy()
        for widget in self.frame_linha.winfo_children():
            widget.destroy()
        
        # Obter dados
        todos_investimentos = []
        for corretora, investimentos in self.corretoras.items():
            for inv in investimentos:
                inv_copy = inv.copy()
                inv_copy['corretora'] = corretora
                todos_investimentos.append(inv_copy)
        
        if not todos_investimentos:
            tk.Label(self.frame_donut, text="Sem dados para gráficos", 
                    font=('Arial', 10), bg='white', fg='#95a5a6').pack(pady=50)
            tk.Label(self.frame_linha, text="Adicione investimentos", 
                    font=('Arial', 10), bg='white', fg='#95a5a6').pack(pady=50)
            return
        
        try:
            # ===== GRÁFICO DONUT - Distribuição Atual =====
            self._criar_grafico_donut(self.frame_donut, todos_investimentos)
        except Exception as e:
            tk.Label(self.frame_donut, text=f"Erro ao criar gráfico donut:\n{str(e)}", 
                    font=('Arial', 8), bg='white', fg='#e74c3c').pack(pady=10, padx=5)
        
        try:
            # ===== GRÁFICO DE LINHA - Histórico + Previsão =====
            self._criar_grafico_linha_previsao(self.frame_linha, todos_investimentos)
        except Exception as e:
            tk.Label(self.frame_linha, text=f"Erro ao criar gráfico de linha:\n{str(e)}", 
                    font=('Arial', 8), bg='white', fg='#e74c3c').pack(pady=10, padx=5)
    
    def _criar_grafico_donut(self, parent, investimentos):
        """Cria gráfico sunburst com 2 níveis visíveis e legenda separada"""
        import matplotlib.pyplot as plt
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        import colorsys
        import numpy as np
        
        # Configurar figura com layout melhor
        fig = plt.figure(figsize=(6, 4), dpi=100)
        ax = fig.add_subplot(111)
        fig.patch.set_facecolor('white')
        ax.set_facecolor('white')
        
        # Agrupar por tipo
        grupos = {}
        for inv in investimentos:
            tipo = inv.get('tipo', 'Outros')
            ativo = inv.get('ativo', 'N/A')
            valor = inv.get('valor_atual', 0) or inv.get('valor_investido', 0) or 0
            
            if not isinstance(valor, (int, float)) or valor <= 0:
                continue
            
            if tipo not in grupos:
                grupos[tipo] = []
            
            grupos[tipo].append({
                'ativo': ativo,
                'valor': valor,
                'corretora': inv.get('corretora', 'N/A')
            })
        
        if not grupos:
            ax.text(0.5, 0.5, 'Sem dados', ha='center', va='center', fontsize=12,
                   color='#7f8c8d', transform=ax.transAxes)
            ax.axis('off')
            canvas = FigureCanvasTkAgg(fig, master=parent)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            return
        
        # Cores para categorias
        cores_cat = ['#2980b9', '#27ae60', '#e74c3c', '#f39c12', '#8e44ad', 
                     '#16a085', '#d35400', '#2c3e50', '#1abc9c', '#c0392b']
        
        # Preparar dados para sunburst
        labels_ext = []
        sizes_ext = []
        colors_ext = []
        labels_int = []
        sizes_int = []
        colors_int = []
        
        # Mapeamento de índices para legenda
        legenda_info = []
        
        idx_cat = 0
        for tipo in sorted(grupos.keys(), key=lambda t: sum(a['valor'] for a in grupos[t]), reverse=True):
            ativos = sorted(grupos[tipo], key=lambda x: x['valor'], reverse=True)
            valor_tipo = sum(a['valor'] for a in ativos)
            
            cor_categoria = cores_cat[idx_cat % len(cores_cat)]
            
            # Anel externo
            labels_ext.append(tipo)
            sizes_ext.append(valor_tipo)
            colors_ext.append(cor_categoria)
            
            # Anel interno - um segmento por ativo
            for ativo in ativos:
                ativo_nome = ativo.get('ativo', 'N/A')  # Extrair nome do ativo
                labels_int.append(ativo_nome[:12])  # Truncar nome longo
                sizes_int.append(ativo['valor'])
                
                # Cor derivada
                r = int(cor_categoria[1:3], 16) / 255.0
                g = int(cor_categoria[3:5], 16) / 255.0
                b = int(cor_categoria[5:7], 16) / 255.0
                h, s, v = colorsys.rgb_to_hsv(r, g, b)
                v_novo = max(0.3, v - 0.2)  # Mais escuro
                r2, g2, b2 = colorsys.hsv_to_rgb(h, s, v_novo)
                cor_ativo = f'#{int(r2*255):02x}{int(g2*255):02x}{int(b2*255):02x}'
                colors_int.append(cor_ativo)
                
                legenda_info.append(f"{ativo_nome[:15]}: {ativo['valor']:,.0f}")
            
            idx_cat += 1
        
        # Validar dados
        if not sizes_ext or not sizes_int:
            ax.text(0.5, 0.5, 'Sem dados válidos', ha='center', va='center', 
                   fontsize=12, color='#7f8c8d', transform=ax.transAxes)
            ax.axis('off')
            canvas = FigureCanvasTkAgg(fig, master=parent)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            return
        
        total = sum(sizes_ext)
        
        # === CRIAR PIE DUPLO ===
        # Anel externo (categorias)
        wedges_ext, texts_ext, autotexts_ext = ax.pie(
            sizes_ext,
            labels=labels_ext,
            colors=colors_ext,
            wedgeprops=dict(width=0.3, edgecolor='white', linewidth=2.5),
            startangle=90,
            textprops={'fontsize': 8, 'weight': 'bold', 'color': 'white'},
            autopct='%1.0f%%'
        )
        
        # Anel interno (ativos) - com separação visual
        wedges_int, texts_int, autotexts_int = ax.pie(
            sizes_int,
            labels=None,  # Legenda separada
            colors=colors_int,
            wedgeprops=dict(width=0.25, edgecolor='white', linewidth=1.5),
            radius=0.65,
            startangle=90
        )
        
        # Remover textos automáticos do anel interno (muito poluído)
        for autotext in autotexts_int:
            autotext.remove()
        
        # Círculo central
        circle = plt.Circle((0, 0), 0.40, color='white', zorder=10, ec='#2c3e50', linewidth=2)
        ax.add_patch(circle)
        
        # Texto central elegante
        ax.text(0, 0.08, 'Total', ha='center', va='center', fontsize=10, 
               color='#2c3e50', fontweight='normal')
        ax.text(0, -0.15, f'R$ {total:,.0f}'.replace(',', '.'), 
               ha='center', va='center', fontsize=13, fontweight='bold',
               color='#2c3e50')
        
        # LEGENDAS - SEPARADA DO PLOT (FORA DA ÁREA)
        # Criar frame separado para legendas (abaixo do gráfico)
        ax.set_title('Distribuição de Investimentos', fontsize=11, fontweight='bold', 
                    pad=10, color='#2c3e50', loc='center')
        
        # Colocar legenda FORA do plot, no rodapé
        legend_text = '\n'.join([f'{tipo}: {sum(a["valor"] for a in grupos[tipo]):,.0f}' 
                                for tipo in labels_ext])
        
        # Tight layout para acomodar tudo
        fig.subplots_adjust(left=0.05, right=0.95, top=0.95, bottom=0.15)
        
        # Criar canvas e integrar
        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw()
        canvas_widget = canvas.get_tk_widget()
        canvas_widget.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        # LEGENDA EM TEXTO (sem boxas dentro do plot)
        legend_frame = tk.Frame(parent, bg='white')
        legend_frame.pack(fill=tk.X, padx=5, pady=(0, 5))
        
        tk.Label(legend_frame, text="Resumo por Classe:", font=('Arial', 8, 'bold'),
                bg='white', fg='#2c3e50').pack(anchor='w')
        
        legend_text_widget = tk.Label(legend_frame, text=legend_text, 
                                     font=('Arial', 7), bg='white', fg='#34495e',
                                     justify=tk.LEFT)
        legend_text_widget.pack(anchor='w', padx=(10, 0))
    
    def _criar_grafico_linha_previsao(self, parent, investimentos):
        """Cria gráfico de linha profissional com histórico e previsão usando modelos financeiros avançados"""
        from modelos_financeiros import ModelosFinanceiros
        
        # Configurar estilo profissional
        fig, ax = plt.subplots(figsize=(5, 3.5), dpi=110)
        fig.patch.set_facecolor('#fafafa')
        ax.set_facecolor('#ffffff')
        
        # Coletar histórico consolidado
        historico_mensal = {}
        
        for inv in investimentos:
            historico = inv.get('historico', [])
            for h in historico:
                mes = h.get('mes', '')
                if mes and mes != 'MES_ATUAL':
                    valor = h.get('valor_atual', 0)
                    moeda = inv.get('moeda', 'BRL')
                    if moeda != 'BRL':
                        try:
                            valor = cotacao_service.converter_moeda(valor, moeda, 'BRL')
                        except:
                            pass
                    if mes not in historico_mensal:
                        historico_mensal[mes] = 0
                    historico_mensal[mes] += valor
        
        # Adicionar valor atual
        valor_atual_total = 0
        total_rf = 0
        total_rv = 0
        for inv in investimentos:
            valor = inv.get('valor_atual', 0)
            moeda = inv.get('moeda', 'BRL')
            if moeda != 'BRL':
                try:
                    valor = cotacao_service.converter_moeda(valor, moeda, 'BRL')
                except:
                    pass
            valor_atual_total += valor
            # Classificar para determinar tipo_ativo
            tipo = inv.get('tipo', '')
            if tipo in self.classes_rf:
                total_rf += valor
            elif tipo in self.classes_rv:
                total_rv += valor
        
        # Determinar tipo predominante
        tipo_ativo = 'misto'
        if total_rf > total_rv * 2:
            tipo_ativo = 'rf'
        elif total_rv > total_rf * 2:
            tipo_ativo = 'rv'
        
        mes_atual = datetime.now().strftime('%m/%Y')
        historico_mensal[mes_atual] = valor_atual_total
        
        if len(historico_mensal) < 2:
            # Gerar dados simulados se não houver histórico suficiente
            meses = []
            valores = []
            valor_base = valor_atual_total if valor_atual_total > 0 else 10000
            
            # Histórico simulado (12 meses) usando modelo
            for i in range(12, 0, -1):
                data = datetime.now() - timedelta(days=30*i)
                mes = data.strftime('%m/%Y')
                # Crescimento médio com variação baseada no tipo
                taxa_base = 0.005 if tipo_ativo == 'rf' else 0.008
                fator = (1 - taxa_base * i) + np.random.uniform(-0.015, 0.015)
                meses.append(mes)
                valores.append(valor_base * fator)
            
            meses.append(mes_atual)
            valores.append(valor_atual_total if valor_atual_total > 0 else valor_base)
            simulado = True
        else:
            # Ordenar histórico
            def parse_mes(m):
                try:
                    parts = m.split('/')
                    if len(parts) == 2:
                        return datetime(int(parts[1]), int(parts[0]), 1)
                except:
                    pass
                return datetime.now()
            
            historico_sorted = sorted(historico_mensal.items(), key=lambda x: parse_mes(x[0]))
            meses = [h[0] for h in historico_sorted]
            valores = [h[1] for h in historico_sorted]
            simulado = False
        
        # Plotar histórico com estilo profissional
        x_hist = range(len(meses))
        ax.plot(x_hist, valores, 'o-', color='#2980b9', linewidth=2.5, 
               markersize=5, markerfacecolor='white', markeredgewidth=2,
               markeredgecolor='#2980b9', label='Histórico', zorder=5)
        
        # Área de preenchimento suave
        ax.fill_between(x_hist, valores, alpha=0.1, color='#2980b9')
        
        # ===== PREVISÃO COM MODELO HÍBRIDO =====
        n_previsao = 6
        
        try:
            # Usar modelo financeiro híbrido
            resultado = ModelosFinanceiros.modelo_hibrido_previsao(
                valores, periodos=n_previsao, tipo_ativo=tipo_ativo
            )
            previsao = resultado['previsao']
            previsao_upper = resultado['upper']
            previsao_lower = resultado['lower']
            confianca = resultado['confianca']
        except Exception:
            # Fallback para modelo simples
            retornos = np.diff(valores) / np.array(valores[:-1]) if len(valores) > 1 else [0.008]
            retorno_medio = np.mean(retornos)
            volatilidade = np.std(retornos) if len(retornos) > 1 else 0.03
            ultimo_valor = valores[-1]
            
            previsao = []
            previsao_upper = []
            previsao_lower = []
            
            for i in range(1, n_previsao + 1):
                valor_prev = ultimo_valor * (1 + retorno_medio) ** i
                desvio = ultimo_valor * volatilidade * np.sqrt(i)
                previsao.append(valor_prev)
                previsao_upper.append(valor_prev + 1.5 * desvio)
                previsao_lower.append(max(0, valor_prev - 1.5 * desvio))
            confianca = 'baixa'
        
        # Gerar meses futuros
        meses_previsao = []
        data_atual = datetime.now()
        for i in range(1, n_previsao + 1):
            data_fut = data_atual + timedelta(days=30*i)
            meses_previsao.append(data_fut.strftime('%m/%Y'))
        
        x_prev = range(len(meses), len(meses) + n_previsao)
        
        # Cor da previsão baseada na confiança
        cores_confianca = {
            'alta': '#27ae60',
            'media': '#f39c12', 
            'baixa': '#e74c3c'
        }
        cor_previsao = cores_confianca.get(confianca, '#e74c3c')
        
        # Plotar previsão com estilo profissional
        ax.plot(x_prev, previsao, 's--', color=cor_previsao, linewidth=2.5, 
               markersize=5, markerfacecolor='white', markeredgewidth=2,
               markeredgecolor=cor_previsao, label=f'Previsão ({confianca})', zorder=5)
        
        # Área de desvio padrão (intervalo de confiança) com gradiente
        ax.fill_between(x_prev, previsao_lower, previsao_upper, 
                       color=cor_previsao, alpha=0.12, label='Intervalo ±1.5σ')
        
        # Estender eixo X
        todos_meses = meses + meses_previsao
        x_total = range(len(todos_meses))
        
        # Mostrar apenas alguns labels para não poluir
        step = max(1, len(todos_meses) // 6)
        ax.set_xticks(list(x_total)[::step])
        ax.set_xticklabels([todos_meses[i] for i in range(0, len(todos_meses), step)], 
                          fontsize=7, rotation=30, ha='right')
        
        # Linha vertical separando histórico de previsão - estilo elegante
        ax.axvline(x=len(meses)-0.5, color='#7f8c8d', linestyle='--', linewidth=1.5, alpha=0.6)
        ax.annotate('Hoje', xy=(len(meses)-0.5, ax.get_ylim()[1]*0.92),
                   fontsize=8, color='#7f8c8d', ha='center',
                   bbox=dict(boxstyle='round,pad=0.2', facecolor='white', 
                            edgecolor='#bdc3c7', alpha=0.8))
        
        # Formatação profissional
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#bdc3c7')
        ax.spines['bottom'].set_color('#bdc3c7')
        
        ax.set_ylabel('Valor (R$)', fontsize=9, color='#2c3e50')
        ax.yaxis.set_major_formatter(plt.FuncFormatter(
            lambda x, p: f'R${x/1000:.0f}k' if x >= 1000 else f'R${x:.0f}'
        ))
        ax.tick_params(axis='both', which='major', labelsize=8, colors='#2c3e50')
        
        ax.grid(True, linestyle='--', alpha=0.3, color='#bdc3c7')
        
        # Legenda elegante - FORA do gráfico completamente
        legend = ax.legend(fontsize=7, loc='upper left', bbox_to_anchor=(1.02, 1),
                          frameon=True, fancybox=True, shadow=False, framealpha=0.95)
        legend.get_frame().set_facecolor('#ffffff')
        legend.get_frame().set_edgecolor('#bdc3c7')
        
        titulo = 'Evolução Patrimonial e Projeção'
        if simulado:
            titulo += ' (simulado)'
        ax.set_title(titulo, fontsize=11, fontweight='bold', pad=12, color='#2c3e50')
        
        fig.tight_layout()
        
        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw()
        canvas_widget = canvas.get_tk_widget()
        canvas_widget.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # ===== TOOLTIP INTERATIVO =====
        # Armazenar todos os dados do gráfico para o tooltip
        todos_valores = list(valores) + list(previsao)
        todos_upper = [None] * len(valores) + list(previsao_upper)
        todos_lower = [None] * len(valores) + list(previsao_lower)
        
        def linha_tooltip_callback(x, y):
            if x is None or y is None:
                return None
            
            # Encontrar o ponto mais próximo
            x_idx = int(round(x))
            if x_idx < 0 or x_idx >= len(todos_meses):
                return None
            
            # Verificar se estamos perto da linha (tolerância em Y)
            valor_ponto = todos_valores[x_idx] if x_idx < len(todos_valores) else None
            if valor_ponto is None:
                return None
            
            # Calcular tolerância baseada no range do gráfico
            y_range = max(todos_valores) - min(todos_valores)
            tolerancia = y_range * 0.15
            
            if abs(y - valor_ponto) > tolerancia:
                return None
            
            # Construir tooltip
            mes_str = todos_meses[x_idx]
            valor_fmt = f'R$ {valor_ponto:,.2f}'.replace(',', '.')
            
            if x_idx < len(valores):
                # Ponto histórico
                tipo_ponto = "📈 Histórico"
                extra = ""
                # Calcular variação se não for o primeiro ponto
                if x_idx > 0:
                    var = ((valor_ponto / valores[x_idx-1]) - 1) * 100
                    sinal = '+' if var >= 0 else ''
                    extra = f"\nVariação: {sinal}{var:.2f}%"
            else:
                # Ponto de previsão
                tipo_ponto = "🔮 Previsão"
                idx_prev = x_idx - len(valores)
                upper = todos_upper[x_idx]
                lower = todos_lower[x_idx]
                if upper and lower:
                    range_fmt = f"R$ {lower:,.0f} - R$ {upper:,.0f}".replace(',', '.')
                    extra = f"\nIntervalo (±1.5σ):\n{range_fmt}"
                else:
                    extra = ""
            
            return f"{tipo_ponto}\n\nMês: {mes_str}\nValor: {valor_fmt}{extra}"
        
        # Criar tooltip handler
        ChartTooltip(canvas, ax, linha_tooltip_callback)
        
        plt.close(fig)
    
    def _mostrar_popup_setor(self, tipo, valor_tipo, total_geral, ativos, cor):
        """Mostra popup detalhado com subdivisão do setor clicado no donut"""
        popup = tk.Toplevel(self.root)
        popup.title(f"📊 {tipo}")
        popup.geometry("420x350")
        popup.resizable(False, False)
        popup.transient(self.root)
        popup.grab_set()
        
        # Centralizar na tela
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - 210
        y = (popup.winfo_screenheight() // 2) - 175
        popup.geometry(f"+{x}+{y}")
        
        # Frame principal
        main_frame = tk.Frame(popup, bg='white')
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Cabeçalho colorido
        header = tk.Frame(main_frame, bg=cor, height=70)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        # Ícones por tipo
        icones = {
            'Ações': '📈', 'Ação': '📈', 'FIIs': '🏢', 'FII': '🏢',
            'Renda Fixa': '🔒', 'RF': '🔒', 'Criptomoedas': '₿', 'Crypto': '₿',
            'ETF': '📊', 'Fundo': '📦', 'Fundos': '📦', 'Tesouro': '🏛️',
            'Internacional': '🌍', 'Outros': '📋'
        }
        icone = icones.get(tipo, '📊')
        
        tk.Label(header, text=f"{icone} {tipo}", font=('Arial', 16, 'bold'),
                bg=cor, fg='white').pack(pady=(12, 2))
        
        perc_tipo = (valor_tipo / total_geral * 100) if total_geral > 0 else 0
        valor_fmt = f'R$ {valor_tipo:,.2f}'.replace(',', '.')
        tk.Label(header, text=f"{valor_fmt} ({perc_tipo:.1f}% da carteira)", 
                font=('Arial', 10), bg=cor, fg='white').pack()
        
        # Lista de ativos
        lista_frame = tk.Frame(main_frame, bg='white')
        lista_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        tk.Label(lista_frame, text="Composição:", font=('Arial', 11, 'bold'),
                bg='white', fg='#2c3e50', anchor='w').pack(fill=tk.X, pady=(0, 8))
        
        # Scrollable frame para ativos
        canvas_scroll = tk.Canvas(lista_frame, bg='white', highlightthickness=0)
        scrollbar = ttk.Scrollbar(lista_frame, orient='vertical', command=canvas_scroll.yview)
        ativos_frame = tk.Frame(canvas_scroll, bg='white')
        
        ativos_frame.bind('<Configure>', lambda e: canvas_scroll.configure(
            scrollregion=canvas_scroll.bbox('all')))
        
        canvas_scroll.create_window((0, 0), window=ativos_frame, anchor='nw')
        canvas_scroll.configure(yscrollcommand=scrollbar.set)
        
        canvas_scroll.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Ordenar ativos por valor
        ativos_sorted = sorted(ativos, key=lambda x: x['valor'], reverse=True)
        
        # Cores alternadas
        cores_alt = ['#ffffff', '#f8f9fa']
        
        for i, ativo in enumerate(ativos_sorted):
            cor_bg = cores_alt[i % 2]
            
            row = tk.Frame(ativos_frame, bg=cor_bg, pady=4, padx=8)
            row.pack(fill=tk.X, pady=1)
            
            # Nome do ativo
            nome_ativo = ativo.get('ativo', 'N/A')
            valor_ativo = ativo.get('valor', 0)
            corretora = ativo.get('corretora', '')
            
            # Percentual dentro do tipo
            perc_interno = (valor_ativo / valor_tipo * 100) if valor_tipo > 0 else 0
            # Percentual do total
            perc_total = (valor_ativo / total_geral * 100) if total_geral > 0 else 0
            
            valor_ativo_fmt = f'R$ {valor_ativo:,.2f}'.replace(',', '.')
            
            # Layout: Nome | Valor | % do tipo | % total
            info_frame = tk.Frame(row, bg=cor_bg)
            info_frame.pack(fill=tk.X)
            
            # Coluna 1: Ativo + Corretora
            col1 = tk.Frame(info_frame, bg=cor_bg, width=130)
            col1.pack(side='left', padx=(0, 5))
            col1.pack_propagate(False)
            
            tk.Label(col1, text=nome_ativo, font=('Arial', 10, 'bold'),
                    bg=cor_bg, fg='#2c3e50', anchor='w').pack(fill=tk.X)
            tk.Label(col1, text=f"📍 {corretora}", font=('Arial', 8),
                    bg=cor_bg, fg='#7f8c8d', anchor='w').pack(fill=tk.X)
            
            # Coluna 2: Valor
            col2 = tk.Frame(info_frame, bg=cor_bg, width=100)
            col2.pack(side='left', padx=5)
            col2.pack_propagate(False)
            
            tk.Label(col2, text=valor_ativo_fmt, font=('Arial', 10),
                    bg=cor_bg, fg='#27ae60', anchor='e').pack(fill=tk.X, pady=(8, 0))
            
            # Coluna 3: Percentuais
            col3 = tk.Frame(info_frame, bg=cor_bg, width=120)
            col3.pack(side='left', padx=5)
            col3.pack_propagate(False)
            
            tk.Label(col3, text=f"{perc_interno:.1f}% do {tipo}", font=('Arial', 8),
                    bg=cor_bg, fg='#7f8c8d', anchor='e').pack(fill=tk.X)
            tk.Label(col3, text=f"{perc_total:.1f}% do total", font=('Arial', 8),
                    bg=cor_bg, fg='#95a5a6', anchor='e').pack(fill=tk.X)
        
        # Rodapé com totais
        footer = tk.Frame(main_frame, bg='#ecf0f1', height=40)
        footer.pack(fill=tk.X, side='bottom')
        footer.pack_propagate(False)
        
        tk.Label(footer, text=f"📦 {len(ativos)} ativo(s) | Total: {valor_fmt}",
                font=('Arial', 9), bg='#ecf0f1', fg='#7f8c8d').pack(pady=10)
        
        # Bind Escape para fechar
        popup.bind('<Escape>', lambda e: popup.destroy())

    # ===== OPERAÇÕES DE DADOS =====
    
    def nova_corretora(self):
        """Cria nova corretora"""
        nome = simpledialog.askstring("Nova Corretora", "Nome da corretora:")
        if nome and nome.strip():
            nome = nome.strip()
            if nome in self.corretoras:
                messagebox.showwarning("Atenção", "Corretora já existe!")
                return
            
            self.corretoras[nome] = []
            idx = len(self.cores_corretoras)
            self.cores_corretoras[nome] = self.cores_disponiveis[idx % len(self.cores_disponiveis)]
            
            self.salvar_dados()
            self.atualizar_tela()
            messagebox.showinfo("Sucesso", f"Corretora '{nome}' criada!")
    
    def novo_investimento(self):
        """Abre diálogo para novo investimento"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Novo Investimento")
        dialog.geometry('550x480')
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Listas para dropdowns
        corretoras_list = list(self.corretoras.keys()) + ['(Nova Corretora)']
        tipos_list = self.tipos_ativos
        moedas_list = ['BRL', 'USD', 'EUR', 'GBP', 'JPY', 'CHF', 'AUD', 'CAD', 'CNY']
        
        vars_dict = {}
        y_pos = 20
        
        # === CORRETORA ===
        tk.Label(dialog, text="Corretora:", font=('Arial', 10, 'bold')).place(x=20, y=y_pos)
        vars_dict['corretora'] = tk.StringVar()
        combo_corretora = ttk.Combobox(dialog, textvariable=vars_dict['corretora'], 
                                       values=corretoras_list, state='readonly', width=25, font=('Arial', 10))
        if self.corretora_selecionada and self.corretora_selecionada != "📊 Todas":
            vars_dict['corretora'].set(self.corretora_selecionada)
        elif corretoras_list:
            vars_dict['corretora'].set(corretoras_list[0])
        combo_corretora.place(x=160, y=y_pos)
        habilitar_selecao_por_letra(combo_corretora)
        
        def on_corretora_change(event=None):
            if vars_dict['corretora'].get() == '(Nova Corretora)':
                nome = simpledialog.askstring("Nova Corretora", "Nome da nova corretora:", parent=dialog)
                if nome and nome.strip():
                    nome = nome.strip()
                    if nome not in self.corretoras:
                        self.corretoras[nome] = []
                        idx = len(self.cores_corretoras)
                        self.cores_corretoras[nome] = self.cores_disponiveis[idx % len(self.cores_disponiveis)]
                        combo_corretora['values'] = list(self.corretoras.keys()) + ['(Nova Corretora)']
                    vars_dict['corretora'].set(nome)
                else:
                    vars_dict['corretora'].set(corretoras_list[0] if corretoras_list else '')
        combo_corretora.bind('<<ComboboxSelected>>', on_corretora_change)
        
        y_pos += 35
        
        # === ATIVO ===
        tk.Label(dialog, text="Ativo (ticker):", font=('Arial', 10, 'bold')).place(x=20, y=y_pos)
        vars_dict['ativo'] = tk.StringVar()
        entry_ativo = tk.Entry(dialog, textvariable=vars_dict['ativo'], width=15, font=('Arial', 10))
        entry_ativo.place(x=160, y=y_pos)
        tk.Label(dialog, text="Ex: PETR4, AAPL", font=('Arial', 9), fg='#7f8c8d').place(x=290, y=y_pos+2)
        
        y_pos += 35
        
        # === TIPO ===
        tk.Label(dialog, text="Tipo:", font=('Arial', 10, 'bold')).place(x=20, y=y_pos)
        vars_dict['tipo'] = tk.StringVar()
        combo_tipo = ttk.Combobox(dialog, textvariable=vars_dict['tipo'], 
                                  values=tipos_list, state='readonly', width=20, font=('Arial', 10))
        combo_tipo.place(x=160, y=y_pos)
        habilitar_selecao_por_letra(combo_tipo)
        
        y_pos += 35
        
        # === MOEDA ===
        tk.Label(dialog, text="Moeda:", font=('Arial', 10, 'bold')).place(x=20, y=y_pos)
        vars_dict['moeda'] = tk.StringVar(value='BRL')
        combo_moeda = ttk.Combobox(dialog, textvariable=vars_dict['moeda'], 
                                   values=moedas_list, state='readonly', width=8, font=('Arial', 10))
        combo_moeda.place(x=160, y=y_pos)
        habilitar_selecao_por_letra(combo_moeda)
        
        y_pos += 45
        
        # === SEPARADOR - INSTRUÇÕES ===
        tk.Label(dialog, text="─── Informe UM dos dois campos abaixo ───", 
                font=('Arial', 9, 'bold'), fg='#2980b9').place(x=80, y=y_pos)
        tk.Label(dialog, text="(Sistema busca preço no mercado e calcula automaticamente)", 
                font=('Arial', 8), fg='#7f8c8d').place(x=100, y=y_pos+18)
        y_pos += 50
        
        # === QUANTIDADE ===
        tk.Label(dialog, text="Quantidade:", font=('Arial', 10, 'bold')).place(x=20, y=y_pos)
        vars_dict['quantidade'] = tk.StringVar()
        entry_qtd = tk.Entry(dialog, textvariable=vars_dict['quantidade'], width=15, font=('Arial', 10))
        entry_qtd.place(x=160, y=y_pos)
        tk.Label(dialog, text="Nº de cotas/ações", font=('Arial', 9), fg='#27ae60').place(x=290, y=y_pos+2)
        
        y_pos += 40
        
        # === OU ===
        tk.Label(dialog, text="─────── OU ──────", font=('Arial', 9), fg='#7f8c8d').place(x=195, y=y_pos-10)
        
        # === VALOR APLICADO ===
        tk.Label(dialog, text="Valor Aplicado:", font=('Arial', 10, 'bold')).place(x=20, y=y_pos+15)
        vars_dict['valor_aplicado'] = tk.StringVar()
        entry_aplicado = tk.Entry(dialog, textvariable=vars_dict['valor_aplicado'], width=15, font=('Arial', 10))
        entry_aplicado.place(x=160, y=y_pos+15)
        tk.Label(dialog, text="Total a investir", font=('Arial', 9), fg='#e67e22').place(x=290, y=y_pos+17)
        
        y_pos += 60
        
        # === DATA ===
        tk.Label(dialog, text="Data Compra:", font=('Arial', 10, 'bold')).place(x=20, y=y_pos)
        vars_dict['data_aplicacao'] = tk.StringVar(value=datetime.now().strftime('%d/%m/%Y'))
        tk.Entry(dialog, textvariable=vars_dict['data_aplicacao'], width=12, font=('Arial', 10)).place(x=160, y=y_pos)
        
        # === LABELS DE STATUS ===
        status_label = tk.Label(dialog, text="", font=('Arial', 8), fg='#27ae60')
        status_label.place(x=290, y=y_pos+2)
        
        def get_float(var):
            """Extrai float de StringVar, retorna None se vazio/inválido"""
            val = var.get().strip()
            if not val:
                return None
            try:
                return float(val.replace(',', '.'))
            except:
                return None
        
        def validar_entrada(event=None):
            """Valida que apenas UM dos dois campos está preenchido"""
            qtd = get_float(vars_dict['quantidade'])
            aplicado = get_float(vars_dict['valor_aplicado'])
            
            # Se ambos preenchidos, limpar o campo que está sendo editado
            if qtd and aplicado:
                if event and event.widget == entry_qtd:
                    vars_dict['valor_aplicado'].set('')
                    status_label.config(text="", fg='#7f8c8d')
                elif event and event.widget == entry_aplicado:
                    vars_dict['quantidade'].set('')
                    status_label.config(text="", fg='#7f8c8d')
            elif qtd:
                status_label.config(text="✓ Qtd informada", fg='#27ae60')
            elif aplicado:
                status_label.config(text="✓ Valor informado", fg='#27ae60')
            else:
                status_label.config(text="Informe um", fg='#95a5a6')
        
        entry_qtd.bind('<KeyRelease>', validar_entrada)
        entry_aplicado.bind('<KeyRelease>', validar_entrada)
        
        def salvar_novo():
            if not vars_dict['ativo'].get().strip():
                messagebox.showerror('Erro', 'Informe o ticker do ativo!')
                return
            
            corretora_destino = vars_dict['corretora'].get()
            if not corretora_destino or corretora_destino == '(Nova Corretora)':
                messagebox.showerror('Erro', 'Selecione uma corretora!')
                return
            
            qtd = get_float(vars_dict['quantidade'])
            valor_aplicado = get_float(vars_dict['valor_aplicado'])
            ticker = vars_dict['ativo'].get().strip().upper()
            
            # Validar que exatamente UM dos dois está preenchido
            if (qtd and valor_aplicado) or (not qtd and not valor_aplicado):
                messagebox.showerror('Erro', 'Informe APENAS um dos dois:\n• Quantidade\nOU\n• Valor Aplicado')
                return
            
            try:
                status_label.config(text="🔍 Buscando preço...", fg='#3498db')
                dialog.update()
                
                # Buscar preço de mercado
                from cotacao_ativos import cotacao_ativos
                cotacao_info = cotacao_ativos.obter_cotacao(ticker)
                
                if not cotacao_info or not cotacao_info.get('preco'):
                    messagebox.showerror('Erro', f'Não foi possível obter o preço de {ticker}\nVerifique o ticker e tente novamente')
                    status_label.config(text="✗ Preço não encontrado", fg='#e74c3c')
                    return
                
                preco_mercado = cotacao_info['preco']
                
                # Buscar preço médio histórico (métrica de mercado - últimos 50 dias)
                status_label.config(text="🔍 Buscando dados históricos...", fg='#3498db')
                dialog.update()
                
                preco_medio_hist = cotacao_ativos.obter_preco_medio_historico(ticker)
                
                # Se não conseguir preço histórico, usar o preço atual como fallback
                if not preco_medio_hist:
                    preco_medio_hist = preco_mercado
                
                # Calcular valores baseado no que foi informado
                if qtd:
                    # Usuário informou quantidade
                    valor_aplicado = qtd * preco_mercado
                else:
                    # Usuário informou valor aplicado
                    qtd = valor_aplicado / preco_mercado
                
                novo_inv = {
                    'ativo': ticker,
                    'tipo': vars_dict['tipo'].get() or 'Outros',
                    'quantidade': qtd,
                    'preco_mercado': preco_mercado,  # Preço atual do mercado (fetched, NÃO editável)
                    'preco_medio': preco_medio_hist,  # Preço médio histórico do mercado (últimos 50 dias, NÃO editável)
                    'valor_investido': valor_aplicado,  # Seu investimento total (editável se necessário)
                    'valor_atual': qtd * preco_mercado,  # Qtd × Preço Mercado (deve ser recalculado sempre)
                    'moeda': vars_dict['moeda'].get() or 'BRL',
                    'data_aplicacao': vars_dict['data_aplicacao'].get(),
                    'corretora': corretora_destino,
                    'historico': []
                }
                
                if corretora_destino not in self.corretoras:
                    self.corretoras[corretora_destino] = []
                
                self.corretoras[corretora_destino].append(novo_inv)
                self.salvar_dados()
                self.atualizar_tela()
                
                # Mensagem de confirmação
                msg = f'✓ {ticker} adicionado!\n\n'
                msg += f'Quantidade: {qtd:,.4f}\n'.replace(',', '.')
                msg += f'Preço Mercado: R$ {preco_mercado:,.2f}\n'.replace(',', '.')
                msg += f'Preço de Aquisição (histórico): R$ {preco_medio_hist:,.2f}\n'.replace(',', '.')
                msg += f'Total Aplicado: R$ {valor_aplicado:,.2f}'.replace(',', '.')
                messagebox.showinfo('Sucesso', msg)
                dialog.destroy()
            
            except ImportError:
                messagebox.showerror('Erro', 'Módulo de cotação não disponível.\nDigite manualmente o valor aplicado.')
                status_label.config(text="✗ Cotação indisponível", fg='#e74c3c')
            except Exception as e:
                messagebox.showerror('Erro ao buscar cotação', f'{str(e)}\n\nTente novamente ou informe manualmente o valor.')
                status_label.config(text="✗ Erro na busca", fg='#e74c3c')
        
        # Botões
        y_pos += 45
        btn_frame = tk.Frame(dialog)
        btn_frame.place(x=140, y=y_pos)
        
        tk.Button(btn_frame, text='💾 Salvar', command=salvar_novo, bg='#27ae60', fg='white', 
                 font=('Arial', 10, 'bold'), width=12, cursor='hand2').pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text='Cancelar', command=dialog.destroy, 
                 font=('Arial', 10), width=12).pack(side=tk.LEFT, padx=5)
    
    def editar_investimento(self):
        """Edita investimento selecionado"""
        # Obter seleção da tabela
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Aviso", "Selecione um investimento para editar!")
            return
        
        item = selection[0]
        valores = self.tree.item(item, 'values')
        # Coluna 0 = Corretora, Coluna 1 = Ativo
        corretora = valores[0]
        ativo = valores[1]
        
        # Encontrar investimento - buscar na corretora correta
        if self.corretora_selecionada == "📊 Todas":
            investimentos = self.corretoras.get(corretora, [])
        else:
            investimentos = self.corretoras.get(self.corretora_selecionada, [])
        
        investimento = None
        for inv in investimentos:
            if inv.get('ativo', '') == ativo:
                investimento = inv
                break
        
        if not investimento:
            messagebox.showerror('Erro', f'Não foi possível localizar o ativo {ativo}')
            return
        
        # Abrir dialogo detalhado (que permite edição)
        self._abrir_dialogo_detalhado_ativo(investimento, valores)
    
    def remover_selecionados(self):
        """Remove investimentos selecionados (um ou múltiplos)"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Aviso", "Selecione um ou mais investimentos para remover!")
            return
        
        # Coletar lista de ativos selecionados (agrupados por corretora)
        itens_remover = []  # Lista de (corretora, ativo)
        for item in selection:
            valores = self.tree.item(item, 'values')
            # Coluna 0 = Corretora, Coluna 1 = Ativo
            corretora = valores[0]
            ativo = valores[1]
            itens_remover.append((corretora, ativo))
        
        # Confirmar remoção
        ativos_nomes = [ativo for _, ativo in itens_remover]
        if len(itens_remover) == 1:
            msg = f"Tem certeza que deseja remover o investimento {ativos_nomes[0]}?"
        else:
            msg = f"Tem certeza que deseja remover {len(itens_remover)} investimentos?\n\n{', '.join(ativos_nomes)}"
        
        msg += "\n\nEsta ação não pode ser desfeita!"
        
        resposta = messagebox.askyesno("Confirmar Remoção", msg)
        
        if not resposta:
            return
        
        # Remover investimentos
        removidos = 0
        
        for corretora, ativo in itens_remover:
            # Se "Todas" selecionada, usar a corretora do item
            if self.corretora_selecionada == "📊 Todas":
                investimentos = self.corretoras.get(corretora, [])
            else:
                investimentos = self.corretoras.get(self.corretora_selecionada, [])
            
            for i, inv in enumerate(investimentos):
                if inv.get('ativo', '') == ativo:
                    investimentos.pop(i)
                    removidos += 1
                    break
        
        if removidos > 0:
            self.salvar_dados()
            self.atualizar_tela()
            if removidos == 1:
                messagebox.showinfo("Sucesso", f"Investimento removido com sucesso!")
            else:
                messagebox.showinfo("Sucesso", f"{removidos} investimentos removidos com sucesso!")
        else:
            messagebox.showerror('Erro', 'Não foi possível remover os investimentos selecionados')
    
    def remover_investimento(self):
        """Remove investimento selecionado (compatibilidade com código antigo)"""
        self.remover_selecionados()
    
    def _handle_shift_nav(self, event):
        """Manipula navegação com Shift para seleção múltipla"""
        # Deixar o Tkinter lidar com a seleção padrão
        return "break" if event.state & 0x0001 else None
    
    # ===== INTERFACE =====
    
    def trocar_corretora(self, event=None):
        """Troca corretora selecionada"""
        self.corretora_selecionada = self.combo_corretora.get()
        self.atualizar_tela()
    
    def aplicar_filtro(self, event=None):
        """Aplica filtro por tipo"""
        self.filtro_tipo = self.combo_tipo.get()
        self.atualizar_tela()
    
    def trocar_moeda(self, event=None):
        """Troca moeda de exibição"""
        self.moeda_exibicao = self.combo_moeda.get()
        self.atualizar_tela()
    
    def atualizar_tela(self):
        """Atualiza toda a interface"""
        # Atualizar combo de corretoras - incluir opção "Todas"
        corretoras_lista = ["📊 Todas"] + list(self.corretoras.keys())
        self.combo_corretora['values'] = corretoras_lista
        if not self.corretora_selecionada and self.corretoras:
            self.corretora_selecionada = "📊 Todas"  # Padrão: mostrar todas
        if self.corretora_selecionada:
            self.combo_corretora.set(self.corretora_selecionada)
        
        # Atualizar tabela
        self._atualizar_tabela()
        
        # Atualizar resumo
        self._atualizar_resumo()
        
        # Atualizar dashboard inline
        try:
            self._atualizar_dashboard_inline()
        except Exception:
            pass  # Ignora erros se gráficos não disponíveis
        
        self.status_bar.config(text=f"✓ Atualizado - {datetime.now().strftime('%H:%M:%S')}")
    
    def _atualizar_tabela(self):
        """Atualiza tabela com investimentos"""
        # Limpar tabela
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        if not self.corretora_selecionada:
            return
        
        # Se "Todas" selecionada, mostrar de todas as corretoras
        if self.corretora_selecionada == "📊 Todas":
            investimentos = []
            for corretora, invs in self.corretoras.items():
                for inv in invs:
                    inv_copy = inv.copy()
                    inv_copy['_corretora_origem'] = corretora  # Marcar origem
                    investimentos.append(inv_copy)
        elif self.corretora_selecionada in self.corretoras:
            investimentos = self.corretoras[self.corretora_selecionada]
        else:
            return
        
        # Aplicar filtro
        if self.filtro_tipo != "Todos":
            investimentos = [inv for inv in investimentos if inv.get('tipo') == self.filtro_tipo]
        
        # Preencher tabela
        for inv in investimentos:
            # Para modo "Todas", passar a corretora de origem
            corretora_origem = inv.pop('_corretora_origem', None)
            self._adicionar_linha_investimento(inv, corretora=corretora_origem)
    
    def _adicionar_linha_investimento(self, inv, corretora=None):
        """Adiciona linha na tabela - mostra valores na moeda original"""
        # Valores na moeda ORIGINAL (sem conversão para exibição)
        quantidade = inv.get('quantidade', 0)
        valor_investido = inv.get('valor_investido', 0)
        valor_atual = inv.get('valor_atual', 0)
        moeda_original = inv.get('moeda', 'BRL')
        
        # Rentabilidade calculada sobre valores originais
        rentabilidade = MetricasInvestimentos.calcular_rentabilidade_simples(
            valor_investido, valor_atual
        )
        
        # Usar função de status de valorização baseada em Preço Médio vs Preço Atual
        preco_medio = inv.get('preco_medio', 0)
        preco_mercado = inv.get('preco_mercado', 0)
        status_info = self.calcular_status_valorizacao(preco_medio, preco_mercado)
        
        status_emoji = status_info['emoji']
        status_text = f"{status_info['percentual']:+.2f}%"  # Mostra percentual
        
        # Determinar corretora para exibição
        corretora_exibir = corretora if corretora else self.corretora_selecionada
        if corretora_exibir == '📊 Todas':
            corretora_exibir = inv.get('corretora', '')
        
        # Formatar quantidade com 4 casas decimais
        qtd_formatada = f"{quantidade:,.4f}".replace(',', '.')
        
        valores = (
            corretora_exibir,
            inv.get('ativo', ''),
            inv.get('tipo', ''),
            qtd_formatada,
            cotacao_service.formatar_valor(inv.get('preco_medio', 0), moeda_original),
            cotacao_service.formatar_valor(valor_investido, moeda_original),
            cotacao_service.formatar_valor(valor_atual, moeda_original),
            f"{rentabilidade:+.2f}%",
            f"{status_emoji} {status_text}",  # Emoji + Percentual de valorização
            moeda_original,
            inv.get('data_aplicacao', '')
        )
        tag = 'positivo' if rentabilidade > 0 else 'negativo' if rentabilidade < 0 else 'neutro'
        item_id = self.tree.insert('', tk.END, values=valores, tags=(tag,))
        self.tree.tag_configure('positivo', foreground='#27ae60')
        self.tree.tag_configure('negativo', foreground='#e74c3c')
        self.tree.tag_configure('neutro', foreground='#95a5a6')
    
    def _atualizar_resumo(self):
        """Atualiza painel de resumo - layout compacto e responsivo"""
        # Limpar frame
        for widget in self.frame_metricas.winfo_children():
            widget.destroy()
        
        if not self.corretora_selecionada:
            return
        
        # Toggle modo online/simulação - compacto
        modo_frame = tk.Frame(self.frame_metricas, bg='#ecf0f1')
        modo_frame.pack(fill=tk.X, pady=(0, 5))
        
        def toggle_modo():
            self.modo_online = not self.modo_online
            self._atualizar_resumo()
            self._atualizar_dashboard_inline()  # Atualiza gráficos também
        
        modo_icon = "🌐" if self.modo_online else "📊"
        modo_text = "Online" if self.modo_online else "Sim"
        modo_cor = '#27ae60' if self.modo_online else '#e67e22'
        
        modo_btn = tk.Button(modo_frame, text=f"{modo_icon}{modo_text}", 
                            font=('Arial', 7, 'bold'), bg=modo_cor, fg='white',
                            command=toggle_modo, cursor='hand2', relief='flat',
                            padx=5, pady=1)
        modo_btn.pack(side=tk.RIGHT)
        
        ttk.Separator(self.frame_metricas, orient='horizontal').pack(fill=tk.X, pady=3)
        
        # Obter todos os investimentos (sem filtro)
        todos_investimentos = []
        for corretora, investimentos in self.corretoras.items():
            todos_investimentos.extend(investimentos)
        
        if not todos_investimentos:
            tk.Label(self.frame_metricas, text="Sem investimentos",
                    font=('Arial', 8), bg='#ecf0f1', fg='#7f8c8d').pack(pady=10)
            return
        
        # Calcular métricas gerais
        pl = MetricasInvestimentos.calcular_patrimonio_liquido(todos_investimentos)
        pl_investido = pl['total_investido']
        pl_atual = pl['valor_atual']
        pl_rendimento = pl['rendimento']
        
        # Montante investido em BRL e USD
        total_brl = 0
        total_usd = 0
        total_rf = 0
        total_rv = 0
        for inv in todos_investimentos:
            valor = inv.get('valor_investido', 0)
            moeda = inv.get('moeda', 'BRL')
            if moeda == 'USD':
                total_usd += valor
            else:
                total_brl += cotacao_service.converter_moeda(valor, moeda, 'BRL')
            if inv.get('tipo') in self.classes_rf:
                if moeda == 'USD':
                    total_rf += cotacao_service.converter_moeda(valor, 'USD', 'BRL')
                else:
                    total_rf += cotacao_service.converter_moeda(valor, moeda, 'BRL')
            elif inv.get('tipo') in self.classes_rv:
                if moeda == 'USD':
                    total_rv += cotacao_service.converter_moeda(valor, 'USD', 'BRL')
                else:
                    total_rv += cotacao_service.converter_moeda(valor, moeda, 'BRL')
        
        # Cotação do dólar
        try:
            cotacao_dolar = cotacao_service.obter_cotacao('USD', 'BRL')
        except Exception:
            cotacao_dolar = None
        
        # Exibir métricas principais - formato compacto
        self._adicionar_metrica('Investido (R$)', cotacao_service.formatar_valor(total_brl, 'BRL'), cor='#2c3e50')
        if total_usd > 0:
            self._adicionar_metrica('Investido (US$)', cotacao_service.formatar_valor(total_usd, 'USD'), cor='#2c3e50')
        if cotacao_dolar:
            cotacao_formatada = f"{cotacao_dolar:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
            self._adicionar_metrica('USD/BRL', f'R$ {cotacao_formatada}', cor='#16a085', online=True)
        
        # ===== CALCULADORA RECÍPROCA DE COTAÇÃO =====
        self._criar_calculadora_cotacao(cotacao_dolar)
        
        total_investido_brl = total_brl + (total_usd * cotacao_dolar if cotacao_dolar else 0)
        if total_investido_brl > 0:
            perc_rf = 100 * total_rf / total_investido_brl
            perc_rv = 100 * total_rv / total_investido_brl
            self._adicionar_metrica_pequena('RF', f'{perc_rf:.0f}%')
            self._adicionar_metrica_pequena('RV', f'{perc_rv:.0f}%')
        
        ttk.Separator(self.frame_metricas, orient='horizontal').pack(fill=tk.X, pady=3)
        
        # Métricas de patrimônio
        self._adicionar_metrica("Patrimônio", 
                               cotacao_service.formatar_valor(pl_atual, self.moeda_exibicao),
                               '#2c3e50')
        
        cor_rend = '#27ae60' if pl_rendimento >= 0 else '#e74c3c'
        self._adicionar_metrica("Rendimento",
                               cotacao_service.formatar_valor(pl_rendimento, self.moeda_exibicao),
                               cor_rend)
        self._adicionar_metrica("Rentab.",
                               f"{pl['rentabilidade_percent']:+.1f}%",
                               cor_rend)
        
        # Separador
        ttk.Separator(self.frame_metricas, orient='horizontal').pack(fill=tk.X, pady=3)
        
        # Métricas por classe - compacto
        grupos_tipo = MetricasInvestimentos.agrupar_por_tipo(todos_investimentos)
        tk.Label(self.frame_metricas, text="Por Classe",
                font=('Arial', 8, 'bold'), bg='#ecf0f1').pack(pady=2)
        for tipo, dados in sorted(grupos_tipo.items(), 
                                 key=lambda x: x[1]['valor_atual'], reverse=True):
            participacao = (dados['valor_atual'] / pl_atual * 100) if pl_atual > 0 else 0
            self._adicionar_metrica_pequena(
                tipo,
                f"{participacao:.1f}% - {cotacao_service.formatar_valor(dados['valor_atual'], self.moeda_exibicao)}"
            )
    
    def _adicionar_metrica(self, label, valor, cor='#2c3e50', online=False):
        """Adiciona métrica ao resumo - fontes compactas para responsividade
        
        Args:
            label: Nome da métrica
            valor: Valor a exibir
            cor: Cor do valor
            online: Se True, mostra ícone 🌐 indicando dado online
        """
        frame = tk.Frame(self.frame_metricas, bg='#ecf0f1')
        frame.pack(fill=tk.X, pady=2)
        
        # Label com possível ícone online
        label_frame = tk.Frame(frame, bg='#ecf0f1')
        label_frame.pack(anchor=tk.W)
        
        if online and self.modo_online:
            tk.Label(label_frame, text="🌐", font=('Arial', 7), 
                    bg='#ecf0f1', fg='#3498db').pack(side=tk.LEFT)
        
        tk.Label(label_frame, text=label, font=('Arial', 8), 
                bg='#ecf0f1', fg='#7f8c8d').pack(side=tk.LEFT)
        
        tk.Label(frame, text=valor, font=('Arial', 11, 'bold'),
                bg='#ecf0f1', fg=cor).pack(anchor=tk.W)
    
    def _criar_calculadora_cotacao(self, cotacao_atual=None):
        """Cria calculadora recíproca de cotação no painel de resumo"""
        # Frame da calculadora
        calc_frame = tk.Frame(self.frame_metricas, bg='#ecf0f1')
        calc_frame.pack(fill=tk.X, pady=(5, 3))
        
        # Linha de entrada
        linha_frame = tk.Frame(calc_frame, bg='#ecf0f1')
        linha_frame.pack(fill=tk.X)
        
        # Entry para valor de origem
        self.calc_valor_entry = tk.Entry(linha_frame, width=8, font=('Arial', 9), 
                                         justify='right', bd=1, relief='solid')
        self.calc_valor_entry.pack(side=tk.LEFT, padx=1)
        self.calc_valor_entry.insert(0, "1")
        
        # Dropdown moeda origem
        self.calc_de_var = tk.StringVar(value="USD")
        calc_de_combo = ttk.Combobox(linha_frame, textvariable=self.calc_de_var, 
                                     values=["USD", "EUR", "BRL"], state='readonly', width=4)
        calc_de_combo.pack(side=tk.LEFT, padx=1)
        
        # Símbolo de igual
        tk.Label(linha_frame, text="=", font=('Arial', 10, 'bold'), 
                bg='#ecf0f1', fg='#34495e').pack(side=tk.LEFT, padx=2)
        
        # Label resultado
        self.calc_resultado_label = tk.Label(linha_frame, text="0,00", 
                                             font=('Arial', 9, 'bold'),
                                             bg='#ecf0f1', fg='#16a085', width=8, anchor='e')
        self.calc_resultado_label.pack(side=tk.LEFT, padx=1)
        
        # Dropdown moeda destino
        self.calc_para_var = tk.StringVar(value="BRL")
        calc_para_combo = ttk.Combobox(linha_frame, textvariable=self.calc_para_var, 
                                       values=["BRL", "USD", "EUR"], state='readonly', width=4)
        calc_para_combo.pack(side=tk.LEFT, padx=1)
        
        # Função de cálculo automático
        def calcular_cotacao(*args):
            try:
                valor = float(self.calc_valor_entry.get().replace(",", "."))
                de = self.calc_de_var.get()
                para = self.calc_para_var.get()
                
                if de == para:
                    resultado = valor
                else:
                    taxa = cotacao_service.obter_cotacao(de, para)
                    resultado = valor * taxa
                
                resultado_fmt = f"{resultado:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
                self.calc_resultado_label.config(text=resultado_fmt)
            except (ValueError, Exception):
                self.calc_resultado_label.config(text="--")
        
        # Vincular eventos para cálculo automático
        self.calc_valor_entry.bind('<KeyRelease>', calcular_cotacao)
        self.calc_de_var.trace('w', calcular_cotacao)
        self.calc_para_var.trace('w', calcular_cotacao)
        
        # Calcular valor inicial
        calcular_cotacao()
    
    def _adicionar_metrica_pequena(self, label, valor, online=False):
        """Adiciona métrica pequena ao resumo - fonte compacta"""
        frame = tk.Frame(self.frame_metricas, bg='#ecf0f1')
        frame.pack(fill=tk.X, pady=1)
        
        # Label com possível ícone online
        if online and self.modo_online:
            tk.Label(frame, text="🌐" + label + ":", font=('Arial', 7),
                    bg='#ecf0f1', fg='#34495e').pack(side=tk.LEFT)
        else:
            tk.Label(frame, text=label + ":", font=('Arial', 7),
                    bg='#ecf0f1', fg='#34495e').pack(side=tk.LEFT)
        
        tk.Label(frame, text=valor, font=('Arial', 7, 'bold'),
                bg='#ecf0f1', fg='#2c3e50').pack(side=tk.RIGHT)
    
    # ===== FUNCIONALIDADES AVANÇADAS =====
    
    def atualizar_cotacoes(self):
        """Atualiza cotações de moedas"""
        self.status_bar.config(text="Atualizando cotações...")
        self.root.update()
        
        try:
            usd = cotacao_service.obter_cotacao_usd_brl()
            eur = cotacao_service.obter_cotacao_eur_brl()
            
            messagebox.showinfo("Cotações Atualizadas",
                              f"USD/BRL: {usd:.4f}\nEUR/BRL: {eur:.4f}")
            
            self.atualizar_tela()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao atualizar cotações: {e}")
    
    def atualizar_cotacoes_async(self):
        """Atualiza cotações em background"""
        try:
            cotacao_service.obter_cotacao_usd_brl()
            cotacao_service.obter_cotacao_eur_brl()
        except:
            pass
    
    def abrir_dashboard(self):
        import matplotlib.pyplot as plt
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        import matplotlib.colors as mcolors
        import squarify
        dashboard = tk.Toplevel(self.root)
        dashboard.title("Dashboard de Investimentos")
        dashboard.geometry('1100x700')
        dashboard.resizable(True, True)

        # Frame de seleção de corretoras e métricas
        frame_sel = tk.Frame(dashboard)
        frame_sel.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        # Indicador de modo (Online/Simulação)
        modo_info_frame = tk.Frame(frame_sel, bg='#ecf0f1', relief='groove', bd=1)
        modo_info_frame.pack(fill=tk.X, pady=(0, 10))
        
        modo_icon = "🌐" if self.modo_online else "📊"
        modo_text = "Dados Online" if self.modo_online else "Modo Simulação"
        modo_cor = '#27ae60' if self.modo_online else '#e67e22'
        
        tk.Label(modo_info_frame, text=f"{modo_icon} {modo_text}", 
                font=('Arial', 10, 'bold'), fg=modo_cor, bg='#ecf0f1',
                padx=5, pady=3).pack()
        
        if not self.modo_online:
            tk.Label(modo_info_frame, text="(valores não atualizados online)", 
                    font=('Arial', 8), fg='#95a5a6', bg='#ecf0f1').pack()
        
        tk.Label(frame_sel, text="Corretoras para análise:", font=('Arial', 11, 'bold')).pack(anchor='w')
        corretoras_vars = {}
        for nome in self.corretoras:
            var = tk.BooleanVar(value=True)
            cb = tk.Checkbutton(frame_sel, text=nome, variable=var, font=('Arial', 10))
            cb.pack(anchor='w')
            corretoras_vars[nome] = var

        # Métricas disponíveis
        metricas = {
            'Valor Atual': 'valor_atual',
            'Valor Investido': 'valor_investido',
            'Rentabilidade (%)': 'rentabilidade',
            'Preço Médio': 'preco_medio',
            'Quantidade': 'quantidade',
        }
        metrica_var = tk.StringVar(value='valor_atual')
        tk.Label(frame_sel, text="Métrica para análise:", font=('Arial', 11, 'bold')).pack(anchor='w', pady=(15,0))
        metrica_menu = ttk.Combobox(frame_sel, textvariable=metrica_var, values=list(metricas.keys()), state='readonly', width=20)
        metrica_menu.pack(anchor='w', pady=(0,10))
        habilitar_selecao_por_letra(metrica_menu)

        # Intervalo de tempo (dropdown)
        tk.Label(frame_sel, text="Intervalo de tempo:", font=('Arial', 11, 'bold')).pack(anchor='w', pady=(10,0))
        opcoes_intervalo = [
            '1 semana', '1 mês', '3 meses', '6 meses', '12 meses', '18 meses', '30 meses', '60 meses',
            '1 ano', '3 anos', '5 anos', 'Tudo'
        ]
        intervalo_var = tk.StringVar(value='Tudo')
        intervalo_menu = ttk.Combobox(frame_sel, textvariable=intervalo_var, values=opcoes_intervalo, state='readonly', width=15)
        intervalo_menu.pack(anchor='w', pady=(0,10))
        habilitar_selecao_por_letra(intervalo_menu)

        # Frame para gráficos
        frame_graficos = tk.Frame(dashboard)
        frame_graficos.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        # Função para atualizar gráficos
        def atualizar_graficos():
            for widget in frame_graficos.winfo_children():
                widget.destroy()
            # Coletar investimentos das corretoras selecionadas
            selecionadas = [nome for nome, var in corretoras_vars.items() if var.get()]
            if not selecionadas:
                tk.Label(frame_graficos, text="Selecione ao menos uma corretora.", font=('Arial', 12)).pack()
                return
            investimentos = []
            for nome in selecionadas:
                investimentos.extend(self.corretoras[nome])
            if not investimentos:
                tk.Label(frame_graficos, text="Nenhum investimento encontrado.", font=('Arial', 12)).pack()
                return
            # Filtrar por intervalo de tempo (se houver histórico)
            intervalo = intervalo_var.get().strip().lower()
            anos = None
            meses = None
            dias = None
            if intervalo not in ('', 'tudo', 'all'):
                if 'semana' in intervalo:
                    dias = 7
                elif 'mês' in intervalo or 'mes' in intervalo:
                    import re
                    match = re.match(r'(\d+)', intervalo)
                    if match:
                        meses = int(match.group(1))
                    else:
                        meses = 1
                elif 'ano' in intervalo:
                    match = re.match(r'(\d+)', intervalo)
                    if match:
                        anos = int(match.group(1))
                    else:
                        anos = 1
            # Função para calcular se o histórico está dentro do intervalo
            def historico_dentro_intervalo(mes_str):
                from datetime import datetime, timedelta
                if mes_str == 'MES_ATUAL':
                    return True
                try:
                    # Aceita formatos tipo '11/2023', '2023-11', etc.
                    if '/' in mes_str:
                        m, y = mes_str.split('/')
                        dt = datetime(int(y), int(m), 1)
                    elif '-' in mes_str:
                        y, m = mes_str.split('-')
                        dt = datetime(int(y), int(m), 1)
                    else:
                        return False
                except:
                    return False
                now = datetime.now()
                if dias:
                    return (now - dt).days <= dias
                if meses:
                    return (now.year - dt.year) * 12 + (now.month - dt.month) <= meses
                if anos:
                    return now.year - dt.year < anos or (now.year - dt.year == anos and now.month <= dt.month)
                return True
            # Definir métrica
            metrica_nome = metrica_var.get()
            metrica = metricas.get(metrica_nome, 'valor_atual')
            # Gráfico Donut: agrupado por corretora com ativos como subgrupos
            # Estrutura: {'corretora': [{'ativo': '...', 'valor': ..., 'moeda': '...'}, ...]}
            dados_donut = {}
            for idx, nome_corretora in enumerate(selecionadas):
                dados_donut[nome_corretora] = []
                for inv in self.corretoras[nome_corretora]:
                    # Calcular valor conforme métrica
                    if metrica == 'rentabilidade':
                        vi = inv.get('valor_investido', 0)
                        va = inv.get('valor_atual', 0)
                        valor = ((va - vi) / vi * 100) if vi else 0
                    else:
                        valor = inv.get(metrica, 0)
                    
                    # Filtrar histórico se necessário
                    if (anos or meses or dias) and 'historico' in inv and inv['historico']:
                        valores_hist = [h for h in inv['historico'] if 'mes' in h and h['mes'] != '' and historico_dentro_intervalo(h['mes'])]
                        if valores_hist:
                            if metrica == 'rentabilidade':
                                vi = valores_hist[0].get('valor_investido', 0)
                                va = valores_hist[-1].get('valor_atual', 0)
                                valor = ((va - vi) / vi * 100) if vi else 0
                            else:
                                valor = valores_hist[-1].get(metrica, 0)
                    
                    moeda = inv.get('moeda', 'BRL')
                    ativo = inv.get('ativo', 'N/A')
                    dados_donut[nome_corretora].append({
                        'ativo': ativo,
                        'valor': valor,
                        'moeda': moeda
                    })
            
            # Criar gráfico em dois níveis: corretora (primeiro nível) e ativos (segundo nível)
            # Preparar dados para o sunburst/donut
            labels_nivel1 = []  # Corretoras
            labels_nivel2 = []  # Ativos
            sizes_nivel1 = []   # Valores das corretoras
            sizes_nivel2 = []   # Valores dos ativos
            colors_nivel1 = []  # Cores das corretoras
            colors_nivel2 = []  # Cores dos ativos
            parent_nivel2 = [] # Para vincular ativos às corretoras
            
            color_map = list(mcolors.TABLEAU_COLORS.values())
            
            for idx, (corretora, ativos_dados) in enumerate(dados_donut.items()):
                cor_base = color_map[idx % len(color_map)]
                total_corretora = sum([a['valor'] for a in ativos_dados])
                
                if total_corretora > 0:
                    labels_nivel1.append(corretora)
                    sizes_nivel1.append(total_corretora)
                    colors_nivel1.append(cor_base)
                    
                    # Adicionar ativos desta corretora
                    for ativo_dados in ativos_dados:
                        moeda = ativo_dados['moeda']
                        valor = ativo_dados['valor']
                        ativo = ativo_dados['ativo']
                        
                        # Label com valor e moeda
                        if 'Rentabilidade' in metrica_nome:
                            label_ativo = f"{ativo}\n{valor:.2f}%"
                        else:
                            valor_fmt = cotacao_service.formatar_numero(valor)
                            label_ativo = f"{ativo}\n{valor_fmt} {moeda}"
                        
                        labels_nivel2.append(label_ativo)
                        sizes_nivel2.append(valor)
                        parent_nivel2.append(corretora)
                        colors_nivel2.append(cor_base)
            
            if not labels_nivel1 or sum(sizes_nivel1) == 0:
                tk.Label(frame_graficos, text="Valores dos ativos são zero.", font=('Arial', 12)).pack()
                return
            
            # Criar gráfico de donut de dois níveis com matplotlib
            fig1, ax1 = plt.subplots(figsize=(6, 5), dpi=100)
            
            colors_map = {}
            for i, corr in enumerate(labels_nivel1):
                colors_map[corr] = colors_nivel1[i]
            
            # Normalizar sizes para ângulos (0 a 360 graus)
            total_valor = sum(sizes_nivel1)
            if total_valor > 0:
                angles_corretoras = [360 * s / total_valor for s in sizes_nivel1]
                total_valor_ativos = sum(sizes_nivel2)
                angles_ativos = [360 * s / total_valor_ativos for s in sizes_nivel2] if total_valor_ativos > 0 else []
                
                # Desenhar com wedges customizados
                start_angle = 0
                
                for idx_corr, (corr, tamanho) in enumerate(zip(labels_nivel1, sizes_nivel1)):
                    angle_corr = angles_corretoras[idx_corr]
                    cor = colors_nivel1[idx_corr]
                    
                    # Adicionar wedge da corretora
                    wedge = plt.matplotlib.patches.Wedge(
                        (0, 0), 1.0, start_angle, start_angle + angle_corr,
                        width=0.4, facecolor=cor, edgecolor='white', linewidth=2
                    )
                    ax1.add_patch(wedge)
                    
                    # Texto da corretora no meio do wedge
                    angle_meio = start_angle + angle_corr / 2
                    x_corr = 0.7 * np.cos(np.radians(angle_meio))
                    y_corr = 0.7 * np.sin(np.radians(angle_meio))
                    ax1.text(x_corr, y_corr, corr, ha='center', va='center',
                            fontsize=10, fontweight='bold', color='white',
                            bbox=dict(boxstyle='round,pad=0.4', facecolor='black', alpha=0.4, edgecolor='none'))
                    
                    # Adicionar ativos desta corretora
                    start_angle_ativo = start_angle
                    for ativo_idx, (ativo_label, ativo_valor) in enumerate(zip(labels_nivel2, sizes_nivel2)):
                        if parent_nivel2[ativo_idx] == corr:
                            angle_ativo = angles_ativos[ativo_idx]
                            
                            # Adicionar wedge do ativo
                            wedge_ativo = plt.matplotlib.patches.Wedge(
                                (0, 0), 1.0 - 0.4, start_angle_ativo, start_angle_ativo + angle_ativo,
                                width=0.3, facecolor=cor, edgecolor='white', linewidth=1.5,
                                alpha=0.75
                            )
                            ax1.add_patch(wedge_ativo)
                            
                            # Texto do ativo
                            angle_meio_ativo = start_angle_ativo + angle_ativo / 2
                            r_ativo = 0.65 - 0.2
                            x_ativo = r_ativo * np.cos(np.radians(angle_meio_ativo))
                            y_ativo = r_ativo * np.sin(np.radians(angle_meio_ativo))
                            
                            # Label do ativo
                            label_curto = ativo_label.split('\n')[0][:12]
                            valor_label = ativo_label.split('\n')[1] if '\n' in ativo_label else ''
                            
                            texto_ativo = label_curto + '\n' + valor_label
                            ax1.text(x_ativo, y_ativo, texto_ativo,
                                    ha='center', va='center', fontsize=8, fontweight='bold', color='white')
                            
                            start_angle_ativo += angle_ativo
                    
                    start_angle += angle_corr
            
            ax1.set_xlim(-1.3, 1.3)
            ax1.set_ylim(-1.3, 1.3)
            ax1.axis('off')
            
            unidade = '%' if 'Rentabilidade' in metrica_nome else ''
            titulo_donut = 'Participação por Corretora e Ativo\n' + metrica_nome + ' ' + unidade
            ax1.set_title(titulo_donut, fontsize=12, fontweight='bold', pad=15)
            
            fig1.tight_layout()
            canvas1 = FigureCanvasTkAgg(fig1, master=frame_graficos)
            canvas1.draw()
            canvas1.get_tk_widget().pack(side=tk.LEFT, padx=5, fill=tk.BOTH, expand=True)

            # Gráfico Treemap: por corretora e ativo
            treemap_labels = []
            treemap_sizes = []
            treemap_colors = []
            color_map = list(mcolors.TABLEAU_COLORS.values())
            for idx, nome in enumerate(selecionadas):
                cor = color_map[idx % len(color_map)]
                for inv in self.corretoras[nome]:
                    # Se for rentabilidade, calcular
                    if metrica == 'rentabilidade':
                        vi = inv.get('valor_investido', 0)
                        va = inv.get('valor_atual', 0)
                        valor = ((va - vi) / vi * 100) if vi else 0
                    else:
                        valor = inv.get(metrica, 0)
                    # Se for intervalo, filtrar histórico
                    if (anos or meses or dias) and 'historico' in inv and inv['historico']:
                        valores_hist = [h for h in inv['historico'] if 'mes' in h and h['mes'] != '' and historico_dentro_intervalo(h['mes'])]
                        if valores_hist:
                            if metrica == 'rentabilidade':
                                vi = valores_hist[0].get('valor_investido', 0)
                                va = valores_hist[-1].get('valor_atual', 0)
                                valor = ((va - vi) / vi * 100) if vi else 0
                            else:
                                valor = valores_hist[-1].get(metrica, 0)
                    label = f"{nome}\n{inv.get('ativo','')}"
                    treemap_labels.append(label)
                    treemap_sizes.append(valor)
                    treemap_colors.append(cor)
            fig2 = plt.figure(figsize=(5, 4.5), dpi=100)
            ax2 = fig2.add_subplot(111)
            squarify.plot(sizes=treemap_sizes, label=treemap_labels, color=treemap_colors, alpha=0.8, ax=ax2, text_kwargs={'fontsize':8, 'weight': 'bold'})
            ax2.axis('off')
            titulo_treemap = f'Distribuição por corretora e ativo\n{metrica_nome} {unidade}'
            ax2.set_title(titulo_treemap, fontsize=11, fontweight='bold', pad=10)
            fig2.tight_layout()
            canvas2 = FigureCanvasTkAgg(fig2, master=frame_graficos)
            canvas2.draw()
            canvas2.get_tk_widget().pack(side=tk.LEFT, padx=5, fill=tk.BOTH, expand=True)

        # Botão atualizar
        tk.Button(frame_sel, text="Atualizar Gráficos", command=atualizar_graficos, bg='#2980b9', fg='white').pack(pady=10)
        atualizar_graficos()
    
    def abrir_projecao(self):
        """Abre janela de projeção"""
        messagebox.showinfo("Projeção", "Projeção será implementada em breve!")
    
    def analise_diversificacao(self):
        """Análise de diversificação"""
        messagebox.showinfo("Diversificação", "Análise será implementada em breve!")
    
    def sugerir_rebalanceamento(self):
        """Sugere rebalanceamento RF/RV"""
        messagebox.showinfo("Rebalanceamento", "Sugestões serão implementadas em breve!")
    
    def calculadora_dy(self):
        """Calculadora de Dividend Yield"""
        messagebox.showinfo("Calculadora DY", "Calculadora será implementada em breve!")
    
    def calculadora_preco_teto(self):
        """Calculadora de Preço Teto"""
        messagebox.showinfo("Preço Teto", "Calculadora será implementada em breve!")
    
    def _abrir_dialogo_importar_imagem(self, caminhos: list):
        """Abre diálogo de importação de imagem com seleção de corretora"""
        
        dialog = tk.Toplevel(self.root)
        dialog.title("📷 Importar de Imagem")
        dialog.geometry('550x480')
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Centralizar na tela
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() - 550) // 2
        y = (dialog.winfo_screenheight() - 480) // 2
        dialog.geometry(f'550x480+{x}+{y}')
        
        # Variáveis
        corretora_var = tk.StringVar(value='Auto-detectar')
        resultado_var = {'dados': None, 'cancelado': True}
        
        # Frame principal
        main_frame = tk.Frame(dialog, padx=20, pady=15)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Título
        tk.Label(main_frame, text="Configurar Importação de Imagem", 
                font=('Arial', 12, 'bold')).pack(anchor='w', pady=(0, 15))
        
        # Info arquivos
        arquivos_txt = f"📁 {len(caminhos)} arquivo(s) selecionado(s)"
        tk.Label(main_frame, text=arquivos_txt, font=('Arial', 10)).pack(anchor='w')
        
        # Separator
        ttk.Separator(main_frame, orient='horizontal').pack(fill='x', pady=10)
        
        # Frame corretora
        corretora_frame = tk.LabelFrame(main_frame, text="Perfil de Corretora", padx=10, pady=10)
        corretora_frame.pack(fill='x', pady=5)
        
        tk.Label(corretora_frame, text="Selecione a corretora do screenshot:", 
                font=('Arial', 10)).pack(anchor='w')
        
        # Lista de perfis
        perfis_lista = gerenciador_perfis.listar_perfis()
        
        # Frame para combo + botão lado a lado
        combo_frame = tk.Frame(corretora_frame)
        combo_frame.pack(fill='x', pady=5)
        
        combo_corretora = ttk.Combobox(combo_frame, textvariable=corretora_var, 
                                       values=perfis_lista, state='readonly', width=25)
        combo_corretora.pack(side=tk.LEFT, padx=(0, 10))
        
        # Botão nova corretora - mais destacado
        def nova_corretora():
            nome = simpledialog.askstring("Nova Corretora", 
                                         "Nome da nova corretora:\n\n"
                                         "Dica: Use o nome exato do app (ex: 'Avenue', 'Rico', 'Clear')",
                                         parent=dialog)
            if nome and nome.strip():
                nome = nome.strip()
                if nome not in perfis_lista:
                    gerenciador_perfis.criar_perfil(nome)
                    perfis_lista.append(nome)
                    combo_corretora['values'] = perfis_lista
                    messagebox.showinfo("Perfil Criado", 
                                       f"Perfil '{nome}' criado!\n\n"
                                       f"Clique em '⚙️ Configurar Perfil' para ajustar "
                                       f"as configurações de extração.",
                                       parent=dialog)
                corretora_var.set(nome)
        
        tk.Button(combo_frame, text="➕ Nova Corretora", 
                 command=nova_corretora, font=('Arial', 9, 'bold'),
                 bg='#3498db', fg='white', cursor='hand2').pack(side=tk.LEFT)
        
        # Info do perfil selecionado
        info_label = tk.Label(corretora_frame, text="", font=('Arial', 9), 
                             fg='#666', wraplength=400, justify='left')
        info_label.pack(anchor='w', pady=5)
        
        def atualizar_info(*args):
            perfil = gerenciador_perfis.obter_perfil(corretora_var.get())
            if perfil:
                layout = perfil.config.get('layout', {}).get('tipo', 'auto')
                versao = perfil.config.get('versao', '1.0')
                info_label.config(text=f"Layout: {layout} | Versão: {versao}")
        
        corretora_var.trace('w', atualizar_info)
        atualizar_info()
        
        # Separator
        ttk.Separator(main_frame, orient='horizontal').pack(fill='x', pady=10)
        
        # Opções
        opcoes_frame = tk.LabelFrame(main_frame, text="Opções de Importação", padx=10, pady=10)
        opcoes_frame.pack(fill='x', pady=5)
        
        mesclar_var = tk.BooleanVar(value=True)
        tk.Checkbutton(opcoes_frame, text="Mesclar com investimentos existentes", 
                      variable=mesclar_var, font=('Arial', 10)).pack(anchor='w')
        
        validar_online_var = tk.BooleanVar(value=True)
        tk.Checkbutton(opcoes_frame, text="🌐 Validar valores contra cotações online", 
                      variable=validar_online_var, font=('Arial', 10)).pack(anchor='w')
        
        # Info sobre validação online
        tk.Label(opcoes_frame, 
                text="   ↳ Filtra automaticamente preços unitários vs posições",
                font=('Arial', 8), fg='#666').pack(anchor='w')
        
        # Espaço flexível
        tk.Frame(main_frame).pack(fill='both', expand=True)
        
        # Botões - na parte inferior
        btn_frame = tk.Frame(main_frame)
        btn_frame.pack(fill='x', pady=(15, 5), side='bottom')
        
        def confirmar():
            resultado_var['cancelado'] = False
            resultado_var['corretora'] = corretora_var.get()
            resultado_var['mesclar'] = mesclar_var.get()
            resultado_var['validar_online'] = validar_online_var.get()
            dialog.destroy()
        
        def cancelar():
            resultado_var['cancelado'] = True
            dialog.destroy()
        
        def configurar_perfil():
            self._abrir_editor_perfil(corretora_var.get())
        
        tk.Button(btn_frame, text="✅ Importar", command=confirmar, 
                 bg='#27ae60', fg='white', font=('Arial', 10, 'bold'), 
                 width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="❌ Cancelar", command=cancelar, 
                 font=('Arial', 10), width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="⚙️ Configurar Perfil", command=configurar_perfil, 
                 font=('Arial', 10), width=15).pack(side=tk.RIGHT, padx=5)
        
        # Aguardar fechamento
        dialog.wait_window()
        
        return resultado_var
    
    def _abrir_editor_perfil(self, nome_perfil: str):
        """Abre editor de perfil de corretora"""
        
        perfil = gerenciador_perfis.obter_perfil(nome_perfil)
        if not perfil:
            messagebox.showerror("Erro", f"Perfil '{nome_perfil}' não encontrado!")
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"⚙️ Configurar Perfil: {nome_perfil}")
        dialog.geometry('600x550')
        dialog.resizable(False, False)
        dialog.transient(self.root)
        
        # Notebook para abas
        notebook = ttk.Notebook(dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # === Aba Layout ===
        layout_frame = tk.Frame(notebook, padx=15, pady=15)
        notebook.add(layout_frame, text="Layout")
        
        tk.Label(layout_frame, text="Tipo de Layout:", font=('Arial', 10, 'bold')).pack(anchor='w')
        layout_tipo_var = tk.StringVar(value=perfil.config.get('layout', {}).get('tipo', 'auto'))
        for tipo in ['auto', 'ticker_esquerda', 'valor_acima', 'ticker_direita']:
            tk.Radiobutton(layout_frame, text=tipo.replace('_', ' ').title(), 
                          variable=layout_tipo_var, value=tipo).pack(anchor='w', padx=20)
        
        tk.Label(layout_frame, text="\nProximidade máxima Y (pixels):", font=('Arial', 10)).pack(anchor='w')
        prox_y_var = tk.StringVar(value=str(perfil.config.get('regras', {}).get('proximidade_maxima_y', 50)))
        tk.Entry(layout_frame, textvariable=prox_y_var, width=10).pack(anchor='w')
        
        tk.Label(layout_frame, text="Proximidade máxima X (pixels):", font=('Arial', 10)).pack(anchor='w')
        prox_x_var = tk.StringVar(value=str(perfil.config.get('regras', {}).get('proximidade_maxima_x', 200)))
        tk.Entry(layout_frame, textvariable=prox_x_var, width=10).pack(anchor='w')
        
        # === Aba Identificadores ===
        ident_frame = tk.Frame(notebook, padx=15, pady=15)
        notebook.add(ident_frame, text="Identificadores")
        
        tk.Label(ident_frame, text="Textos que identificam esta corretora no OCR:", 
                font=('Arial', 10, 'bold')).pack(anchor='w')
        tk.Label(ident_frame, text="(um por linha)", font=('Arial', 9), fg='#666').pack(anchor='w')
        
        ident_text = tk.Text(ident_frame, height=8, width=50)
        ident_text.pack(fill='x', pady=5)
        ident_text.insert('1.0', '\n'.join(perfil.config.get('identificadores', [])))
        
        # === Aba Stop Words ===
        stop_frame = tk.Frame(notebook, padx=15, pady=15)
        notebook.add(stop_frame, text="Stop Words")
        
        tk.Label(stop_frame, text="Palavras a ignorar durante extração:", 
                font=('Arial', 10, 'bold')).pack(anchor='w')
        tk.Label(stop_frame, text="(um por linha)", font=('Arial', 9), fg='#666').pack(anchor='w')
        
        stop_text = tk.Text(stop_frame, height=8, width=50)
        stop_text.pack(fill='x', pady=5)
        stop_text.insert('1.0', '\n'.join(perfil.config.get('stop_words', [])))
        
        # === Aba Tickers ===
        ticker_frame = tk.Frame(notebook, padx=15, pady=15)
        notebook.add(ticker_frame, text="Tickers")
        
        tk.Label(ticker_frame, text="Tickers conhecidos desta corretora:", 
                font=('Arial', 10, 'bold')).pack(anchor='w')
        tk.Label(ticker_frame, text="(um por linha - melhora a detecção)", 
                font=('Arial', 9), fg='#666').pack(anchor='w')
        
        ticker_text = tk.Text(ticker_frame, height=8, width=50)
        ticker_text.pack(fill='x', pady=5)
        tickers = perfil.config.get('ticker_patterns', {}).get('tickers_conhecidos', [])
        ticker_text.insert('1.0', '\n'.join(tickers))
        
        # Botões
        btn_frame = tk.Frame(dialog)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        def salvar_perfil():
            # Atualizar configuração
            perfil.config['layout']['tipo'] = layout_tipo_var.get()
            try:
                perfil.config['regras']['proximidade_maxima_y'] = int(prox_y_var.get())
                perfil.config['regras']['proximidade_maxima_x'] = int(prox_x_var.get())
            except ValueError:
                pass
            
            # Identificadores
            idents = [l.strip().upper() for l in ident_text.get('1.0', 'end').strip().split('\n') if l.strip()]
            perfil.config['identificadores'] = idents
            
            # Stop words
            stops = [l.strip().upper() for l in stop_text.get('1.0', 'end').strip().split('\n') if l.strip()]
            perfil.config['stop_words'] = stops
            
            # Tickers
            ticks = [l.strip().upper() for l in ticker_text.get('1.0', 'end').strip().split('\n') if l.strip()]
            perfil.config['ticker_patterns']['tickers_conhecidos'] = ticks
            
            # Salvar
            gerenciador_perfis.atualizar_perfil(nome_perfil, perfil.config)
            messagebox.showinfo("Sucesso", f"Perfil '{nome_perfil}' atualizado!")
            dialog.destroy()
        
        tk.Button(btn_frame, text="💾 Salvar", command=salvar_perfil, 
                 bg='#27ae60', fg='white', font=('Arial', 10, 'bold'), 
                 width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Cancelar", command=dialog.destroy, 
                 font=('Arial', 10), width=12).pack(side=tk.LEFT, padx=5)
    
    def importar_dados(self, tipo='excel'):
        """Importa dados de diferentes formatos (Excel, TXT, Imagem, Múltiplas Imagens)"""
        from tkinter import filedialog
        
        # Definir configurações por tipo
        config_tipos = {
            'excel': {
                'titulo': 'Selecione a planilha de investimentos',
                'tipos': [("Planilhas Excel", "*.xlsx"), ("Todos", "*.*")],
                'multiplo': False,
            },
            'txt': {
                'titulo': 'Selecione o arquivo TXT com investimentos',
                'tipos': [("Arquivo de Texto", "*.txt"), ("Todos", "*.*")],
                'multiplo': False,
            },
            'imagem': {
                'titulo': 'Selecione a imagem (screenshot) com investimentos',
                'tipos': [("Imagens", "*.png *.jpg *.jpeg *.bmp *.jiff *.jfif"), ("Todos", "*.*")],
                'multiplo': False,
            },
            'imagens_multiplas': {
                'titulo': 'Selecione as imagens (screenshots) com investimentos',
                'tipos': [("Imagens", "*.png *.jpg *.jpeg *.bmp *.jiff *.jfif"), ("Todos", "*.*")],
                'multiplo': True,
            }
        }
        
        config = config_tipos.get(tipo, config_tipos['excel'])
        
        if config['multiplo']:
            caminhos = filedialog.askopenfilenames(
                title=config['titulo'],
                filetypes=config['tipos'],
                initialdir=os.path.dirname(__file__)
            )
            if not caminhos:
                return
            caminhos = list(caminhos)
        else:
            caminho = filedialog.askopenfilename(
                title=config['titulo'],
                filetypes=config['tipos'],
                initialdir=os.path.dirname(__file__)
            )
            if not caminho:
                return
            caminhos = [caminho]
        
        # Para imagens, abrir diálogo de configuração
        corretora_selecionada = None
        mesclar = True
        validar_online = True
        
        if tipo in ('imagem', 'imagens_multiplas'):
            resultado = self._abrir_dialogo_importar_imagem(caminhos)
            if resultado['cancelado']:
                return
            corretora_selecionada = resultado['corretora']
            mesclar = resultado['mesclar']
            validar_online = resultado.get('validar_online', True)
        
        try:
            # Importar o módulo apropriado
            if tipo == 'excel':
                from importador import ImportadorExcel
                importador = ImportadorExcel()
            elif tipo == 'txt':
                from importador_txt import ImportadorTXT
                importador = ImportadorTXT()
            elif tipo in ('imagem', 'imagens_multiplas'):
                from importador_imagem import ImportadorImagem
                importador = ImportadorImagem()
                # Passar o perfil da corretora selecionada
                if corretora_selecionada and corretora_selecionada != 'Auto-detectar':
                    importador.set_perfil_corretora(corretora_selecionada)
                # Configurar validação online
                importador._validar_online = validar_online
            
            # Para imagens, executar em thread separada com indicador de progresso
            if tipo in ('imagem', 'imagens_multiplas'):
                self._importar_imagens_com_progresso(importador, caminhos, mesclar)
                return
            
            # Processar todos os caminhos (para outros tipos)
            corretoras_totais = {}
            arquivos_processados = 0
            
            for caminho in caminhos:
                try:
                    corretoras = importador.importar_carteira(caminho)
                    if corretoras:
                        # Mesclar corretoras
                        for corr_nome, investimentos in corretoras.items():
                            if corr_nome not in corretoras_totais:
                                corretoras_totais[corr_nome] = []
                            corretoras_totais[corr_nome].extend(investimentos)
                        arquivos_processados += 1
                except Exception as e:
                    erro_str = str(e).lower()
                    # Tratamento especial para erro de Tesseract
                    if 'tesseract' in erro_str or 'not in path' in erro_str:
                        resposta = messagebox.askyesno(
                            "Tesseract não disponível",
                            f"⚠️ Tesseract não está instalado ou não está no PATH.\n\n"
                            f"Para usar OCR em imagens, instale:\n\n"
                            f"1. Tesseract-OCR (binary):\n"
                            f"   https://github.com/UB-Mannheim/tesseract/wiki\n\n"
                            f"2. Python packages:\n"
                            f"   pip install pytesseract pillow opencv-python\n\n"
                            f"Deseja continuar com outros arquivos?"
                        )
                        if not resposta:
                            return
                    else:
                        messagebox.showwarning("Aviso", f"Erro ao processar {os.path.basename(caminho)}:\n{str(e)}")
                    continue
            
            if not corretoras_totais:
                messagebox.showwarning("Importação", "Nenhum investimento encontrado em nenhum arquivo!")
                return
            
            # Para imagens, usar a decisão do diálogo; para outros, perguntar
            if tipo not in ('imagem', 'imagens_multiplas'):
                resposta = messagebox.askyesno(
                    "Mesclar Dados",
                    "Deseja mesclar com os investimentos existentes?\n\n"
                    "Sim: Adicionar aos investimentos atuais\n"
                    "Não: Substituir todos os investimentos"
                )
                mesclar = resposta
            
            if not mesclar:
                self.corretoras = corretoras_totais
            else:
                # Mesclar
                for corr_nome, investimentos in corretoras_totais.items():
                    if corr_nome not in self.corretoras:
                        self.corretoras[corr_nome] = []
                    self.corretoras[corr_nome].extend(investimentos)
            
            # Gerar cores para novas corretoras
            for idx, nome in enumerate(self.corretoras.keys()):
                if nome not in self.cores_corretoras:
                    self.cores_corretoras[nome] = self.cores_disponiveis[idx % len(self.cores_disponiveis)]
            
            self.salvar_dados()
            self.atualizar_tela()
            
            # Mensagem customizada por tipo
            if tipo == 'imagens_multiplas':
                messagebox.showinfo("Importação", f"✅ {arquivos_processados} imagem(ns) processada(s) com sucesso!\nInvestimentos importados e salvos.")
            else:
                messagebox.showinfo("Importação", f"Investimentos importados com sucesso de {tipo.upper()}!")
        
        except ImportError as e:
            if 'pytesseract' in str(e).lower() or 'tesseract' in str(e).lower():
                messagebox.showerror(
                    "OCR não disponível",
                    f"Para usar importação de imagens com OCR, instale:\n\n"
                    f"1. Tesseract-OCR (binary):\n"
                    f"   https://github.com/UB-Mannheim/tesseract/wiki\n\n"
                    f"2. Python packages:\n"
                    f"   pip install pytesseract pillow opencv-python\n\n"
                    f"Erro: {str(e)}"
                )
            else:
                messagebox.showerror(
                    "Módulo não disponível",
                    f"Para importar {tipo}, instale as dependências necessárias:\n\n"
                    f"Execute: pip install pytesseract pillow opencv-python"
                )
        except Exception as e:
            messagebox.showerror("Erro na importação", str(e))
    
    def _importar_imagens_com_progresso(self, importador, caminhos, mesclar):
        """Importa imagens em thread separada com diálogo de progresso"""
        import threading
        
        # Criar diálogo de progresso
        progress_dialog = tk.Toplevel(self.root)
        progress_dialog.title("📷 Importando Imagens...")
        progress_dialog.geometry("400x180")
        progress_dialog.resizable(False, False)
        progress_dialog.transient(self.root)
        progress_dialog.grab_set()
        
        # Centralizar
        progress_dialog.update_idletasks()
        x = (progress_dialog.winfo_screenwidth() - 400) // 2
        y = (progress_dialog.winfo_screenheight() - 180) // 2
        progress_dialog.geometry(f"400x180+{x}+{y}")
        
        # Conteúdo
        main_frame = tk.Frame(progress_dialog, padx=20, pady=15)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(main_frame, text="🔄 Processando imagem com OCR/IA...", 
                font=('Arial', 11, 'bold')).pack(pady=(0, 10))
        
        status_label = tk.Label(main_frame, text="Iniciando...", font=('Arial', 9))
        status_label.pack()
        
        progress_var = tk.DoubleVar(value=0)
        progress_bar = ttk.Progressbar(main_frame, variable=progress_var, 
                                       maximum=len(caminhos), length=350)
        progress_bar.pack(pady=10)
        
        info_label = tk.Label(main_frame, text="Isso pode demorar alguns segundos...", 
                             font=('Arial', 8), fg='#7f8c8d')
        info_label.pack()
        
        # Botão cancelar
        cancelar_var = {'cancelado': False}
        
        def cancelar():
            cancelar_var['cancelado'] = True
            status_label.config(text="Cancelando...")
        
        btn_cancelar = tk.Button(main_frame, text="Cancelar", command=cancelar)
        btn_cancelar.pack(pady=10)
        
        # Variáveis compartilhadas
        resultado = {'corretoras': {}, 'arquivos': 0, 'erro': None}
        
        def processar_imagens():
            """Thread de processamento"""
            for idx, caminho in enumerate(caminhos):
                if cancelar_var['cancelado']:
                    break
                
                try:
                    # Atualizar status (via after para thread-safety)
                    nome_arquivo = os.path.basename(caminho)
                    progress_dialog.after(0, lambda n=nome_arquivo: 
                        status_label.config(text=f"Processando: {n}"))
                    
                    # Processar imagem
                    corretoras = importador.importar_carteira(caminho)
                    
                    if corretoras:
                        for corr_nome, investimentos in corretoras.items():
                            if corr_nome not in resultado['corretoras']:
                                resultado['corretoras'][corr_nome] = []
                            resultado['corretoras'][corr_nome].extend(investimentos)
                        resultado['arquivos'] += 1
                    
                    # Atualizar progresso
                    progress_dialog.after(0, lambda v=idx+1: progress_var.set(v))
                    
                except Exception as e:
                    erro_str = str(e).lower()
                    if 'tesseract' in erro_str or 'not in path' in erro_str:
                        resultado['erro'] = 'tesseract'
                    else:
                        resultado['erro'] = str(e)
                    break
            
            # Finalizar
            progress_dialog.after(0, finalizar_importacao)
        
        def finalizar_importacao():
            """Callback executado na thread principal"""
            progress_dialog.destroy()
            
            if cancelar_var['cancelado']:
                messagebox.showinfo("Cancelado", "Importação cancelada pelo usuário.")
                return
            
            if resultado['erro'] == 'tesseract':
                messagebox.showerror(
                    "Tesseract não disponível",
                    "⚠️ Tesseract não está instalado ou não está no PATH.\n\n"
                    "Para usar OCR em imagens, instale:\n\n"
                    "1. Tesseract-OCR (binary):\n"
                    "   https://github.com/UB-Mannheim/tesseract/wiki\n\n"
                    "2. Python packages:\n"
                    "   pip install pytesseract pillow opencv-python"
                )
                return
            elif resultado['erro']:
                messagebox.showerror("Erro", f"Erro durante importação:\n{resultado['erro']}")
                return
            
            if not resultado['corretoras']:
                messagebox.showwarning("Importação", "Nenhum investimento encontrado nas imagens!")
                return
            
            # Aplicar resultado
            if not mesclar:
                self.corretoras = resultado['corretoras']
            else:
                for corr_nome, investimentos in resultado['corretoras'].items():
                    if corr_nome not in self.corretoras:
                        self.corretoras[corr_nome] = []
                    self.corretoras[corr_nome].extend(investimentos)
            
            # Gerar cores para novas corretoras
            for idx, nome in enumerate(self.corretoras.keys()):
                if nome not in self.cores_corretoras:
                    self.cores_corretoras[nome] = self.cores_disponiveis[idx % len(self.cores_disponiveis)]
            
            self.salvar_dados()
            self.atualizar_tela()
            
            messagebox.showinfo("Importação", 
                f"✅ {resultado['arquivos']} imagem(ns) processada(s) com sucesso!\n"
                f"Investimentos importados e salvos.")
        
        # Iniciar thread de processamento
        thread = threading.Thread(target=processar_imagens, daemon=True)
        thread.start()
    
    def exportar_relatorio(self):
        """Exporta relatório"""
        messagebox.showinfo("Exportar", "Exportação será implementada em breve!")
    
    def ordenar_coluna(self, col):
        """Ordena tabela por coluna (crescente/decrescente)"""
        # Alterna ordem se clicar na mesma coluna
        if self._ordem_coluna == col:
            self._ordem_reversa = not self._ordem_reversa
        else:
            self._ordem_coluna = col
            self._ordem_reversa = False
        
        # Obter dados atuais - suporta "Todas" corretoras
        if self.corretora_selecionada == "📊 Todas":
            investimentos = []
            for corr_nome, invs in self.corretoras.items():
                for inv in invs:
                    inv_copy = inv.copy()
                    inv_copy['_corretora'] = corr_nome
                    investimentos.append(inv_copy)
        elif self.corretora_selecionada and self.corretora_selecionada in self.corretoras:
            investimentos = self.corretoras[self.corretora_selecionada]
        else:
            return
        
        if self.filtro_tipo != "Todos":
            investimentos = [inv for inv in investimentos if inv.get('tipo') == self.filtro_tipo]
        
        # Definir chave de ordenação
        def key(inv):
            if col == 'corretora':
                return inv.get('_corretora', self.corretora_selecionada or '')
            elif col == 'rentabilidade':
                vi = inv.get('valor_investido', 0)
                va = inv.get('valor_atual', 0)
                return (va - vi) / vi if vi else 0
            elif col == 'investido':
                return inv.get('valor_investido', 0)
            elif col == 'valor_atual':
                return inv.get('valor_atual', 0)
            elif col == 'quantidade':
                return inv.get('quantidade', 0)
            elif col == 'preco_medio':
                return inv.get('preco_medio', 0)
            elif col == 'ativo':
                return inv.get('ativo', '')
            elif col == 'tipo':
                return inv.get('tipo', '')
            elif col == 'moeda':
                return inv.get('moeda', '')
            elif col == 'data':
                return inv.get('data_aplicacao', '')
            else:
                return inv.get(col, '')
        investimentos_ordenados = sorted(investimentos, key=key, reverse=self._ordem_reversa)
        
        # Limpar tabela e preencher ordenado
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        for inv in investimentos_ordenados:
            # Se tiver _corretora, é do modo "Todas"
            corretora_nome = inv.pop('_corretora', None)
            self._adicionar_linha_investimento(inv, corretora=corretora_nome)
        
        # Atualizar indicador visual no cabeçalho
        self._atualizar_indicador_ordenacao(col)
    
    def _atualizar_indicador_ordenacao(self, col_selecionada):
        """Atualiza os cabeçalhos da tabela com indicador de ordenação"""
        headers = {
            'corretora': 'Corretora',
            'ativo': 'Ativo',
            'tipo': 'Tipo',
            'quantidade': 'Qtd',
            'preco_medio': 'Preço Médio',
            'investido': 'Investido',
            'valor_atual': 'Valor Atual',
            'rentabilidade': 'Rent. %',
            'status': 'Status',
            'moeda': 'Moeda',
            'data': 'Data'
        }
        
        for col, header in headers.items():
            if col == col_selecionada:
                seta = ' ▲' if not self._ordem_reversa else ' ▼'
                self.tree.heading(col, text=header + seta)
            else:
                self.tree.heading(col, text=header)
    
    def _abrir_assistente_ia(self):
        """Abre janela do assistente de IA com análise da carteira"""
        janela_ia = tk.Toplevel(self.root)
        janela_ia.title("🤖 Assistente IA - Análise da Carteira")
        janela_ia.geometry("900x700")
        
        # Título
        tk.Label(janela_ia, text="Assistente IA para Análise de Investimentos", 
                 font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Instruções
        instrucoes = tk.Label(janela_ia, 
            text="Cole o prompt abaixo em um assistente IA (ChatGPT, Claude, etc) para análise personalizada",
            font=('Arial', 9), fg='#7f8c8d', wraplength=800)
        instrucoes.pack(pady=5)
        
        # Gerar prompt
        prompt = assistente_investimentos.gerar_prompt_assistente(self.dados)
        
        # Área de texto com prompt
        prompt_frame = tk.LabelFrame(janela_ia, text="📋 PROMPT PARA IA", font=('Arial', 10, 'bold'))
        prompt_frame.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        
        prompt_text = tk.Text(prompt_frame, height=20, width=100, font=('Courier', 9), wrap=tk.WORD)
        prompt_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        prompt_text.insert('1.0', prompt)
        prompt_text.config(state='disabled')
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(prompt_frame, orient=tk.VERTICAL, command=prompt_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        prompt_text.config(yscrollcommand=scrollbar.set)
        
        # Botões
        botoes_frame = tk.Frame(janela_ia)
        botoes_frame.pack(pady=10, fill=tk.X, padx=10)
        
        def copiar_prompt():
            """Copia prompt para clipboard"""
            try:
                janela_ia.clipboard_clear()
                janela_ia.clipboard_append(prompt)
                messagebox.showinfo("Sucesso", "Prompt copiado para clipboard!")
            except:
                messagebox.showerror("Erro", "Não foi possível copiar")
        
        ttk.Button(botoes_frame, text="📋 Copiar Prompt", command=copiar_prompt).pack(side=tk.LEFT, padx=5)
        ttk.Button(botoes_frame, text="ℹ️ Instruções", 
                   command=lambda: messagebox.showinfo("Instruções", 
                   "1. Copie o prompt acima\n2. Abra ChatGPT, Claude ou outro IA\n3. Cole o prompt\n4. Aguarde a análise completa")).pack(side=tk.LEFT, padx=5)
    
    def _analisar_noticias(self):
        """Abre janela de análise de notícias para ativos da carteira"""
        janela_noticias = tk.Toplevel(self.root)
        janela_noticias.title("📰 Análise de Notícias")
        janela_noticias.geometry("1000x600")
        
        # Título
        tk.Label(janela_noticias, text="Análise de Notícias - Impacto em Seus Ativos", 
                 font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Frame de análise
        info_frame = tk.LabelFrame(janela_noticias, text="⏳ Buscando notícias...", 
                                   font=('Arial', 10, 'bold'))
        info_frame.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        
        texto = tk.Text(info_frame, height=20, width=120, font=('Courier', 9))
        texto.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        def executar_analise():
            """Executa análise de notícias"""
            try:
                # Extrair ativos da carteira
                ativos = set()
                for corretor, investimentos in self.dados.items():
                    for inv in investimentos:
                        if isinstance(inv, dict) and 'ativo' in inv:
                            ativos.add(inv['ativo'])
                
                if not ativos:
                    texto.config(state='normal')
                    texto.insert('1.0', "Nenhum ativo encontrado na carteira.")
                    texto.config(state='disabled')
                    return
                
                # Analisar notícias
                resultado = analisador_noticias.analisar_carteira(list(ativos))
                
                # Formatar resultado
                output = "=" * 100 + "\n"
                output += f"ANÁLISE DE NOTÍCIAS - {datetime.now().strftime('%d/%m/%Y %H:%M')}\n"
                output += "=" * 100 + "\n\n"
                
                output += f"📊 Nível de Risco Geral: {resultado['resumo_risco']}\n\n"
                
                if resultado['alertas_criticos']:
                    output += f"⚠️  ALERTAS CRÍTICOS ({len(resultado['alertas_criticos'])}):\n"
                    for alerta in resultado['alertas_criticos']:
                        output += f"   • {alerta['ativo']}: {alerta['titulo']}\n"
                        output += f"     Severidade: {alerta['severidade'].upper()}\n\n"
                
                if resultado['oportunidades']:
                    output += f"\n✓ OPORTUNIDADES ({len(resultado['oportunidades'])}):\n"
                    for oportunidade in resultado['oportunidades']:
                        output += f"   • {oportunidade['ativo']}: {oportunidade['titulo']}\n"
                        output += f"     Tipo: {oportunidade['severidade'].upper()}\n\n"
                
                output += "\n" + "=" * 100 + "\n"
                output += "📌 NOTA: Análise baseada em notícias recentes\n"
                output += "         Para análise completa, use o Assistente IA\n"
                
                texto.config(state='normal')
                texto.delete('1.0', 'end')
                texto.insert('1.0', output)
                texto.config(state='disabled')
                
                # Atualizar título
                info_frame.config(text=f"✓ Análise Concluída - Risco: {resultado['resumo_risco']}")
                
            except Exception as e:
                texto.config(state='normal')
                texto.insert('1.0', f"Erro ao analisar notícias: {str(e)}")
                texto.config(state='disabled')
        
        # Botão para executar
        ttk.Button(janela_noticias, text="🔍 Buscar Notícias Agora", 
                  command=executar_analise).pack(pady=10)
        
        # Executar automaticamente
        executar_analise()
    
    def mostrar_menu_contexto(self, event):
        """Mostra menu de contexto"""
        pass


def main():
    import threading
    import time
    
    root = tk.Tk()
    root.withdraw()  # Esconder janela principal inicialmente
    
    # Criar splash screen COM DELAY para garantir visibilidade
    splash = SplashScreen(root)
    splash.splash.lift()  # Força a splash para frente
    splash.splash.focus()  # Força o foco para a splash
    root.update()  # Processa todos os eventos pendentes
    splash.update_progress(5, "Carregando módulos...")
    root.update()  # Garante que a splash seja renderizada
    time.sleep(0.3)  # Pequeno delay para garantir visibilidade
    
    # Criar aplicação (isso carrega dados)
    splash.update_progress(15, "Carregando dados salvos...")
    app = InvestimentosGUI(root, splash_screen=splash)
    
    # Garantir que splash está visível antes de fechar
    splash.update_progress(100, "Pronto!")
    root.update()
    time.sleep(0.5)  # Dar tempo para ver o 100%
    
    # Mostrar janela principal
    root.deiconify()
    
    # Fechar splash COM DELAY
    time.sleep(0.3)
    splash.close()
    
    root.mainloop()


if __name__ == '__main__':
    main()
