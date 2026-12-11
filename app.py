"""ArchCheck 9.0 — guided Streamlit interface. Local numerical rules + optional Gemini Vision."""
import hashlib
import html
import io
import json
import math
import re
import tempfile
from pathlib import Path

import fitz
import pandas as pd
import streamlit as st
from PIL import Image

from ai_engine import GeminiError, call, vision
from core import check, totals
from status_logic import split_results, status_message
from library import TYPES, TOPICS, load_documents, retrieve
from quality import FOOD, food_check, reconcile
from recognition import image_schedule, pdf_schedule, recognize
from reports import excel, pdf

ROOT = Path(__file__).parent
ALL_RULES = json.loads((ROOT / 'norms.json').read_text(encoding='utf-8'))
CATEGORIES = sorted({r['cat'] for r in ALL_RULES} | {
    'other', 'corridor', 'door', 'kitchen_living', 'bedroom', 'living',
    'kitchen', 'bathroom', 'hall', 'office', 'classroom', 'exhibition',
    'storage', 'stairs', 'lobby', 'kitchen_dining', 'apartment'})
LABELS = {'kitchen_living':'Кухня-гостиная', 'living':'Гостиная', 'bedroom':'Спальня / жилая',
          'kitchen':'Кухня', 'bathroom':'Санузел / ванная', 'corridor':'Коридор',
          'other':'Другое', 'kitchen_dining':'Кухня-столовая', 'door':'Дверь',
          'apartment':'Квартира', 'storage':'Кладовая', 'office':'Кабинет',
          'classroom':'Класс', 'exhibition':'Выставочный зал', 'stairs':'Лестница',
          'lobby':'Вестибюль', 'hall':'Холл'}
FIELDS=['name','floor','cat','area','width','height','evidence']
STEP_LABELS = ['Загрузка', 'Данные', 'Проверка', 'Отчёт']

st.set_page_config(page_title='ArchCheck — проверка чертежей',page_icon='🏛️',layout='wide',initial_sidebar_state='collapsed')
st.markdown("""<style>
:root {--ac-cream:#F5F0E8;--ac-paper:#FFFDF9;--ac-wine:#783E49;--ac-ink:#34495D;--ac-muted:#748A9E;--ac-line:#E6D9CF}
.stApp{background:linear-gradient(140deg,#F5F0E8 0%,#F9F5F0 55%,#F0E8E2 100%);color:var(--ac-ink)}
[data-testid="stHeader"]{background:rgba(245,240,232,.95);border-bottom:1px solid var(--ac-line)}
[data-testid="stSidebar"]{background:#29313F;color:white}
[data-testid="stSidebar"] *{color:#F8F4EE!important}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"]{color:#F8F4EE!important}
[data-testid="stSidebar"] [data-testid="stSelectbox"] *{color:#29313F!important}
[data-testid="stSidebar"] [data-testid="stNumberInput"] *{color:#29313F!important}
[data-testid="stSidebar"] [data-testid="stTextInput"] *{color:#29313F!important}
.block-container{max-width:1380px;padding-top:2.4rem;padding-bottom:4rem}
h1,h2,h3{color:#34495D;letter-spacing:-.035em}h1{font-family:Georgia,serif!important;font-size:clamp(30px,3.9vw,51px)!important;line-height:1.08!important}h2{font-family:Georgia,serif!important}
[data-testid="stVerticalBlockBorderWrapper"]>div{border-color:#E6D9CF!important;border-radius:17px!important;background:rgba(255,253,249,.90)!important}
[data-testid="stFileUploader"]{border-radius:16px!important;background:#FFFDF9;border:1px dashed #A3AEB6;padding:12px}
.stButton button[kind="primary"],.stDownloadButton button[kind="primary"]{background:#783E49!important;color:white!important;border:0!important}
.stButton button,.stDownloadButton button{min-height:46px;border-radius:11px!important;font-weight:600;border-color:#DCCBC3;color:#34495D}
.stButton button:hover,.stDownloadButton button:hover{border-color:#783E49!important;color:#783E49!important}
.stButton button[kind="primary"]:hover{color:white!important;background:#65333C!important}
.stTextInput input,.stTextArea textarea,.stSelectbox>div>div{border-radius:10px!important}
.ac-top{display:flex;align-items:center;justify-content:space-between;gap:14px;margin:0 0 24px;padding-bottom:18px;border-bottom:1px solid #DDD0C8}
.ac-logo{display:flex;align-items:center;gap:12px;color:#34495D;font-weight:750;font-size:25px;font-family:Georgia,serif}.ac-logo strong{width:40px;height:40px;background:#783E49;border-radius:11px;display:inline-flex;align-items:center;justify-content:center;color:#fff;font-size:21px}
.ac-tag{font-size:12px;font-weight:700;letter-spacing:.12em;color:#906D77}.ac-version{font-size:12px;color:#748A9E}
.ac-hero{display:grid;grid-template-columns:1.5fr .65fr;gap:20px;align-items:center;background:#FFFDF9;border:1px solid #E6D9CF;border-radius:22px;padding:34px 42px;margin:8px 0 24px;overflow:hidden;box-shadow:0 10px 35px rgba(52,73,93,.04)}
.ac-hero p{color:#6F7C87;font-size:17px;line-height:1.6;max-width:650px;margin:14px 0 0}.ac-hero h1{margin:10px 0}.ac-hero-art{font-size:115px;text-align:center;opacity:.8;line-height:1.2;background:repeating-linear-gradient(0deg,transparent,transparent 20px,#E6D9CF 21px),repeating-linear-gradient(90deg,transparent,transparent 20px,#E6D9CF 21px);border-radius:13px;color:#783E49}
.ac-steps{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:4px 0 23px}
.ac-step{background:#FFFDF9;border:1px solid #E6D9CF;border-radius:14px;padding:15px 19px;color:#748A9E;font-size:14px;font-weight:650}
.ac-step b{font-size:13px;color:#783E49;margin-right:12px}.ac-step.active{background:#783E49;border-color:#783E49;color:#fff}.ac-step.active b{color:#F7DFD5}.ac-step.done{border-color:#B1CBB7;background:#F1F6F1}
.ac-section-title{display:flex;align-items:center;gap:10px;margin:2px 0 12px}.ac-section-title h2{margin:0;font-size:29px}.ac-subtitle{font-size:15px;color:#748A9E;margin:0 0 22px}
.ac-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:18px 0 21px}
.ac-stat{background:#FFFDF9;border:1px solid #E6D9CF;border-radius:16px;padding:18px}.ac-stat small{color:#748A9E;font-size:13px}.ac-stat strong{font-family:Georgia,serif;display:block;font-size:33px;color:#34495D;margin:8px 0 2px}
.ac-stat.pass{background:#EAF5EB;border-color:#C7E2CC}.ac-stat.pass strong{color:#226E3A}.ac-stat.fail{background:#FCEAEA;border-color:#EAC4C4}.ac-stat.fail strong{color:#B23D44}.ac-stat.unknown{background:#FFF4DA;border-color:#F2DEB0}.ac-stat.unknown strong{color:#8F6719}
.ac-result{padding:15px 18px;background:#FFFDF9;border:1px solid #E6D9CF;border-radius:14px;margin:8px 0}.ac-result.pass{border-left:5px solid #3B9656}.ac-result.fail{border-left:5px solid #C44D56}.ac-result.unknown{border-left:5px solid #D6A74C}.ac-result-head{font-weight:700;color:#34495D;font-size:16px}.ac-result-sub{color:#748A9E;font-size:13px;margin-top:3px}
.ac-footnote{padding:11px 14px;background:#ECE8E5;color:#5C6670;font-size:13px;border-radius:10px;margin-top:12px}
.ac-help{background:#F5EDE8;border-radius:13px;padding:14px 17px;color:#665A59;font-size:14px;border:1px solid #E7D9D1}
@media(max-width:800px){.block-container{padding:2rem .8rem 2.5rem}.ac-hero{grid-template-columns:1fr;padding:21px 20px}.ac-hero-art{display:none}.ac-steps{grid-template-columns:repeat(4,1fr);gap:5px}.ac-step{padding:10px 5px;text-align:center;font-size:11px}.ac-step b{display:block;margin:0}.ac-stats{grid-template-columns:repeat(2,1fr);gap:8px}.ac-stat{padding:13px}.ac-stat strong{font-size:26px}.ac-logo{font-size:20px}.ac-section-title h2{font-size:24px}}
</style>""",unsafe_allow_html=True)

if 'step' not in st.session_state: st.session_state.step=0
if 'revision' not in st.session_state: st.session_state.revision=0

def go(step):
    if step <= 1 and not st.session_state.get('file_bytes'): step=0
    if step >= 2 and not st.session_state.get('confirmed_rows'): step=1
    st.session_state.step=step
    st.rerun()

def card_metrics(items):
    html='<div class="ac-stats">'
    for label,value,kind in items:
        html+=f'<div class="ac-stat {kind}"><small>{label}</small><strong>{value}</strong></div>'
    st.markdown(html+'</div>',unsafe_allow_html=True)

def dataframe_for_rows(rows):
    data=[]
    for r in rows:
        data.append({k:r.get(k) for k in FIELDS})
    return pd.DataFrame(data,columns=FIELDS)

def records_from_df(df):
    out=[]
    for r in df.to_dict('records'):
        name=str(r.get('name') or '').strip()
        if not name: continue
        row={'name':name[:150], 'cat':r.get('cat') if r.get('cat') in CATEGORIES else 'other',
             'evidence':str(r.get('evidence') or '')[:300]}
        for field in ('area','width','height','floor'):
            try:
                v=float(r.get(field)); row[field]=v if math.isfinite(v) and v>0 else None
            except (TypeError,ValueError): row[field]=None
        out.append(row)
    return out

with st.sidebar:
    st.markdown('### ⚙️ Параметры проекта')
    object_type=st.selectbox('Назначение',TYPES,key='object_type')
    building_scope=st.selectbox('Объект',['Одна квартира','Общие зоны здания'],key='building_scope')
    building_class=st.selectbox('Класс жилья',['Неизвестно','I','II','III','IV','Малогабаритное'],key='building_class',help='Выберите класс по документации проекта. Без подтверждения класса часть требований нельзя оценить зелёным/красным.')
    room_count=st.number_input('Количество жилых комнат',min_value=0,max_value=20,value=0,key='room_count')
    st.divider()
    st.caption('ArchCheck — помощник для предварительной проверки, не заключение экспертизы.')
    with st.expander('📚 Библиотека нормативов'):
        st.caption('Нормативные пункты и редакции необходимо сверить с действующими официальными источниками.')
        display=pd.DataFrame(ALL_RULES,columns=['id','text','src','url','condition','kind'])
        q=st.text_input('Поиск в библиотеке')
        if q: display=display[display.astype(str).apply(lambda s:s.str.contains(q,case=False,regex=False)).any(axis=1)]
        st.dataframe(display,hide_index=True,use_container_width=True)
        st.caption('Для общественных объектов нужны применимые источники и подтверждённые параметры.')
    with st.expander('📄 Добавить нормативный PDF'):
        extra_pdf=st.file_uploader('Норматив для AI-подсказок',type=['pdf'],key='extra_pdf')
    st.divider()
    if st.button('Начать новый проект',use_container_width=True):
        for key in ('file_bytes','file_name','file_hash','page_number','rows','confirmed_rows','ai_notes','ai_answer','method','ai_consent','preview_png','page_text','schedule','declared_total'):
            st.session_state.pop(key,None)
        st.session_state.revision+=1;st.session_state.step=0;st.rerun()

st.markdown('<div class="ac-top"><div class="ac-logo"><strong>AC</strong> ArchCheck</div><div><span class="ac-tag">ARCHITECTURAL INTELLIGENCE</span> &nbsp; <span class="ac-version">ATELIER 9.1</span></div></div>',unsafe_allow_html=True)
current=st.session_state.step
st.markdown('<div class="ac-steps">'+''.join(f'<div class="ac-step {"active" if i==current else "done" if i<current else ""}"><b>0{i+1}</b>{label}</div>' for i,label in enumerate(STEP_LABELS))+'</div>',unsafe_allow_html=True)

rules=ALL_RULES if object_type in ('Квартира','Многоквартирный дом') else []
chunks=load_documents(ROOT/'normative_docs',object_type)
if extra_pdf and extra_pdf.size<=25*1024*1024:
    try:
        with fitz.open(stream=extra_pdf.getvalue(),filetype='pdf') as nd:
            for i,p in enumerate(nd):
                text=p.get_text()
                for j in range(0,len(text),1600):
                    chunks.append(('Пользовательский документ, редакция не проверена: '+extra_pdf.name,i+1,text[j:j+1900]))
    except Exception:
        st.sidebar.warning('PDF нормативов нельзя прочитать.')

# 0 — UPLOAD: page selector and preview remain available, no hidden file picker.
if current==0:
    st.markdown('<div class="ac-hero"><div><span class="ac-tag">ВАШ ПРОЕКТ · НАША ПРОВЕРКА</span><h1>Проверка чертежа<br><span style="color:#783E49">за четыре шага</span></h1><p>Загрузите план. ИИ извлечёт помещения, вы подтвердите данные, а ArchCheck покажет проверенные требования и подготовит отчёт.</p></div><div class="ac-hero-art" aria-hidden="true">⌂</div></div>',unsafe_allow_html=True)
    main,preview=st.columns([1.03,1],gap='large')
    with main:
        with st.container(border=True):
            st.subheader('📁 Загрузите чертёж')
            st.caption('PDF, PNG, JPG или DXF · до 25 МБ. DWG экспортируйте в PDF или DXF.')
            new_file=st.file_uploader('Выберите файл проекта',type=['pdf','png','jpg','jpeg','dxf'],label_visibility='collapsed',key='drawing_file')
            if new_file:
                raw=new_file.getvalue()
                if len(raw)>25*1024*1024: st.error('Файл больше 25 МБ.'); st.stop()
                h=hashlib.sha256(raw).hexdigest()
                if st.session_state.get('file_hash')!=h:
                    st.session_state.file_hash=h;st.session_state.file_bytes=raw;st.session_state.file_name=new_file.name
                    for k in ('rows','confirmed_rows','ai_notes','ai_answer','preview_png','page_number'):
                        st.session_state.pop(k,None)
                    st.session_state.revision+=1
            if st.session_state.get('file_bytes'):
                data=st.session_state.file_bytes; name=st.session_state.file_name; ext=name.rsplit('.',1)[-1].lower()
                try:
                    if ext=='pdf':
                        with fitz.open(stream=data,filetype='pdf') as document:
                            pages=len(document)
                            page=st.number_input('Страница PDF',1,pages,min(st.session_state.get('page_number',1),pages),key='pdf_page_input')
                            if st.session_state.get('page_number')!=page:
                                st.session_state.page_number=page
                                for k in ('rows','confirmed_rows','ai_notes','ai_answer'):st.session_state.pop(k,None)
                            p=document[page-1]; image=Image.open(io.BytesIO(p.get_pixmap(matrix=fitz.Matrix(1.65,1.65)).tobytes('png'))).convert('RGB')
                            hint=p.get_text(); schedule,total=pdf_schedule(p)
                    elif ext=='dxf':
                        import ezdxf
                        from ezdxf.addons.drawing import Frontend,RenderContext
                        from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
                        import matplotlib.pyplot as plt
                        with tempfile.TemporaryDirectory() as temp:
                            path=Path(temp)/'drawing.dxf';path.write_bytes(data);drawing=ezdxf.readfile(path)
                            model=drawing.modelspace();hint='\n'.join(str(e.dxf.text) if e.dxftype()=='TEXT' else e.plain_text() for e in model if e.dxftype() in ('TEXT','MTEXT'))[:20000]
                            fig=plt.figure(figsize=(14,10));ax=fig.add_axes([0,0,1,1]);Frontend(RenderContext(drawing),MatplotlibBackend(ax)).draw_layout(model,finalize=True)
                            stream=io.BytesIO();fig.savefig(stream,format='png',dpi=140);plt.close(fig);stream.seek(0);image=Image.open(stream).convert('RGB')
                        schedule=[];total=None
                    else:
                        image=Image.open(io.BytesIO(data)).convert('RGB');hint='';schedule=[];total=None
                    image.thumbnail((2800,2800));buf=io.BytesIO();image.save(buf,format='PNG')
                    st.session_state.preview_png=buf.getvalue();st.session_state.page_text=hint
                    st.session_state.schedule=schedule;st.session_state.declared_total=total
                    st.success(f'Загружено: {name}')
                except Exception as e:
                    st.error('Не удалось прочитать файл. Проверьте формат. '+str(e));st.stop()
            st.write('')
            st.markdown('<div class="ac-help"><b>Что дальше?</b> На следующем шаге Gemini распознает подписи помещений. Вы сможете исправить числа перед проверкой.</div>',unsafe_allow_html=True)
            if st.button('Продолжить →',type='primary',use_container_width=True,disabled=not st.session_state.get('preview_png')):go(1)
    with preview:
        with st.container(border=True):
            st.subheader('▧ Предпросмотр')
            if st.session_state.get('preview_png'):
                st.image(st.session_state.preview_png,use_container_width=True)
                st.caption('Загруженный лист · '+st.session_state.file_name)
            else:
                st.markdown('<div style="height:290px;display:flex;justify-content:center;align-items:center;color:#748A9E;font-size:15px;border:1px dashed #D8C7BC;border-radius:12px">Здесь появится ваш чертёж</div>',unsafe_allow_html=True)
    st.stop()

if not st.session_state.get('preview_png'):
    st.warning('Сначала загрузите чертёж.');go(0)
img=Image.open(io.BytesIO(st.session_state.preview_png)).convert('RGB')
try:api_key=str(st.secrets.get('GEMINI_API_KEY','')).strip()
except Exception:api_key=''

# 1 — EDIT: extraction and human-confirmed measurements.
if current==1:
    st.markdown('<div class="ac-section-title"><h2>Данные с чертежа</h2></div><p class="ac-subtitle">ИИ извлекает подписи. Перед проверкой убедитесь, что площади и размеры прочитаны верно.</p>',unsafe_allow_html=True)
    left,right=st.columns([1.25,.75],gap='large')
    with left:
        with st.container(border=True):
            st.subheader('✨ Распознать помещения')
            method=st.radio('Способ', ['Gemini AI','Локальный OCR'],horizontal=True,help='Gemini анализирует изображение с помощью ИИ. OCR распознаёт только текст.')
            if method=='Gemini AI':
                if not api_key:st.warning('Gemini API не настроен в Streamlit Secrets. Можно использовать OCR или ручной ввод.')
                consent=st.checkbox('Разрешаю отправить этот лист в Gemini (без конфиденциальных данных)',key='ai_consent')
            else:consent=False
            a,b=st.columns(2)
            run_ai=a.button('Распознать чертёж',type='primary',use_container_width=True)
            manual=b.button('Ввести вручную',use_container_width=True)
            if manual:
                st.session_state.rows=[{'name':'','cat':'other','floor':None,'area':None,'width':None,'height':None,'evidence':''}]
                st.session_state.method='Ручной ввод';st.session_state.revision+=1;st.session_state.pop('confirmed_rows',None);st.rerun()
            if run_ai:
                if method=='Gemini AI' and (not api_key or not consent):
                    st.error('Для Gemini нужны API-ключ и разрешение на отправку выбранного листа.')
                else:
                    try:
                        with st.spinner('Читаем чертёж и экспликацию…'):
                            if method=='Gemini AI':
                                records,notes,model=vision(api_key,img,st.session_state.get('page_text',''),CATEGORIES)
                                st.session_state.ai_notes=notes
                                schedule=st.session_state.get('schedule',[])
                                if schedule:records=reconcile(schedule,records)
                                else:
                                    try:other,_=image_schedule(img)
                                    except Exception:other=[]
                                    if other:records=reconcile(other,records)
                                method_name='Gemini AI · '+model
                            elif st.session_state.get('schedule'):
                                records=st.session_state.schedule;method_name='Текстовая экспликация PDF'
                            else:
                                records,method_name,_=recognize(img,st.session_state.get('page_text',''))
                            st.session_state.rows=records or []
                            st.session_state.method=method_name;st.session_state.revision+=1
                            st.session_state.pop('confirmed_rows',None)
                        if not records:st.warning('Не удалось надёжно выделить помещения. Добавьте их вручную.')
                        st.rerun()
                    except Exception as e:
                        st.error('Распознавание недоступно: '+(str(e) if isinstance(e,GeminiError) else type(e).__name__))
        if 'rows' in st.session_state:
            with st.container(border=True):
                st.subheader('📝 Проверьте помещения')
                st.caption('Можно изменить, добавить или удалить строки. Пустая ячейка — нет данных, а не ноль.')
                if st.session_state.get('method'):st.caption('Источник: '+st.session_state.method)
                edited=st.data_editor(dataframe_for_rows(st.session_state.rows),num_rows='dynamic',hide_index=True,use_container_width=True,key='editor_'+str(st.session_state.revision),column_order=['name','cat','area','width','height','floor','evidence'],column_config={
                    'name':st.column_config.TextColumn('Помещение',required=True,width='medium'),
                    'cat':st.column_config.SelectboxColumn('Категория',options=CATEGORIES,required=True,help='Проверьте назначение помещения'),
                    'area':st.column_config.NumberColumn('Площадь, м²',min_value=0,format='%.2f'),
                    'width':st.column_config.NumberColumn('Ширина, м',min_value=0,format='%.2f'),
                    'height':st.column_config.NumberColumn('Высота, м',min_value=0,format='%.2f'),
                    'floor':st.column_config.NumberColumn('Этаж',min_value=0,format='%.0f'),
                    'evidence':st.column_config.TextColumn('Основание',width='medium')})
                cleaned=records_from_df(edited)
                if st.button('✓ Данные сверены — проверить нормы',type='primary',use_container_width=True):
                    if not cleaned:st.error('Добавьте хотя бы одно помещение с названием.')
                    else:
                        st.session_state.confirmed_rows=cleaned
                        st.session_state.pop('ai_answer',None)
                        go(2)
        else:
            st.info('Нажмите «Распознать чертёж» либо «Ввести вручную».')
    with right:
        with st.container(border=True):
            st.subheader('Исходный план')
            st.image(img,use_container_width=True)
            st.caption('Сравнивайте значения в таблице с подписями на чертеже.')
        with st.expander('Как исправить ошибку ИИ?'):
            st.write('Нажмите на ячейку таблицы, исправьте число или категорию. Если число на плане отсутствует — оставьте поле пустым.')
        if st.button('← Назад к загрузке',use_container_width=True):go(0)
    st.stop()

rows=st.session_state.get('confirmed_rows',[])
results=check(rows,rules,room_count,building_scope,building_class)
# Restaurant area check is opt-in, with applicability explicitly confirmed.
if object_type=='Кафе / ресторан / столовая' and st.session_state.get('food_valid'):
    results.append(food_check(st.session_state.food_kind,st.session_state.food_seats,st.session_state.food_area,True))
parts=split_results(results)
scored=parts['scored']
references=parts['references']
passed=len(parts['passed'])
failed=len(parts['failed'])
unknown=len(parts['unknown'])
areas=totals(rows)

# 2 — RESULTS: real rule results only; no false overall success.
if current==2:
    st.markdown('<div class="ac-section-title"><h2>Результаты проверки</h2></div><p class="ac-subtitle">Зелёный — правило выполнено, красный — отклонение, жёлтый — требуется уточнение.</p>',unsafe_allow_html=True)
    card_metrics([('Проверено численно',passed+failed,''),('Соответствует',passed,'pass'),('Отклонений',failed,'fail'),('Нужны данные',unknown,'unknown')])
    if not rules and object_type!='Кафе / ресторан / столовая':
        st.warning('Для этого типа здания числовая база пока не подключена. Архитектурные выводы ИИ не являются нормативной проверкой.')
    if object_type=='Кафе / ресторан / столовая':
        with st.expander('Дополнительно: вместимость зала'):
            st.selectbox('Тип предприятия',list(FOOD),key='food_kind')
            st.number_input('Посадочных мест',0,10000,0,key='food_seats')
            st.number_input('Площадь зала, м²',min_value=0.0,value=None,key='food_area')
            st.checkbox('Подтверждаю применимость выбранного требования',key='food_valid')
    if building_class=='Неизвестно' and object_type in ('Квартира','Многоквартирный дом'):
        st.info('Чтобы определить зелёные и красные результаты, выберите подтверждённый класс жилья в параметрах проекта слева. Не угадывайте класс.')
    message=status_message(parts)
    if failed:st.error(message)
    elif passed:st.success(message+' Зелёный статус относится только к указанному правилу.')
    else:st.warning(message)
    if references:st.caption(f'Ещё {len(references)} справочных записей не входят в числовые результаты.')
    left,right=st.columns([.8,1.2],gap='large')
    with left:
        with st.container(border=True):
            st.subheader('▧ Ваш чертёж')
            st.image(img,use_container_width=True)
            st.caption(f'Сумма известных площадей: {areas["area"]:.2f} м² · без площади: {areas["missing"]}. Это не официальный итог объекта.')
            if st.button('Изменить данные',use_container_width=True):
                st.session_state.rows=rows
                st.session_state.revision+=1
                st.session_state.pop('confirmed_rows',None)
                go(1)
    with right:
        with st.container(border=True):
            st.subheader('Проверенные требования')
            if not scored:st.info('Подходящие числовые правила отсутствуют. Уточните класс здания, категорию помещения или проверьте библиотеку.')
            for i,r in enumerate(scored):
                kind='pass' if r['status']=='Соответствует правилу базы' else 'fail' if r['status']=='Отклонение' else 'unknown'
                symbol={'pass':'✓','fail':'✕','unknown':'?'}[kind]
                room_title=html.escape(str(r.get("room") or "Без названия"))
                status_title=html.escape(str(r["status"]))
                rule_title=html.escape(str(r["rule"]))
                st.markdown(f'<div class="ac-result {kind}"><div class="ac-result-head">{symbol} &nbsp; {room_title} · {status_title}</div><div class="ac-result-sub">{rule_title}</div></div>',unsafe_allow_html=True)
                with st.expander('Факт, порог и источник',expanded=(kind=='fail' and i<4)):
                    st.write('Факт:',r.get('actual') if r.get('actual') is not None else 'Не указан')
                    st.write('Порог правила:',r.get('required') if r.get('required') is not None else 'Не указан')
                    st.caption(r.get('source','Источник не указан'))
                    if kind=='fail' and r.get('actual') is not None and r.get('required') is not None:
                        st.write('Разница до порога:',round(r['required']-r['actual'],2),'в единицах правила. Уточните применимость нормы.')
            if references:
                with st.expander(f'Справочные требования ({len(references)}) — без цветовой оценки'):
                    st.caption('Эти пункты требуют анализа применимости. Они не являются подтверждёнными нарушениями или соответствиями.')
                    for ref in references:
                        st.write(f"• {ref.get('room','—')}: {ref.get('rule','—')}")
                        st.caption(ref.get('source',''))
            st.markdown('<div class="ac-footnote">Проверка предварительная. Непроверенные требования и отсутствующие размеры не считаются соответствием.</div>',unsafe_allow_html=True)
    with st.container(border=True):
        st.subheader('✦ AI-помощник')
        st.caption('Задайте вопрос об архитектурном решении. ИИ отделяет свои предположения от числовой проверки.')
        if st.session_state.get('ai_notes'):
            with st.expander('Наблюдения после распознавания'):st.write(st.session_state.ai_notes)
        question=st.text_area('Вопрос по плану',value='Какие планировочные решения можно улучшить? Что ещё нужно измерить?',height=95)
        if st.button('Спросить Gemini',disabled=not bool(api_key),type='secondary'):
            if not st.session_state.get('ai_consent'):
                st.warning('Для отправки плана в Gemini вернитесь на шаг «Данные» и дайте согласие.')
            else:
                try:
                    with st.spinner('Готовим рекомендации…'):
                        docs=retrieve(chunks,object_type+' '+question)
                        prompt=('Ты архитектурный помощник. Это учебная предварительная оценка, не экспертиза. '
                                'Выводы только из пользовательских данных и приведённых источников. Не выдумывай размеры, '
                                'нормы, соответствия, нарушения или редакции документов. Не применяй нормы другого типа здания. '
                                'Дай кратко: 1) наблюдения 2) предложения 3) что уточнить. Отвечай по-русски. '
                                f'Тип здания: {object_type}. Данные: {str(rows)[:10000]}. Результаты числовой базы: {str(results)[:10000]}. '
                                f'Указатели источников: {str(docs)[:12000]}. Вопрос: {question[:2000]}')
                        answer,model=call(api_key,img,prompt)
                        st.session_state.ai_answer=answer
                except Exception as e:
                    st.error('Gemini сейчас не ответил: '+(str(e) if isinstance(e,GeminiError) else type(e).__name__))
        if st.session_state.get('ai_answer'):st.markdown(st.session_state.ai_answer)
    if st.button('К отчёту →',type='primary',use_container_width=True):go(3)
    st.stop()

# 3 — EXPORT, always derived from confirmed data and actual status results.
st.markdown('<div class="ac-section-title"><h2>Отчёт по проекту</h2></div><p class="ac-subtitle">Результаты, экспликация, замечания и источники — в одном документе.</p>',unsafe_allow_html=True)
card_metrics([('Проверено численно',passed+failed,''),('Соответствует',passed,'pass'),('Отклонений',failed,'fail'),('Нужны данные',unknown,'unknown')])
res=pd.DataFrame([{
    'Помещение':r.get('room',''),'Правило базы':r.get('rule',''),'Статус':r.get('status',''),
    'Факт':r.get('actual'),'Порог':r.get('required'),'Источник и пункт':r.get('source',''),
    'Рекомендация':('Уточнить применимость, исходные данные и проектное решение.' if r['status']!='Соответствует правилу базы' else 'Отклонение по этому правилу не выявлено.')
} for r in scored],columns=['Помещение','Правило базы','Статус','Факт','Порог','Источник и пункт','Рекомендация'])
exp=dataframe_for_rows(rows).rename(columns={'name':'Помещение','floor':'Этаж','cat':'Категория','area':'Площадь, м²','width':'Ширина, м','height':'Высота, м','evidence':'Подпись на плане'})
exp['Категория']=exp['Категория'].apply(lambda v:LABELS.get(v,v))
summary=pd.DataFrame([{
    'Объект':object_type,'Файл':st.session_state.get('file_name',''),'Страница PDF':st.session_state.get('page_number','—'),
    'Сумма известных площадей, м²':areas['area'],'Площадей нет':areas['missing'],'Соответствует':passed,
    'Отклонений':failed,'Уточнить':unknown,
    'Справочных записей':len(references), 'Ограничение':'Предварительная учебная проверка. Не строительная экспертиза. Редакцию и применимость требований необходимо подтвердить.'
}])
missing=res[~res['Статус'].isin(['Отклонение','Соответствует правилу базы'])]
sheets={'01 Сводка':summary,'02 Экспликация':exp,
        '03 Отклонения':res[res['Статус']=='Отклонение'],'04 Все проверки':res,
        '05 Рекомендации':res[['Помещение','Правило базы','Рекомендация']],
        '06 Непроверенные':missing}
if references:
    sheets['08 Справочные пункты']=pd.DataFrame([{'Помещение':r.get('room',''),'Пункт':r.get('rule',''),'Причина':r.get('status',''),'Источник':r.get('source','')} for r in references])
if st.session_state.get('ai_notes') or st.session_state.get('ai_answer'):
    sheets['07 AI рекомендации']=pd.DataFrame([{'Наблюдения ИИ':st.session_state.get('ai_notes',''),
                                               'Ответ ИИ':st.session_state.get('ai_answer','')}])
with st.container(border=True):
    st.subheader('Содержимое отчёта')
    st.dataframe(summary,hide_index=True,use_container_width=True)
    st.caption('Все подробные значения и ссылки на источники будут в файлах.')
    a,b=st.columns(2)
    a.download_button('↓ Скачать PDF',data=pdf(sheets),file_name='ArchCheck_9_1_Отчет.pdf',
                      mime='application/pdf',use_container_width=True,type='primary')
    b.download_button('↓ Скачать Excel',data=excel(sheets),file_name='ArchCheck_9_1_Проверка.xlsx',
                      mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',use_container_width=True)
if st.button('← Вернуться к результатам'):go(2)
st.markdown('<div class="ac-footnote">ArchCheck помогает на этапе проектирования и не заменяет проверку специалиста. Перед использованием нормативов подтвердите редакцию и назначение здания.</div>',unsafe_allow_html=True)
