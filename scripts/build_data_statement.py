"""Render the synthetic data declaration as a one-page submission PDF."""
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
pdfmetrics.registerFont(TTFont('DataSans', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DataBold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
pdfmetrics.registerFontFamily('DataSans',normal='DataSans',bold='DataBold')
ink=colors.HexColor('#17343d');teal=colors.HexColor('#007e78')
body=ParagraphStyle('body',fontName='DataSans',fontSize=9.5,leading=14,textColor=ink,spaceAfter=10)
heading=ParagraphStyle('head',parent=body,fontName='DataBold',fontSize=12,leading=16,textColor=teal,spaceBefore=8)
title=ParagraphStyle('title',parent=heading,fontSize=25,leading=29,spaceAfter=14)
story=[]
def add(t,style=body):story.append(Paragraph(t,style))
add('Data source declaration',title)
add('PHARMA GUARDIAN | BELMO | Pharmacy &amp; Medicine<br/>RoboCraft 2.0.0 Phase 2 | Release 2.0.0 | 15 December 2026')
add('01 / Fully synthetic operational data',heading)
add('All medicine labels, branches, batches and daily demand observations are generated for this prototype. No real patients, customers, staff records, prescriptions, pharmacy inventories or identifiable health information are used. The fictional reviewer alias is demo-pharmacist. No private third-party dataset is included.')
data=[['Dataset','Scale'],['Branches / catalog','2 branches / 200 SKUs'],['Inventory','800 synthetic batches'],['Demand history','72,000 rows: 200 SKUs x 2 branches x 180 days'],['Operational evidence','Runtime proposals, decisions, orders, audit and inbox records']]
t=Table([[Paragraph(v,body) for v in row] for row in data],colWidths=[147,358]);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eef5f2')),('GRID',(0,0),(-1,-1),0.4,colors.HexColor('#d7e4df')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),7)]));story.append(t)
add('02 / Reproducibility and lineage',heading)
add('Generator: guardian/seed.py; Python random.Random seed 20261202. Reference exports and measurements use simulation date 2026-12-02. Both seed and date are required for exact reproduction. A new installation otherwise uses its initial system date. Complete pristine CSV exports are in data/synthetic/. Operational databases are generated locally and are not shipped with credentials.')
add('Demand uses nonnegative rounded Gaussian quantities and a weekday effect. Three intentionally constructed fixture families cover shortage, expiry and branch imbalance. The agent computes outputs from live service queries; fixture conditions are not prewritten outcomes. Other SKUs vary with the seed.')
add('03 / Safe use and evidence boundaries',heading)
add('Synthetic flags and shelf-life/transit parameters are demonstration assumptions, not clinical classifications or standards. Imported CSV must also be synthetic; structural validation cannot establish its provenance. The operator must not upload real personal data. The full export exceeds the per-request import limit; use the small generated import fixture when demonstrating import.')
add('Benchmark findings are limited to synthetic evaluation. No interview, field validation, real-world loss reduction, time saving, clinical benefit or financial return is asserted. This declaration describes the supplied data; it is not an independent audit or professional endorsement.')
def footer(c,d):
 c.setFont('DataSans',8);c.setFillColor(ink);c.drawString(45,25,'BELMO / PHARMA GUARDIAN / SYNTHETIC DATA');c.drawRightString(550,25,str(d.page))
out=ROOT/'data/DATA_SOURCE_STATEMENT.pdf'
SimpleDocTemplate(str(out),pagesize=(595.28,841.89),leftMargin=45,rightMargin=45,topMargin=38,bottomMargin=48,title='PHARMA GUARDIAN - Synthetic Data Declaration',author='BELMO').build(story,onFirstPage=footer,onLaterPages=footer)
print(out)
