"""Generate genuine Excel workbooks, with spreadsheet-formula injection protection."""
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


def safe(value):
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + value
    return value


def sheet(wb, title, headers, rows):
    ws = wb.create_sheet(title)
    ws.append(headers)
    for row in rows:
        ws.append([safe(value) for value in row])
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='234E70')
        cell.alignment = Alignment(vertical='center', wrap_text=True)
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    for col in ws.columns:
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(65, max(14, max(len(str(c.value or '')) for c in col)+2))
    return ws


def make_report(rows, advice, attendance, marks):
    wb = Workbook()
    wb.remove(wb.active)
    ws = sheet(wb, 'Summary', ['Roll','Name','Course','Semester','Days recorded','Days present','Attendance %','Marks obtained','Maximum marks','Score %','Grade','Result','Support suggested','ML pattern','Recommendations'],
          [[r['roll'],r['name'],r['course'],r['semester'],r['total'],r['present'],r['attendance'],r['obtained'],r['maximum'],r['score'],r['grade'],r['result'], 'Yes' if advice[r['id']]['needs_support'] else 'No',advice[r['id']]['anomaly'],' '.join(advice[r['id']]['messages'])] for r in rows])
    for row in ws.iter_rows(min_row=2):
        for idx in (6,9):
            row[idx].number_format = '0.00'
    sheet(wb, 'Attendance', ['Roll','Date','Status'], attendance)
    sheet(wb, 'Marks', ['Roll','Subject','Exam','Obtained','Maximum'], marks)
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf
