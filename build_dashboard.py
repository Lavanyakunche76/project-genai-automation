import json
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

doc_df = pd.read_csv('data/document_processing_results.csv')
with open('data/classification_metrics.json') as f:
    class_metrics = json.load(f)
with open('data/reconciliation_metrics.json') as f:
    recon_metrics = json.load(f)

wb = Workbook()
HEADER_FILL = PatternFill('solid', start_color='4A235A')
HEADER_FONT = Font(name='Arial', bold=True, color='FFFFFF', size=11)
TITLE_FONT = Font(name='Arial', bold=True, size=16, color='4A235A')

# ---------------- Sheet 1: Document Results ----------------
ws = wb.active
ws.title = 'Document Results'
cols = list(doc_df.columns)
ws.append(cols)
for c in range(1, len(cols) + 1):
    cell = ws.cell(row=1, column=c)
    cell.font = HEADER_FONT
    cell.fill = HEADER_FILL
for row in doc_df.itertuples(index=False):
    ws.append(list(row))
for c in range(1, len(cols) + 1):
    ws.column_dimensions[get_column_letter(c)].width = 18
ws.column_dimensions['B'].width = 50
ws.freeze_panes = 'A2'
n_rows = len(doc_df) + 1
tab = Table(displayName="DocResults", ref=f"A1:{get_column_letter(len(cols))}{n_rows}")
tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium10", showRowStripes=True)
ws.add_table(tab)

# ---------------- Sheet 2: Classification Accuracy ----------------
ws_c = wb.create_sheet('Classification Accuracy')
ws_c.append(['Category', 'Accuracy'])
for c in range(1, 3):
    ws_c.cell(row=1, column=c).font = HEADER_FONT
    ws_c.cell(row=1, column=c).fill = HEADER_FILL
for i, (cat, acc) in enumerate(class_metrics['per_category_accuracy'].items(), start=2):
    ws_c.cell(row=i, column=1, value=cat)
    ws_c.cell(row=i, column=2, value=acc)
    ws_c.cell(row=i, column=2).number_format = '0.0%'
cat_last = 1 + len(class_metrics['per_category_accuracy'])
for c in range(1, 3):
    ws_c.column_dimensions[get_column_letter(c)].width = 22

# ---------------- Sheet 3: Reconciliation Summary ----------------
ws_r = wb.create_sheet('Reconciliation Summary')
labels = ['Fully Matched', 'Amount Mismatches', 'No Bank Match', 'Unrecorded Bank Txns']
keys = ['fully_matched', 'amount_mismatches', 'no_bank_match', 'unrecorded_bank_txns']
ws_r.append(['Category', 'Count'])
for c in range(1, 3):
    ws_r.cell(row=1, column=c).font = HEADER_FONT
    ws_r.cell(row=1, column=c).fill = HEADER_FILL
for i, (label, key) in enumerate(zip(labels, keys), start=2):
    ws_r.cell(row=i, column=1, value=label)
    ws_r.cell(row=i, column=2, value=recon_metrics[key])
recon_last = 1 + len(labels)
for c in range(1, 3):
    ws_r.column_dimensions[get_column_letter(c)].width = 22

# ---------------- Sheet 4: Dashboard ----------------
ws_dash = wb.create_sheet('Dashboard')
ws_dash.sheet_view.showGridLines = False
ws_dash['B2'] = 'GenAI-Assisted Financial Document Processing Dashboard'
ws_dash['B2'].font = TITLE_FONT
ws_dash['B3'] = 'Prepared by Lavanya Kunche | Data Analyst Portfolio Project'
ws_dash['B3'].font = Font(name='Arial', italic=True, size=10, color='808080')
ws_dash['B4'] = f"LLM Mode: {class_metrics['mode']}  |  Documents processed: {class_metrics['total_documents']}"
ws_dash['B4'].font = Font(italic=True, size=10, color='555555')

kpis = [
    ('Classification Accuracy', class_metrics['overall_accuracy'], '0.0%'),
    ('Reconciliation Match Rate', recon_metrics['match_rate_pct'] / 100, '0.0%'),
    ('GL Entries Reviewed', recon_metrics['total_gl_entries'], '#,##0'),
    ('Unrecorded Bank Txns (audit priority)', recon_metrics['unrecorded_bank_txns'], '#,##0'),
]
for i, (label, value, fmt) in enumerate(kpis):
    col = 2 + i * 2
    letter = get_column_letter(col)
    ws_dash.merge_cells(f'{letter}6:{get_column_letter(col+1)}6')
    c1 = ws_dash[f'{letter}6']
    c1.value = label
    c1.font = Font(name='Arial', size=10, color='FFFFFF', bold=True)
    c1.fill = PatternFill('solid', start_color='6C3483')
    c1.alignment = Alignment(horizontal='center', wrap_text=True)
    ws_dash.merge_cells(f'{letter}7:{get_column_letter(col+1)}7')
    c2 = ws_dash[f'{letter}7']
    c2.value = value
    c2.number_format = fmt
    c2.font = Font(name='Arial', size=14, bold=True, color='4A235A')
    c2.alignment = Alignment(horizontal='center')
    c2.fill = PatternFill('solid', start_color='EBDEF0')

bar1 = BarChart()
bar1.title = 'LLM Classification Accuracy by Category'
data1 = Reference(ws_c, min_col=2, min_row=1, max_row=cat_last)
cats1 = Reference(ws_c, min_col=1, min_row=2, max_row=cat_last)
bar1.add_data(data1, titles_from_data=True)
bar1.set_categories(cats1)
bar1.height = 8
bar1.width = 16
ws_dash.add_chart(bar1, 'B10')

pie1 = PieChart()
pie1.title = 'GL-to-Bank Reconciliation Breakdown'
pdata = Reference(ws_r, min_col=2, min_row=1, max_row=recon_last)
pcats = Reference(ws_r, min_col=1, min_row=2, max_row=recon_last)
pie1.add_data(pdata, titles_from_data=True)
pie1.set_categories(pcats)
pie1.height = 8
pie1.width = 12
ws_dash.add_chart(pie1, 'L10')

ws_dash.column_dimensions['A'].width = 2
for c in range(2, 22):
    ws_dash.column_dimensions[get_column_letter(c)].width = 12

wb.save('dashboard/GenAI_Automation_Dashboard.xlsx')
print('saved')
