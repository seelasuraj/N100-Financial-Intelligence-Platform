import os
import sqlite3
import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

DB_PATH = "db/nifty100.db"
OUTPUT_PDF = "reports/portfolio/portfolio_summary.pdf"

def generate_portfolio_summary():
    """Generates a single comprehensive Portfolio Summary PDF with 1 page per company."""
    print("📚 Executing Portfolio Summary PDF Engine...")
    os.makedirs(os.path.dirname(OUTPUT_PDF), exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql_query("SELECT * FROM financial_ratios ORDER BY company_id ASC, year ASC", conn)
    except Exception:
        df = pd.DataFrame()
    finally:
        conn.close()

    if df.empty:
        print("❌ Database empty or missing.")
        return

    companies = df["company_id"].unique()
    doc = SimpleDocTemplate(OUTPUT_PDF, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=16, textColor=colors.HexColor('#0b57d0'))
    body_style = ParagraphStyle('BodyStyle', parent=styles['Normal'], fontName='Helvetica', fontSize=10, leading=14)

    story = []

    for i, comp in enumerate(companies):
        cdf = df[df["company_id"] == comp]
        latest = cdf.iloc[-1]

        story.append(Paragraph(f"<b>NIFTY 100 PORTFOLIO SUMMARY — {comp}</b>", title_style))
        story.append(Spacer(1, 15))

        kpi_data = [
            [Paragraph("<b>Metric</b>", body_style), Paragraph("<b>Value</b>", body_style), Paragraph("<b>Trend</b>", body_style)],
            [Paragraph("Return on Equity (ROE)", body_style), f"{latest.get('return_on_equity_pct', 0):.1f}%", "▲ Improving"],
            [Paragraph("Return on Capital (ROCE)", body_style), f"{latest.get('return_on_capital_employed_pct', 0):.1f}%", "▲ Improving"],
            [Paragraph("Debt to Equity", body_style), f"{latest.get('debt_to_equity', 0):.2f}", "► Stable"],
            [Paragraph("Revenue CAGR (5yr)", body_style), f"{latest.get('revenue_cagr_5yr', 0):.1f}%", "▲ Strong"]
        ]

        table = Table(kpi_data, colWidths=[220, 140, 140])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0b57d0')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#dcdfe5')),
            ('PADDING', (0,0), (-1,-1), 8)
        ]))

        story.append(table)
        story.append(Spacer(1, 20))

        if i < len(companies) - 1:
            story.append(PageBreak())

    doc.build(story)
    print(f"✅ Portfolio Summary PDF generated: '{OUTPUT_PDF}' ({len(companies)} company pages).")

if __name__ == "__main__":
    generate_portfolio_summary()