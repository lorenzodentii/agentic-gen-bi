"""
Chart Tools - Tool parametrici per generazione grafici.
Ogni tool rappresenta un tipo di grafico con parametri strutturati.
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import os
import time
from langchain.tools import tool
from app.tools.csv_tools import db_manager
from typing import Optional

# Directory per salvare i grafici
CHARTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'charts')
if not os.path.exists(CHARTS_DIR):
    os.makedirs(CHARTS_DIR)


# ═══════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def _save_chart(title: str) -> str:
    """Salva il grafico corrente e restituisce il tag HTML."""
    plt.title(title, fontsize=12, fontweight='bold')
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    
    timestamp = int(time.time())
    filename = f"chart_{timestamp}.png"
    filepath = os.path.join(CHARTS_DIR, filename)
    plt.savefig(filepath, dpi=100, bbox_inches='tight')
    plt.close()
    
    print(f"[CHART] ✅ Salvato: {filepath}")
    img_tag = f'<img src="/charts/{filename}?t={timestamp}" alt="{title}" class="chart-image" />'
    return f"Grafico generato correttamente. DEVI includere questo tag HTML nella tua risposta finale: {img_tag}"


def _build_query(table: str, label_column: str, value_column: str, 
                 aggregation: str = "SUM", where_clause: Optional[str] = None,
                 group_by: Optional[str] = None, order_by: Optional[str] = None,
                 order_direction: str = "DESC", limit: Optional[int] = None) -> str:
    """Costruisce una query SQL sicura dai parametri."""
    
    # Validazione tabella
    allowed_tables = ['historical_sales', 'logistics']
    if table not in allowed_tables:
        raise ValueError(f"Tabella '{table}' non consentita. Usa: {allowed_tables}")
    
    # Validazione aggregazione
    allowed_agg = ['SUM', 'AVG', 'COUNT', 'MAX', 'MIN', 'NONE']
    if aggregation.upper() not in allowed_agg:
        raise ValueError(f"Aggregazione '{aggregation}' non consentita. Usa: {allowed_agg}")
    
    # Costruisci SELECT
    if aggregation.upper() == 'NONE':
        select_clause = f"{label_column}, {value_column}"
    else:
        select_clause = f"{label_column}, {aggregation}({value_column}) as value"
    
    # Costruisci query
    query = f"SELECT {select_clause} FROM {table}"
    
    if where_clause:
        # Sanifica where_clause (rimuovi parole pericolose)
        forbidden = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', ';', '--']
        for word in forbidden:
            if word.upper() in where_clause.upper():
                raise ValueError(f"WHERE clause contiene termine non consentito: {word}")
        query += f" WHERE {where_clause}"
    
    # GROUP BY (default: label_column se c'è aggregazione)
    if aggregation.upper() != 'NONE':
        group_col = group_by if group_by else label_column
        query += f" GROUP BY {group_col}"
    
    # ORDER BY
    if order_by:
        query += f" ORDER BY {order_by} {order_direction}"
    elif aggregation.upper() != 'NONE':
        query += f" ORDER BY value {order_direction}"
    
    # LIMIT
    if limit:
        query += f" LIMIT {limit}"
    
    print(f"[CHART] 📝 Query generata: {query}")
    return query


def _execute_query(query: str) -> pd.DataFrame:
    """Esegue la query e restituisce un DataFrame."""
    conn = db_manager.get_connection()
    try:
        df = pd.read_sql_query(query, conn)
        print(f"[CHART] 📊 Risultato: {len(df)} righe, colonne: {list(df.columns)}")
        return df
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════
# TOOL PER TIPOLOGIA DI GRAFICO
# ═══════════════════════════════════════════════════════════════

@tool
def create_bar_chart(
    table: str,
    label_column: str,
    value_column: str,
    title: str,
    aggregation: str = "SUM",
    where_clause: Optional[str] = None,
    order_direction: str = "DESC",
    limit: Optional[int] = None,
    horizontal: bool = False,
    color_palette: str = "Blues_d"
) -> str:
    """
    Genera un grafico a BARRE (verticali o orizzontali).
    
    Args:
        table: Nome tabella ('historical_sales' o 'logistics')
        label_column: Colonna per le etichette (asse X/Y). Es: 'Region', 'Customer', 'Product', 'Category'
        value_column: Colonna numerica da aggregare. Es: 'Total_Amount', 'Quantity', 'Shipping_Cost'
        title: Titolo del grafico
        aggregation: Tipo aggregazione ('SUM', 'AVG', 'COUNT', 'MAX', 'MIN'). Default: 'SUM'
        where_clause: Filtro SQL opzionale. Es: "Year = 2024", "Region = 'Nord'", "Year = 2024 AND Region = 'Nord'"
        order_direction: 'DESC' (dal più alto, default) o 'ASC' (dal più basso)
        limit: Numero massimo di barre (es: 5 per top 5, 10 per top 10). Default: None (tutte)
        horizontal: Se True, barre orizzontali (meglio per nomi lunghi come clienti). Default: False
        color_palette: Palette colori seaborn ('Blues_d', 'Greens_d', 'Oranges_d', 'Reds_d'). Default: 'Blues_d'
    
    Returns:
        Tag HTML <img> del grafico generato
    
    Esempi d'uso:
        - Top 5 clienti 2024: table='historical_sales', label_column='Customer', value_column='Total_Amount', where_clause='Year = 2024', limit=5, horizontal=True
        - Fatturato per regione: table='historical_sales', label_column='Region', value_column='Total_Amount'
        - Prodotti più venduti: table='historical_sales', label_column='Product', value_column='Quantity', aggregation='SUM', limit=10
    """
    try:
        query = _build_query(table, label_column, value_column, aggregation, 
                            where_clause, order_direction=order_direction, limit=limit)
        df = _execute_query(query)
        
        if df.empty:
            return "⚠️ Nessun dato trovato con i criteri specificati."
        
        sns.set_theme(style="whitegrid")
        fig_width = 12 if horizontal else 10
        plt.figure(figsize=(fig_width, 6))
        
        x_col, y_col = df.columns[0], df.columns[1]
        
        if horizontal:
            sns.barplot(data=df, x=y_col, y=x_col, palette=color_palette, orient='h')
            plt.xlabel(value_column)
        else:
            sns.barplot(data=df, x=x_col, y=y_col, palette=color_palette)
            plt.ylabel(value_column)
        
        return _save_chart(title)
        
    except Exception as e:
        print(f"[CHART] ❌ Errore: {e}")
        return f"❌ Errore generazione grafico: {str(e)}"


@tool
def create_line_chart(
    table: str,
    label_column: str,
    value_column: str,
    title: str,
    aggregation: str = "SUM",
    where_clause: Optional[str] = None,
    order_direction: str = "ASC",
    show_markers: bool = True,
    fill_area: bool = False
) -> str:
    """
    Genera un grafico a LINEE (ideale per trend temporali).
    
    Args:
        table: Nome tabella ('historical_sales' o 'logistics')
        label_column: Colonna per asse X (tipicamente temporale). 
                      Per mesi usa: "strftime('%Y-%m', Date) as Mese"
                      Per trimestri usa: "CASE WHEN strftime('%m', Date) IN ('01','02','03') THEN 'Q1' WHEN strftime('%m', Date) IN ('04','05','06') THEN 'Q2' WHEN strftime('%m', Date) IN ('07','08','09') THEN 'Q3' ELSE 'Q4' END as Trimestre"
        value_column: Colonna numerica. Es: 'Total_Amount', 'Quantity'
        title: Titolo del grafico
        aggregation: Tipo aggregazione ('SUM', 'AVG', 'COUNT'). Default: 'SUM'
        where_clause: Filtro SQL opzionale. Es: "Year = 2024", "Year >= 2023"
        order_direction: 'ASC' (cronologico, default) o 'DESC'
        show_markers: Mostra punti sui dati. Default: True
        fill_area: Riempie l'area sotto la linea. Default: False
    
    Returns:
        Tag HTML <img> del grafico generato
    
    Esempi d'uso:
        - Trend mensile 2024: label_column="strftime('%Y-%m', Date) as Mese", value_column='Total_Amount', where_clause='Year = 2024'
        - Trend annuale: label_column='Year', value_column='Total_Amount'
    """
    try:
        # Per line chart, il group_by è la label senza alias
        group_by = label_column.split(' as ')[0].split(' AS ')[0] if ' as ' in label_column.lower() else label_column
        
        query = _build_query(table, label_column, value_column, aggregation, 
                            where_clause, group_by=group_by, 
                            order_by=group_by, order_direction=order_direction)
        df = _execute_query(query)
        
        if df.empty:
            return "⚠️ Nessun dato trovato con i criteri specificati."
        
        sns.set_theme(style="whitegrid")
        plt.figure(figsize=(12, 6))
        
        x_col, y_col = df.columns[0], df.columns[1]
        
        marker = 'o' if show_markers else None
        sns.lineplot(data=df, x=x_col, y=y_col, marker=marker, linewidth=2, color='#2980b9')
        
        if fill_area:
            plt.fill_between(range(len(df)), df[y_col], alpha=0.3, color='#3498db')
        
        plt.ylabel(value_column)
        return _save_chart(title)
        
    except Exception as e:
        print(f"[CHART] ❌ Errore: {e}")
        return f"❌ Errore generazione grafico: {str(e)}"


@tool
def create_pie_chart(
    table: str,
    label_column: str,
    value_column: str,
    title: str,
    aggregation: str = "SUM",
    where_clause: Optional[str] = None,
    limit: Optional[int] = None,
    show_percentages: bool = True
) -> str:
    """
    Genera un grafico a TORTA (distribuzione percentuale).
    
    Args:
        table: Nome tabella ('historical_sales' o 'logistics')
        label_column: Colonna per le etichette. Es: 'Category', 'Region', 'Shipping_Status', 'Carrier'
        value_column: Colonna numerica. Es: 'Total_Amount', 'Quantity', 'Shipping_Cost'
        title: Titolo del grafico
        aggregation: Tipo aggregazione ('SUM', 'COUNT'). Default: 'SUM'
        where_clause: Filtro SQL opzionale
        limit: Numero max di fette. Default: None (tutte)
        show_percentages: Mostra % su ogni fetta. Default: True
    
    Returns:
        Tag HTML <img> del grafico generato
    
    Esempi d'uso:
        - Distribuzione per categoria: table='historical_sales', label_column='Category', value_column='Total_Amount'
        - Ordini per stato spedizione: table='logistics', label_column='Shipping_Status', value_column='Order_ID', aggregation='COUNT'
        - Fatturato per regione: table='historical_sales', label_column='Region', value_column='Total_Amount'
    """
    try:
        query = _build_query(table, label_column, value_column, aggregation, 
                            where_clause, order_direction="DESC", limit=limit)
        df = _execute_query(query)
        
        if df.empty:
            return "⚠️ Nessun dato trovato con i criteri specificati."
        
        plt.figure(figsize=(10, 8))
        colors = sns.color_palette('Set2', len(df))
        
        x_col, y_col = df.columns[0], df.columns[1]
        autopct = '%1.1f%%' if show_percentages else None
        explode = [0.02] * len(df)
        
        plt.pie(df[y_col], labels=df[x_col], autopct=autopct, 
                colors=colors, startangle=90, explode=explode)
        
        return _save_chart(title)
        
    except Exception as e:
        print(f"[CHART] ❌ Errore: {e}")
        return f"❌ Errore generazione grafico: {str(e)}"


@tool
def create_scatter_chart(
    table: str,
    x_column: str,
    y_column: str,
    title: str,
    where_clause: Optional[str] = None,
    color_by: Optional[str] = None,
    size_by: Optional[str] = None
) -> str:
    """
    Genera un grafico a DISPERSIONE (scatter plot) per analizzare correlazioni.
    
    Args:
        table: Nome tabella ('historical_sales' o 'logistics')
        x_column: Colonna numerica per asse X. Es: 'Quantity'
        y_column: Colonna numerica per asse Y. Es: 'Total_Amount'
        title: Titolo del grafico
        where_clause: Filtro SQL opzionale
        color_by: Colonna categorica per colorare i punti. Es: 'Category', 'Region'
        size_by: Colonna numerica per dimensione punti. Es: 'Quantity'
    
    Returns:
        Tag HTML <img> del grafico generato
    
    Esempi d'uso:
        - Correlazione quantità/fatturato: x_column='Quantity', y_column='Total_Amount', color_by='Category'
    """
    try:
        columns = [x_column, y_column]
        if color_by:
            columns.append(color_by)
        if size_by and size_by not in columns:
            columns.append(size_by)
        
        # Sanifica where_clause
        if where_clause:
            forbidden = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', ';', '--']
            for word in forbidden:
                if word.upper() in where_clause.upper():
                    raise ValueError(f"WHERE clause contiene termine non consentito: {word}")
        
        select_clause = ", ".join(columns)
        query = f"SELECT {select_clause} FROM {table}"
        if where_clause:
            query += f" WHERE {where_clause}"
        
        print(f"[CHART] 📝 Query scatter: {query}")
        df = _execute_query(query)
        
        if df.empty:
            return "⚠️ Nessun dato trovato con i criteri specificati."
        
        sns.set_theme(style="whitegrid")
        plt.figure(figsize=(10, 8))
        
        hue = color_by if color_by else None
        size = size_by if size_by else None
        
        sns.scatterplot(data=df, x=x_column, y=y_column, hue=hue, size=size, 
                       palette='viridis', alpha=0.7)
        
        if hue:
            plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        
        return _save_chart(title)
        
    except Exception as e:
        print(f"[CHART] ❌ Errore: {e}")
        return f"❌ Errore generazione grafico: {str(e)}"


# ═══════════════════════════════════════════════════════════════
# TOOL UTILITY
# ═══════════════════════════════════════════════════════════════

@tool
def get_available_columns(table: str) -> str:
    """
    Restituisce le colonne disponibili per una tabella specifica.
    Usa questo tool PRIMA di creare un grafico se non sei sicuro delle colonne disponibili.
    
    Args:
        table: Nome tabella ('historical_sales' o 'logistics')
    
    Returns:
        Elenco colonne con descrizioni e suggerimenti d'uso
    """
    schemas = {
        'historical_sales': """
📊 TABELLA: historical_sales (Vendite Storiche)

COLONNE DISPONIBILI:
- Date (TEXT) - Data vendita, formato 'YYYY-MM-DD'
- Year (INTEGER) - Anno (2023, 2024, 2025)
- Customer (TEXT) - Nome cliente
- Product (TEXT) - Nome prodotto  
- Category (TEXT) - Categoria prodotto
- Quantity (INTEGER) - Quantità venduta
- Total_Amount (REAL) - Importo in Euro (€)
- Region (TEXT) - Area geografica (Nord, Sud, Centro, Est, Ovest)
- Sales_Rep (TEXT) - Nome commerciale

COLONNE PER ETICHETTE (label_column): Customer, Product, Category, Region, Sales_Rep, Year
COLONNE PER VALORI (value_column): Total_Amount, Quantity

ESEMPI WHERE CLAUSE:
- "Year = 2024"
- "Region = 'Nord'"
- "Year = 2024 AND Region = 'Nord'"
- "Category = 'Premium'"
- "strftime('%m', Date) IN ('01','02','03')" → filtra Q1 (Gennaio-Marzo)
- "strftime('%m', Date) IN ('04','05','06')" → filtra Q2 (Aprile-Giugno)
- "strftime('%m', Date) IN ('07','08','09')" → filtra Q3 (Luglio-Settembre)
- "strftime('%m', Date) IN ('10','11','12')" → filtra Q4 (Ottobre-Dicembre)
""",
        'logistics': """
📦 TABELLA: logistics (Spedizioni)

COLONNE DISPONIBILI:
- Order_ID (TEXT) - Identificativo ordine
- Account_Name (TEXT) - Nome cliente
- Order_Date (TEXT) - Data ordine, formato 'YYYY-MM-DD'
- Shipping_Status (TEXT) - Stato spedizione (Delivered, In Transit, Pending, Delayed, etc.)
- Warehouse_Location (TEXT) - Magazzino di partenza
- Carrier (TEXT) - Corriere
- Estimated_Delivery (TEXT) - Data consegna stimata
- Actual_Delivery_Date (TEXT) - Data consegna reale
- Shipping_Cost (REAL) - Costo spedizione in Euro (€)

COLONNE PER ETICHETTE (label_column): Account_Name, Shipping_Status, Warehouse_Location, Carrier
COLONNE PER VALORI (value_column): Shipping_Cost, Order_ID (con COUNT)

ESEMPI WHERE CLAUSE:
- "Shipping_Status = 'Delayed'"
- "Carrier = 'DHL'"
- "Shipping_Cost > 50"
"""
    }
    
    if table not in schemas:
        return f"❌ Tabella '{table}' non trovata. Tabelle disponibili: historical_sales, logistics"
    
    return schemas[table]

