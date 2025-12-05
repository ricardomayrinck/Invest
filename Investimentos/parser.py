import pytesseract
from PIL import Image
import re
import json
import os

# --- CONFIGURAÇÃO DO TESSERACT (MUDE PARA O SEU CAMINHO SE NECESSÁRIO) ---
# Se o Tesseract não estiver no PATH do seu sistema, você precisará definir o caminho manualmente.
# Exemplo para Windows:
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
# Exemplo para macOS/Linux (geralmente não é necessário se instalado via brew/apt):
# pytesseract.pytesseract.tesseract_cmd = '/usr/local/bin/tesseract' # ou onde seu tesseract esteja

# Verifique se o Tesseract está configurado (apenas para depuração)
try:
    print(f"Tesseract Path: {pytesseract.pytesseract.tesseract_cmd}")
    pytesseract.get_tesseract_version()
    print("Tesseract OK!")
except pytesseract.TesseractNotFoundError:
    print("ERRO: Tesseract não encontrado ou caminho incorreto. Por favor, ajuste 'pytesseract.pytesseract.tesseract_cmd'.")
    exit()
# --- FIM DA CONFIGURAÇÃO ---


def clean_number(text):
    """Limpa e converte string de número formatado (BR) para float."""
    if not isinstance(text, str):
        return text
    text = text.replace('US\$', '').replace('R$', '').replace('$', '').replace('%', '').strip()
    text = text.replace('.', '') # Remove separador de milhar (ponto)
    text = text.replace(',', '.') # Troca separador decimal (vírgula para ponto)
    try:
        return float(text)
    except ValueError:
        return text # Retorna como string se não conseguir converter


def detect_currency(text):
    """Detecta a moeda a partir do texto (US$, USS, USD -> USD; R$ -> BRL; EUR -> EUR)."""
    if not isinstance(text, str):
        return 'BRL'  # Default
    upper = text.upper()
    if any(tok in upper for tok in ['US$', 'USS', 'USD', 'US\\$']):
        return 'USD'
    elif any(tok in upper for tok in ['EUR', '€']):
        return 'EUR'
    elif any(tok in upper for tok in ['R$', 'BRL']):
        return 'BRL'
    return 'BRL'  # Default para Real brasileiro


def detect_currency_by_ticker(ticker):
    """Detecta moeda baseado no ticker - ativos brasileiros terminam com número."""
    if not ticker:
        return 'BRL'
    ticker = ticker.upper().strip()
    # Ativos brasileiros geralmente terminam com número (ITUB3, VALE3, PETR4)
    if ticker and ticker[-1].isdigit():
        return 'BRL'
    # Ativos sem número no final são geralmente americanos (LLY, MSFT, AAPL)
    # Exceções conhecidas de criptomoedas
    if ticker in ['BTC', 'ETH', 'BNB', 'ADA', 'XRP', 'SOL', 'DOGE']:
        return 'BRL'  # Cripto geralmente cotada em BRL nas corretoras brasileiras
    return 'USD'


def clean_number_with_currency(text):
    """Limpa número e retorna tupla (valor, moeda)."""
    moeda = detect_currency(text)
    valor = clean_number(text)
    return valor, moeda


def parse_overview_screen(text):
    """
    Parses the first screenshot (portfolio overview).
    Extracts total invested and individual assets like LFT and ITUB3.
    """
    data = {}
    
    # Total Investido
    match_total = re.search(r'Total Investido \. \d+ ativos encontrados\s*R$ ([\d,\.]+)', text)
    if match_total:
        data['total_investido'] = clean_number(match_total.group(1))

    ativos_encontrados = []

    # Regex para LFT 2028 e ITUB3
    # Padrão: (TICKER_OU_NOME_LONGO) (Tipo) R$ VALOR_ATUAL (SINAL) PORCENTAGEM
    # É um pouco mais complexo devido à variação
    # Vamos buscar por linhas que contêm "R$" seguido de um número e um percentual
    # e tentar associar ao nome/ticker acima.

    lines = text.split('\n')
    current_asset_name = None
    current_asset_type = None

    for i, line in enumerate(lines):
        line = line.strip()

        # Try to find LFT or ITUB3
        match_lft = re.search(r'(LFT \d{4})\s*(Tesouro Direto)', line, re.IGNORECASE)
        match_itub = re.search(r'(ITUB3)\s*(Ações)', line, re.IGNORECASE)

        if match_lft:
            current_asset_name = match_lft.group(1)
            current_asset_type = match_lft.group(2)
        elif match_itub:
            current_asset_name = match_itub.group(1)
            current_asset_type = match_itub.group(2)

        # Check for value and percentage on the same or next few lines
        if current_asset_name:
            for j in range(i, min(i + 3, len(lines))): # Look a few lines ahead
                sub_line = lines[j].strip()
                match_value_perc = re.search(r'R$ ([\d,\.]+)\s*([\+-]\s*[\d,\.]+\s*%)', sub_line)
                if match_value_perc:
                    valor_atual = clean_number(match_value_perc.group(1))
                    rentabilidade_perc = clean_number(match_value_perc.group(2))
                    
                    ativos_encontrados.append({
                        'nome': current_asset_name,
                        'tipo': current_asset_type,
                        'valor_atual': valor_atual,
                        'rentabilidade_percentual': rentabilidade_perc,
                        'moeda': 'BRL'  # Overview geralmente mostra valores em BRL
                    })
                    current_asset_name = None # Reset for next asset
                    current_asset_type = None
                    break # Stop looking for this asset's details

    if ativos_encontrados:
        data['ativos_overview'] = ativos_encontrados

    return data


def parse_detail_screen(text):
    """
    Parses detailed screenshots (MSFT, TSM, LLY, LMT).
    Extracts multiple assets with their detailed metrics.
    """
    assets = []
    
    # Split text into potential asset blocks.
    # 'Comprar' or 'Vender' often marks the end of an asset block.
    # Or a new distinct ticker line.
    
    # Let's try to extract blocks by looking for tickers first.
    # Tickers are usually 2-5 uppercase letters.
    
    # Pre-process text to combine lines that might be split by OCR
    # For example, "Microsoft" on one line and "Corporation" on the next
    processed_lines = []
    temp_line = ""
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            if temp_line:
                processed_lines.append(temp_line)
                temp_line = ""
            processed_lines.append("") # Keep empty lines for spacing
        else:
            temp_line += " " + line if temp_line else line
    if temp_line:
        processed_lines.append(temp_line)

    full_text_processed = "\n".join(processed_lines)

    # Now, try to split by markers or new asset entries
    # The pattern is: Ticker, Company Name, then a series of Key: Value pairs.
    # A common pattern is:
    # TICKER
    # Company Name
    # Posição: US\$ X.XX
    # ...
    # Preço Atual: US\$ Y.YY
    # Comprar
    # Vender
    
    # Find all occurrences of tickers, then extract text between them.
    # Ticker pattern: ^[A-Z]{2,5}$ or ^[A-Z]{2,5}\s*$ followed by Company name
    
    # Simple strategy: iterate lines, identify ticker, then key-value pairs
    lines = full_text_processed.split('\n')
    current_asset = {}
    found_ticker = False
    
    # Regex for detailed fields (case-insensitive)
    # Suporta tanto US$ quanto R$ para detectar moeda
    field_patterns = {
        'posicao': r'Posição:\s*((US\$?|R\$|USS)\s*[\d,\.]+)',
        'rendimentos': r'Rendimentos \(\$\):\s*((US\$?|R\$|USS)\s*[\d,\.]+)',
        'rentabilidade_perc': r'Rentabilidade \(%\):\s*([\+-]?[\d,\.]+\s*%)',
        'quantidade': r'Quantidade:\s*([\d,\.]+\s*unid\.)',
        'preco_medio': r'Preço Médio:\s*((US\$?|R\$|USS)\s*[\d,\.]+)',
        'valor_aplicado': r'Valor Aplicado:\s*((US\$?|R\$|USS)\s*[\d,\.]+)',
        'preco_atual': r'Preço Atual:\s*((US\$?|R\$|USS)\s*[\d,\.]+)'
    }

    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue

        # Try to find a ticker, usually 2-5 uppercase letters on its own line
        # This is a heuristic and might need adjustment.
        match_ticker = re.match(r'^[A-Z]{2,5}$', line)

        if match_ticker and line != "MSFT" and line != "TSM": # Avoid re-matching if we already have one
            if found_ticker and 'ticker' in current_asset: # New ticker found, save previous asset
                assets.append(current_asset)
                current_asset = {}
                found_ticker = False
            
            current_asset['ticker'] = match_ticker.group(0)
            found_ticker = True
            
            # Try to get company name from the next line
            if i + 1 < len(lines):
                company_name_line = lines[i+1].strip()
                if not re.match(r'^(Posição|Rendimentos|\d+\s*unid\.|Comprar|Vender)', company_name_line, re.IGNORECASE):
                    current_asset['nome_empresa'] = company_name_line
            continue
        
        # If we have a ticker, start looking for its details
        if found_ticker:
            for key, pattern in field_patterns.items():
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    raw_value = match.group(1)
                    if key == 'rentabilidade_perc' or key == 'quantidade':
                        current_asset[key] = clean_number(raw_value)
                    else:
                        valor, moeda = clean_number_with_currency(raw_value)
                        current_asset[key] = valor
                        # Definir moeda do ativo baseado no primeiro campo com moeda detectada
                        if 'moeda' not in current_asset and moeda:
                            current_asset['moeda'] = moeda
                    
            # Detect end of block (e.g., 'Comprar' button)
            if re.search(r'Comprar', line, re.IGNORECASE) and 'ticker' in current_asset:
                # Se não detectou moeda pelos valores, usar heurística do ticker
                if 'moeda' not in current_asset:
                    current_asset['moeda'] = detect_currency_by_ticker(current_asset.get('ticker'))
                if current_asset.get('ticker') not in [a.get('ticker') for a in assets]: # Avoid duplicates if 'Comprar' appears multiple times
                    assets.append(current_asset)
                current_asset = {}
                found_ticker = False # Reset for next asset
                continue
    
    # Add the last asset if it was being processed
    if current_asset and 'ticker' in current_asset and current_asset.get('ticker') not in [a.get('ticker') for a in assets]:
        # Se não detectou moeda pelos valores, usar heurística do ticker
        if 'moeda' not in current_asset:
            current_asset['moeda'] = detect_currency_by_ticker(current_asset.get('ticker'))
        assets.append(current_asset)

    return assets


def parse_nem_screen(text):
    """
    Parses the Newmont Corp screen (screenshot 4).
    """
    data = {}
    lines = text.split('\n')

    # Look for the ticker and company name
    # NEM
    # Newmont Corp Com
    match_nem_ticker = re.search(r'^(NEM)$', text, re.MULTILINE)
    match_nem_company = re.search(r'Newmont Corp Com', text)

    if match_nem_ticker and match_nem_company:
        data['ticker'] = match_nem_ticker.group(1)
        data['nome_empresa'] = match_nem_company.group(0)
        
        # Detectar moeda - procurar por US$ ou R$
        if re.search(r'US\$|USS|USD', text, re.IGNORECASE):
            data['moeda'] = 'USD'
        elif re.search(r'R\$|BRL', text, re.IGNORECASE):
            data['moeda'] = 'BRL'
        else:
            data['moeda'] = 'USD'  # Default para NEM (ativo americano)
        
        # Look for the value and return on nearby lines
        # US\$ 173,09
        # US\$ 16,01
        match_value_return = re.search(r'(US\$|R\$|USS)\s*([\d,\.]+)\s*[\+-]?\s*(US\$|R\$|USS)?\s*([\d,\.]+)', text, re.DOTALL)
        if match_value_return:
            data['valor_total'] = clean_number(match_value_return.group(2))
            data['rendimento'] = clean_number(match_value_return.group(4))
    
    return [data] if data else []


def process_screenshot(image_path):
    """
    Performs OCR and attempts to parse the image based on its content.
    """
    try:
        img = Image.open(image_path)
        # Opcional: pré-processamento para melhorar o OCR (ex: redimensionar)
        # img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
        
        text = pytesseract.image_to_string(img, lang='por') # 'por' para português
        
        print(f"\n--- OCR RAW TEXT for {image_path} ---")
        print(text)
        print("--------------------------------------")

        # Heurísticas para identificar o tipo de tela
        if "Total Investido" in text and ("LFT" in text or "ITUB3" in text):
            print(f"Parsing {image_path} as Overview Screen...")
            return parse_overview_screen(text)
        elif "Detalhe do Produto" in text and ("Posição" in text and "Preço Atual" in text):
            print(f"Parsing {image_path} as Detail Screen...")
            return parse_detail_screen(text)
        elif "Newmont Corp Com" in text and "NEM" in text:
            print(f"Parsing {image_path} as NEM Screen...")
            return parse_nem_screen(text)
        else:
            print(f"Could not identify screen type for {image_path}.")
            return {}

    except FileNotFoundError:
        print(f"Error: Image file not found at {image_path}")
        return {}
    except Exception as e:
        print(f"An error occurred while processing {image_path}: {e}")
        return {}

# --- EXECUTAR O PARSER ---
if __name__ == "__main__":
    
    # Coloque seus prints aqui. Renomeie para um nome simples ou ajuste os caminhos
    image_files = [
        "screenshot1.jpeg",
        "screenshot2.jpeg",
        "screenshot3.jpeg",
        "screenshot4.jpeg"
    ]

    all_parsed_data = {}

    for img_file in image_files:
        if not os.path.exists(img_file):
            print(f"Cuidado: Arquivo '{img_file}' não encontrado. Pulando.")
            continue
        
        parsed_data = process_screenshot(img_file)
        if parsed_data:
            # Decide como você quer agregar os dados.
            # Aqui, vou tentar juntar ativos de telas diferentes.
            if 'total_investido' in parsed_data:
                all_parsed_data['overview'] = all_parsed_data.get('overview', {})
                all_parsed_data['overview'].update(parsed_data)
            elif isinstance(parsed_data, list): # Detalhes de ativos
                all_parsed_data['ativos_detalhados'] = all_parsed_data.get('ativos_detalhados', [])
                for asset in parsed_data:
                    # Evitar duplicatas se um ativo aparecer em múltiplos detalhes
                    if asset.get('ticker') and asset['ticker'] not in [a.get('ticker') for a in all_parsed_data['ativos_detalhados']]:
                        all_parsed_data['ativos_detalhados'].append(asset)
                    elif asset.get('nome') and asset.get('nome') not in [a.get('nome') for a in all_parsed_data['ativos_detalhados']]:
                         all_parsed_data['ativos_detalhados'].append(asset)
            else:
                print(f"Dados do tipo inesperado para {img_file}: {parsed_data}")

    print("\n\n--- DADOS FINAIS PARSEADOS ---")
    print(json.dumps(all_parsed_data, indent=2, ensure_ascii=False))
