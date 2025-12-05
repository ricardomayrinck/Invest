# 🛠️ Guia de Desenvolvimento - Investimentos

## Para Você Implementar

Este guia ajuda você a completar as funcionalidades marcadas como "será implementado em breve".

---

## 1️⃣ CRUD de Investimentos

### Localização
Arquivo: `Investimentos_GUI.py`
Métodos: `novo_investimento()`, `editar_investimento()`, `remover_investimento()`

### Template: novo_investimento()
```python
def novo_investimento(self):
    """Abre diálogo para novo investimento"""
    if not self.corretora_selecionada:
        messagebox.showwarning("Atenção", "Selecione uma corretora primeiro!")
        return
    
    # Criar janela popup
    dialog = tk.Toplevel(self.root)
    dialog.title("Novo Investimento")
    dialog.geometry("500x600")
    dialog.transient(self.root)
    dialog.grab_set()
    
    # Frame principal
    frame = tk.Frame(dialog, padx=20, pady=20)
    frame.pack(fill=tk.BOTH, expand=True)
    
    # Campos
    tk.Label(frame, text="Ativo:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=5)
    entry_ativo = tk.Entry(frame, width=30)
    entry_ativo.grid(row=0, column=1, pady=5)
    
    tk.Label(frame, text="Tipo:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky='w', pady=5)
    combo_tipo = ttk.Combobox(frame, values=self.tipos_ativos, state='readonly', width=28)
    combo_tipo.grid(row=1, column=1, pady=5)
    combo_tipo.set(self.tipos_ativos[0])
    
    tk.Label(frame, text="Quantidade:", font=('Arial', 10, 'bold')).grid(row=2, column=0, sticky='w', pady=5)
    entry_qtd = tk.Entry(frame, width=30)
    entry_qtd.grid(row=2, column=1, pady=5)
    
    tk.Label(frame, text="Preço Médio:", font=('Arial', 10, 'bold')).grid(row=3, column=0, sticky='w', pady=5)
    entry_preco = tk.Entry(frame, width=30)
    entry_preco.grid(row=3, column=1, pady=5)
    
    tk.Label(frame, text="Valor Atual:", font=('Arial', 10, 'bold')).grid(row=4, column=0, sticky='w', pady=5)
    entry_atual = tk.Entry(frame, width=30)
    entry_atual.grid(row=4, column=1, pady=5)
    
    tk.Label(frame, text="Moeda:", font=('Arial', 10, 'bold')).grid(row=5, column=0, sticky='w', pady=5)
    combo_moeda = ttk.Combobox(frame, values=['BRL', 'USD', 'EUR'], state='readonly', width=28)
    combo_moeda.grid(row=5, column=1, pady=5)
    combo_moeda.set('BRL')
    
    tk.Label(frame, text="Data Aplicação:", font=('Arial', 10, 'bold')).grid(row=6, column=0, sticky='w', pady=5)
    entry_data = tk.Entry(frame, width=30)
    entry_data.insert(0, datetime.now().strftime('%Y-%m-%d'))
    entry_data.grid(row=6, column=1, pady=5)
    
    tk.Label(frame, text="Observações:", font=('Arial', 10, 'bold')).grid(row=7, column=0, sticky='w', pady=5)
    text_obs = tk.Text(frame, width=30, height=4)
    text_obs.grid(row=7, column=1, pady=5)
    
    # Função de salvar
    def salvar():
        # Validar
        if not entry_ativo.get().strip():
            messagebox.showwarning("Atenção", "Informe o nome do ativo!")
            return
        
        try:
            qtd = float(entry_qtd.get())
            preco = float(entry_preco.get())
            atual = float(entry_atual.get())
        except ValueError:
            messagebox.showwarning("Atenção", "Valores numéricos inválidos!")
            return
        
        # Criar investimento
        investimento = {
            'ativo': entry_ativo.get().strip(),
            'tipo': combo_tipo.get(),
            'quantidade': qtd,
            'preco_medio': preco,
            'valor_investido': qtd * preco,
            'valor_atual': atual,
            'moeda': combo_moeda.get(),
            'data_aplicacao': entry_data.get(),
            'observacoes': text_obs.get('1.0', 'end-1c')
        }
        
        # Adicionar à corretora
        self.corretoras[self.corretora_selecionada].append(investimento)
        
        # Salvar e atualizar
        self.salvar_dados()
        self.atualizar_tela()
        
        dialog.destroy()
        messagebox.showinfo("Sucesso", "Investimento adicionado!")
    
    # Botões
    btn_frame = tk.Frame(frame)
    btn_frame.grid(row=8, column=0, columnspan=2, pady=20)
    
    ttk.Button(btn_frame, text="Salvar", command=salvar).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Cancelar", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
```

### Template: editar_investimento()
```python
def editar_investimento(self):
    """Edita investimento selecionado"""
    selection = self.tree.selection()
    if not selection:
        messagebox.showwarning("Atenção", "Selecione um investimento!")
        return
    
    # Obter dados da linha
    item = self.tree.item(selection[0])
    valores = item['values']
    
    # Encontrar investimento na lista
    ativo = valores[0]
    investimentos = self.corretoras[self.corretora_selecionada]
    
    investimento = None
    idx = None
    for i, inv in enumerate(investimentos):
        if inv['ativo'] == ativo:
            investimento = inv
            idx = i
            break
    
    if not investimento:
        messagebox.showerror("Erro", "Investimento não encontrado!")
        return
    
    # Abrir diálogo similar ao novo_investimento, mas com campos preenchidos
    # (código similar ao novo_investimento, mas com entry.insert() para preencher)
    # No botão Salvar, fazer: self.corretoras[corretora][idx] = investimento_atualizado
```

### Template: remover_investimento()
```python
def remover_investimento(self):
    """Remove investimento selecionado"""
    selection = self.tree.selection()
    if not selection:
        messagebox.showwarning("Atenção", "Selecione um investimento!")
        return
    
    # Confirmar
    if not messagebox.askyesno("Confirmar", "Deseja realmente remover este investimento?"):
        return
    
    # Obter ativo
    item = self.tree.item(selection[0])
    ativo = item['values'][0]
    
    # Remover da lista
    investimentos = self.corretoras[self.corretora_selecionada]
    self.corretoras[self.corretora_selecionada] = [
        inv for inv in investimentos if inv['ativo'] != ativo
    ]
    
    # Salvar e atualizar
    self.salvar_dados()
    self.atualizar_tela()
    
    messagebox.showinfo("Sucesso", "Investimento removido!")
```

---

## 2️⃣ Dashboard com Gráficos

### Localização
Método: `abrir_dashboard()`

### Template
```python
def abrir_dashboard(self):
    """Abre dashboard completo com gráficos"""
    if not GRAFICOS_DISPONIVEIS:
        messagebox.showwarning("Atenção", 
            "Instale matplotlib para visualizar gráficos:\n\npip install matplotlib numpy scipy")
        return
    
    # Obter todos os investimentos
    todos = []
    for investimentos in self.corretoras.values():
        todos.extend(investimentos)
    
    if not todos:
        messagebox.showinfo("Atenção", "Nenhum investimento cadastrado!")
        return
    
    # Criar janela
    dash = tk.Toplevel(self.root)
    dash.title("📊 Dashboard de Investimentos")
    dash.geometry("1200x800")
    
    # Criar figura matplotlib
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle('Dashboard de Investimentos', fontsize=16, fontweight='bold')
    
    # Gráfico 1: Pizza - Distribuição por Tipo
    grupos_tipo = MetricasInvestimentos.agrupar_por_tipo(todos)
    tipos = list(grupos_tipo.keys())
    valores = [g['valor_atual'] for g in grupos_tipo.values()]
    
    ax1.pie(valores, labels=tipos, autopct='%1.1f%%', startangle=90)
    ax1.set_title('Distribuição por Tipo de Ativo')
    
    # Gráfico 2: Barras - Performance por Corretora
    grupos_corretora = MetricasInvestimentos.agrupar_por_corretora(todos)
    corretoras = list(grupos_corretora.keys())
    rentabilidades = [g['rentabilidade_percent'] for g in grupos_corretora.values()]
    
    cores = ['#27ae60' if r >= 0 else '#e74c3c' for r in rentabilidades]
    ax2.bar(corretoras, rentabilidades, color=cores)
    ax2.set_title('Rentabilidade por Corretora')
    ax2.set_ylabel('Rentabilidade (%)')
    ax2.axhline(0, color='black', linewidth=0.5)
    
    # Gráfico 3: Barras horizontais - Top 5 Ativos
    ativos_ordenados = sorted(todos, key=lambda x: x['valor_atual'], reverse=True)[:5]
    nomes = [a['ativo'] for a in ativos_ordenados]
    vals = [a['valor_atual'] for a in ativos_ordenados]
    
    ax3.barh(nomes, vals, color='#3498db')
    ax3.set_title('Top 5 Maiores Posições')
    ax3.set_xlabel('Valor Atual')
    
    # Gráfico 4: Texto - Métricas Resumidas
    ax4.axis('off')
    pl = MetricasInvestimentos.calcular_patrimonio_liquido(todos)
    
    texto = f"""
    RESUMO GERAL
    
    Patrimônio Líquido: {cotacao_service.formatar_valor(pl['valor_atual'], self.moeda_exibicao)}
    
    Total Investido: {cotacao_service.formatar_valor(pl['total_investido'], self.moeda_exibicao)}
    
    Rendimento: {cotacao_service.formatar_valor(pl['rendimento'], self.moeda_exibicao)}
    
    Rentabilidade: {pl['rentabilidade_percent']:.2f}%
    
    Ativos: {len(todos)}
    Corretoras: {len(self.corretoras)}
    """
    
    ax4.text(0.1, 0.5, texto, fontsize=12, verticalalignment='center',
            family='monospace', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    # Integrar com Tkinter
    canvas = FigureCanvasTkAgg(fig, dash)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    # Botão fechar
    ttk.Button(dash, text="Fechar", command=dash.destroy).pack(pady=10)
```

---

## 3️⃣ Projeção de Crescimento

### Template
```python
def abrir_projecao(self):
    """Abre janela de projeção de crescimento"""
    if not GRAFICOS_DISPONIVEIS:
        messagebox.showwarning("Atenção", 
            "Instale matplotlib para visualizar projeções:\n\npip install matplotlib numpy scipy")
        return
    
    # Janela de entrada
    dialog = tk.Toplevel(self.root)
    dialog.title("Projeção de Crescimento")
    dialog.geometry("400x300")
    dialog.transient(self.root)
    dialog.grab_set()
    
    frame = tk.Frame(dialog, padx=20, pady=20)
    frame.pack(fill=tk.BOTH, expand=True)
    
    # Campos
    tk.Label(frame, text="Valor Inicial (R$):").grid(row=0, column=0, sticky='w', pady=5)
    entry_inicial = tk.Entry(frame, width=20)
    entry_inicial.insert(0, "10000")
    entry_inicial.grid(row=0, column=1, pady=5)
    
    tk.Label(frame, text="Taxa Anual (%):").grid(row=1, column=0, sticky='w', pady=5)
    entry_taxa = tk.Entry(frame, width=20)
    entry_taxa.insert(0, "12")
    entry_taxa.grid(row=1, column=1, pady=5)
    
    tk.Label(frame, text="Prazo (meses):").grid(row=2, column=0, sticky='w', pady=5)
    entry_meses = tk.Entry(frame, width=20)
    entry_meses.insert(0, "60")
    entry_meses.grid(row=2, column=1, pady=5)
    
    tk.Label(frame, text="Aporte Mensal (R$):").grid(row=3, column=0, sticky='w', pady=5)
    entry_aporte = tk.Entry(frame, width=20)
    entry_aporte.insert(0, "500")
    entry_aporte.grid(row=3, column=1, pady=5)
    
    def gerar_projecao():
        try:
            valor = float(entry_inicial.get())
            taxa = float(entry_taxa.get())
            meses = int(entry_meses.get())
            aporte = float(entry_aporte.get())
        except:
            messagebox.showerror("Erro", "Valores inválidos!")
            return
        
        # Calcular projeção
        projecao = MetricasInvestimentos.projecao_aporte_mensal(valor, aporte, taxa, meses)
        
        # Criar gráfico
        janela_grafico = tk.Toplevel(self.root)
        janela_grafico.title("Projeção de Crescimento")
        janela_grafico.geometry("900x600")
        
        fig, ax = plt.subplots(figsize=(9, 6))
        
        meses_eixo = [p['mes'] for p in projecao]
        saldo = [p['saldo'] for p in projecao]
        aportado = [p['total_aportado'] for p in projecao]
        rendimento = [p['rendimento'] for p in projecao]
        
        ax.plot(meses_eixo, saldo, label='Saldo Total', linewidth=2, color='#27ae60')
        ax.plot(meses_eixo, aportado, label='Total Aportado', linewidth=2, 
               linestyle='--', color='#3498db')
        ax.fill_between(meses_eixo, aportado, saldo, alpha=0.3, color='#27ae60', 
                        label='Rendimento')
        
        ax.set_xlabel('Meses')
        ax.set_ylabel('Valor (R$)')
        ax.set_title(f'Projeção: R$ {valor:,.2f} + R$ {aporte:,.2f}/mês a {taxa}% aa')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Adicionar anotações
        saldo_final = saldo[-1]
        rend_final = rendimento[-1]
        ax.annotate(f'Final: R$ {saldo_final:,.2f}\nRendimento: R$ {rend_final:,.2f}',
                   xy=(meses, saldo_final), xytext=(meses*0.7, saldo_final*0.8),
                   bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8),
                   arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))
        
        canvas = FigureCanvasTkAgg(fig, janela_grafico)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        dialog.destroy()
    
    # Botões
    btn_frame = tk.Frame(frame)
    btn_frame.grid(row=4, column=0, columnspan=2, pady=20)
    
    ttk.Button(btn_frame, text="Gerar Projeção", command=gerar_projecao).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Cancelar", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
```

---

## 4️⃣ Importação de CSV/Excel

### Template
```python
def importar_dados(self):
    """Importa dados de CSV/Excel"""
    arquivo = filedialog.askopenfilename(
        title="Selecione arquivo",
        filetypes=[
            ("CSV files", "*.csv"),
            ("Excel files", "*.xlsx *.xls"),
            ("Todos", "*.*")
        ]
    )
    
    if not arquivo:
        return
    
    try:
        # Detectar formato e ler
        if arquivo.endswith('.csv'):
            import pandas as pd
            df = pd.read_csv(arquivo)
        else:
            import pandas as pd
            df = pd.read_excel(arquivo)
        
        # Mapear colunas (ajuste conforme seu CSV)
        # Exemplo esperado: Ativo, Tipo, Quantidade, PrecoMedio, ValorAtual, Moeda, Data
        
        if not self.corretora_selecionada:
            messagebox.showwarning("Atenção", "Selecione uma corretora primeiro!")
            return
        
        importados = 0
        for _, row in df.iterrows():
            investimento = {
                'ativo': str(row.get('Ativo', '')),
                'tipo': str(row.get('Tipo', 'Outros')),
                'quantidade': float(row.get('Quantidade', 0)),
                'preco_medio': float(row.get('PrecoMedio', 0)),
                'valor_investido': float(row.get('Quantidade', 0)) * float(row.get('PrecoMedio', 0)),
                'valor_atual': float(row.get('ValorAtual', 0)),
                'moeda': str(row.get('Moeda', 'BRL')),
                'data_aplicacao': str(row.get('Data', datetime.now().strftime('%Y-%m-%d'))),
                'observacoes': str(row.get('Observacoes', ''))
            }
            
            self.corretoras[self.corretora_selecionada].append(investimento)
            importados += 1
        
        self.salvar_dados()
        self.atualizar_tela()
        
        messagebox.showinfo("Sucesso", f"{importados} investimentos importados!")
        
    except Exception as e:
        messagebox.showerror("Erro", f"Erro ao importar: {e}")
```

---

## 5️⃣ Dicas Gerais

### Validação de Entrada
```python
def validar_float(valor_str):
    """Valida e converte string para float"""
    try:
        return float(valor_str.replace(',', '.'))
    except:
        return None
```

### Formatação de Datas
```python
from datetime import datetime

def formatar_data(data_str):
    """Converte string para formato YYYY-MM-DD"""
    try:
        # Aceita DD/MM/YYYY ou YYYY-MM-DD
        if '/' in data_str:
            dt = datetime.strptime(data_str, '%d/%m/%Y')
        else:
            dt = datetime.strptime(data_str, '%Y-%m-%d')
        return dt.strftime('%Y-%m-%d')
    except:
        return datetime.now().strftime('%Y-%m-%d')
```

### Menu de Contexto
```python
def mostrar_menu_contexto(self, event):
    """Mostra menu de contexto na tabela"""
    # Selecionar item clicado
    item = self.tree.identify_row(event.y)
    if item:
        self.tree.selection_set(item)
        
        # Criar menu
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Editar", command=self.editar_investimento)
        menu.add_command(label="Remover", command=self.remover_investimento)
        menu.add_separator()
        menu.add_command(label="Copiar Ativo", command=lambda: self._copiar_ativo())
        
        # Mostrar
        menu.post(event.x_root, event.y_root)

def _copiar_ativo(self):
    """Copia nome do ativo para clipboard"""
    selection = self.tree.selection()
    if selection:
        item = self.tree.item(selection[0])
        ativo = item['values'][0]
        self.root.clipboard_clear()
        self.root.clipboard_append(ativo)
        self.status_bar.config(text=f"✓ Copiado: {ativo}")
```

---

## 🎯 Ordem Recomendada de Implementação

1. ✅ **CRUD básico** (novo, editar, remover) - Essencial
2. ✅ **Menu de contexto** - Melhora UX
3. ✅ **Dashboard simples** - Valor agregado
4. ✅ **Projeção básica** - Funcionalidade chave
5. ⚠️ **Importação CSV** - Nice to have
6. ⚠️ **Calculadoras** - Extras
7. ⚠️ **Análises avançadas** - Polimento

---

**Boa implementação! 🚀**
