import os
import sqlite3
import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

DB_PATH = "db/nifty100.db"
OUTPUT_DIR = "reports/sector"

def generate_sector_pdf(sector_name: str, sector_df: pd.DataFrame):
    """Generates a summary PDF report for a given sector group."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    clean_name = sector_name.replace(" ", "_").replace("&", "and")
    pdf_path = os.path.join(OUTPUT_DIR, f"{clean_name}_report.pdf")

    doc = SimpleDocTemplate(pdf_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=16, textColor=colors.HexColor('#0b57d0'))
    body_style = ParagraphStyle('BodyStyle', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=12)

    story = []
    story.append(Paragraph(f"<b>SECTOR ANALYSIS REPORT: {sector_name.upper()}</b>", title_style))
    story.append(Spacer(1, 10))

    # Sector Summary Table
    table_data = [
        [Paragraph("<b>Company</b>", body_style), Paragraph("<b>ROE (%)</b>", body_style), Paragraph("<b>ROCE (%)</b>", body_style), Paragraph("<b>D/E</b>", body_style)]
    ]

    for _, row in sector_df.iterrows():
        table_data.append([
            str(row.get("company_id", "N/A")),
            f"{float(row.get('return_on_equity_pct', 0)):.1f}%",
            f"{float(row.get('return_on_capital_employed_pct', 0)):.1f}%",
            f"{float(row.get('debt_to_equity', 0)):.2f}"
        ])

    table = Table(table_data, colWidths=[150, 110, 110, 110])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0b57d0')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#dcdfe5')),
        ('PADDING', (0,0), (-1,-1), 6)
    ]))

    story.append(table)
    doc.build(story)

def generate_all_sector_reports():
    """Generates PDF reports for all 11 sectors."""
    print("📊 Executing Sector PDF Report Generator...")
    conn = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql_query("""
            SELECT fr.*, s.broad_sector 
            FROM financial_ratios fr
            LEFT JOIN sectors s ON fr.company_id = s.company_id
        """, conn)
    except Exception:
        df = pd.DataFrame()
    finally:
        conn.close()

    if df.empty:
        print("❌ No data available for sector reports.")
        return

    df["broad_sector"] = df["broad_sector"].fillna("Industrials")
    sectors = df["broad_sector"].unique()

    for sec in sectors:
        sec_df = df[df["broad_sector"] == sec].drop_duplicates("company_id")
        generate_sector_pdf(sec, sec_df)

    print(f"✅ Generated {len(sectors)} sector PDF reports in '{OUTPUT_DIR}/'.")

if __name__ == "__main__":
    generate_all_sector_reports()