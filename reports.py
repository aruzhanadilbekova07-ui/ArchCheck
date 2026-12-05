import io, os, html, re
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
import fitz

def excel(sheets):
    out=io.BytesIO()
    with pd.ExcelWriter(out,engine='openpyxl') as w:
        for name,df in sheets.items():
            df.to_excel(w,index=False,sheet_name=name)
            ws=w.sheets[name]; ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
            for cell in ws[1]: cell.fill=PatternFill('solid',fgColor='783E49'); cell.font=Font(color='FFFFFF',bold=True)
            for col in ws.columns:
                ws.column_dimensions[get_column_letter(col[0].column)].width=min(65,max(16,max(len(str(c.value or '')) for c in col)+3))
                for c in col[1:]:
                    c.alignment=Alignment(wrap_text=True,vertical='top')
                    if c.value=='Отклонение': c.fill=PatternFill('solid',fgColor='FBE4E4')
            for row in ws.iter_rows(min_row=2): ws.row_dimensions[row[0].row].height=48
    return out.getvalue()

def formatted(value):
    lines=[]
    for line in str(value).splitlines():
        line=html.escape(line)
        line=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',line)
        line=re.sub(r'^#{1,6}\s+(.*)',r'<b>\1</b>',line)
        line=re.sub(r'^\s*[-*]\s+', '• ',line)
        lines.append(line)
    return '<br/>'.join(lines)

def pdf(sheets):
    # MuPDF built-in Cyrillic-capable font; HTML layout wraps and paginates.
    story_html='<h1>ArchCheck Atelier 8.0 AI</h1><p>Предварительная учебная проверка. Не заключение экспертизы. Нормативная база требует официальной сверки.</p>'
    for name,df in sheets.items():
        story_html+='<h2>'+html.escape(name)+'</h2>'
        for _,r in df.iterrows():
            story_html+='<p>'+ '<br/>'.join('<b>'+html.escape(str(k))+'</b>: '+formatted(v) for k,v in r.items() if pd.notna(v))+'</p>'
    story=fitz.Story(html=story_html,user_css='body {font-family: sans-serif; font-size: 10pt; color:#34495D} h1,h2 {color:#783E49} p {margin-bottom:12pt}')
    out=io.BytesIO(); writer=fitz.DocumentWriter(out); more=True
    while more:
        dev=writer.begin_page(fitz.paper_rect('a4')); more,_=story.place(fitz.Rect(42,42,553,800)); story.draw(dev); writer.end_page()
    writer.close(); return out.getvalue()
