import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from frontend.styles import CSS
from frontend.analytics import kpis, workflow, render_analytics
from frontend.data_browser import render_browser, render_result, is_schema_question
from src.cloud_config import (
    is_cloud_mode,
    available_domains,
    model_label
)

ROOT = Path(__file__).resolve().parent
EXP = ROOT / 'results' / 'official_experiment'
st.set_page_config(page_title='SQLTrust AI', page_icon='🛡️', layout='wide', initial_sidebar_state="expanded")
st.markdown(CSS, unsafe_allow_html=True)

def read(path):
    try:
        return json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return None

def pct(v):
    return 'N/A' if v is None else f'{v:.2%}'

def hero(kicker, title, desc):
    st.markdown(f'<div class="hero"><div class="eyebrow">{kicker}</div><h1>{title}</h1><p>{desc}</p></div>', unsafe_allow_html=True)

def chart(fig):
    fig.update_layout(template='plotly_white', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', margin=dict(l=20,r=20,t=35,b=20), legend=dict(orientation='h',y=1.12), font=dict(color='#16324f'))
    st.plotly_chart(fig, use_container_width=True)

def summary(split):
    return read(EXP / split / 'summary.json') or {}

def threshold_record():
    return read(EXP / 'selected_threshold.json') or {}

def count(split):
    return len(list((EXP/split/'evaluation').glob('question_*.json')))

st.sidebar.title('SQLTrust AI')
st.sidebar.caption(
    'CLOUD DEMO EDITION'
    if is_cloud_mode()
    else 'RESEARCH EDITION / 03'
)
def go_to_question(domain, question):
    st.session_state['workspace'] = 'Query Playground'
    st.session_state['play_mode'] = 'Live generation'
    st.session_state['play_domain'] = domain
    st.session_state['play_question'] = question
    st.session_state.pop('live_record', None)
    st.session_state.pop('schema_answer', None)
page = st.sidebar.radio('Workspace', ['Overview','Query Playground','Database Explorer','Research Dashboard','Experiment Monitor'], label_visibility='collapsed', key='workspace')
st.sidebar.divider()
st.sidebar.caption(
    model_label() + " · PostgreSQL"
)
st.sidebar.caption('Agreement is not a guarantee of correctness.')
frozen = threshold_record().get('selected_threshold')
if page == 'Overview':
    hero('TEXT-TO-SQL / RESEARCH LAB','Intelligent queries.\nMeasured reliability.','Investigating execution-based agreement and selective abstention across multi-table relational databases.')
    d=summary('development'); e=summary('evaluation'); complete=e.get('processed_questions')==200
    active=e if complete else d; m=active.get('conditions',{}).get(f'D_{round(frozen*100)}',{}) if frozen is not None else {}
    total=d.get('processed_questions',0)+e.get('processed_questions',0)
    kpis([('Questions processed',total),('Recorded candidate attempts',5*total),('Held-out accuracy' if complete else 'Development accuracy',pct(m.get('accuracy'))),('Held-out coverage' if complete else 'Development coverage',pct(m.get('coverage')))])
    st.subheader('Input → Process → Output')
    workflow()
    if complete:
        st.success('Held-out experiment complete · 200 questions processed')
    st.caption('Accuracy is conditional on accepted answers. Unanimous agreement is not a guarantee of correctness.')
    st.subheader('Research objective')
    st.write('Evaluate whether agreement-based abstention improves accepted-answer accuracy relative to first-query, first-valid and majority-selection baselines, while measuring coverage and correct-answer yield.')
elif page == 'Research Dashboard':
    hero('EXPERIMENTAL ANALYTICS','Research dashboard','Compare all four experimental conditions using actual saved results.')
    split=st.radio('Dataset',['development','evaluation'],index=1,horizontal=True,format_func=lambda x:'Development' if x=='development' else 'Held-out')
    d=summary(split); expected=100 if split=='development' else 200
    if not d: st.info('No summary available yet.'); st.stop()
    if d.get('processed_questions',0)!=expected: st.warning('Partial experiment results — not final findings.')
    kpis([('Processed',f"{d.get('processed_questions',0)}/{expected}"),('Evaluable',d.get('evaluable_questions',0)),('Reference failures',d.get('reference_failures',0)),('Frozen threshold',pct(frozen))])
    rows=[]
    for name,m in d.get('conditions',{}).items():
        rows.append({'Method':name,'Accuracy':m.get('accuracy'),'Coverage':m.get('coverage'),'Yield':m.get('correct_answer_yield'),'Correct':m.get('correct_answers'),'Accepted':m.get('accepted_answers'),'Incorrect':m.get('incorrect_answers'),'Abstained':m.get('abstained_questions')})
    df=pd.DataFrame(rows)
    if df.empty: st.stop()
    fig=px.bar(df,x='Method',y=['Accuracy','Coverage','Yield'],barmode='group',color_discrete_sequence=['#0284c7','#d9a514','#0d9488']); fig.update_yaxes(tickformat='.0%',range=[0,1]); chart(fig)
    curve=df[df.Method.str.startswith('D_')].copy(); curve['Threshold']=curve.Method.str.split('_').str[-1].astype(int); curve=curve.sort_values('Threshold')
    fig=px.scatter(curve,x='Coverage',y='Accuracy',text='Method',hover_data=['Correct','Accepted']); fig.update_traces(mode='lines+markers+text',textposition='top center',line_color='#0284c7',marker_size=10); fig.add_hline(y=.9,line_dash='dash',line_color='#b77908'); fig.update_xaxes(tickformat='.0%',range=[0,1]); fig.update_yaxes(tickformat='.0%',range=[0,1.05]); chart(fig)
    st.dataframe(df.style.format({'Accuracy':'{:.2%}','Coverage':'{:.2%}','Yield':'{:.2%}'},na_rep='N/A'),hide_index=True,use_container_width=True)
    st.download_button('Download summary JSON',json.dumps(d,indent=2),file_name=f'{split}_summary.json')
    csv=EXP/split/'question_results.csv'
    if csv.exists(): st.download_button('Download question results',csv.read_bytes(),file_name=f'{split}_question_results.csv')
    st.caption('Condition A counts unsuccessful first-query attempts as accepted incorrect outcomes under the experimental definition. The 90% development accuracy target was not achieved. Correctness uses the project’s adapted BIRD set-based comparison. Other thresholds on held-out data are supplementary sensitivity analysis.')
    render_analytics(ROOT,split,chart)
elif page == 'Experiment Monitor':
    hero('RUN STATUS','Experiment monitor','Read-only monitoring of completed local evaluation files. No generation requests are made here.')
    st.button('Refresh progress')
    for split,total in [('development',100),('evaluation',200)]:
        n=count(split); st.subheader(split.title()); st.metric('Completed evaluations',f'{n}/{total}'); st.progress(min(n/total,1)); st.caption('File count only; this does not confirm whether the experiment process is currently running.')
    st.caption('Refresh to retrieve current progress.')
elif page == 'Database Explorer':
    hero('RELATIONAL SCHEMA','Database explorer','Inspect the actual benchmark schema, keys and relationships.')
    try:
        from src.database.benchmark_loader import get_database_ids
        from src.database.schema_extractor import get_database_schema
        domain=st.selectbox('Database domain',available_domains())
        if domain and st.button('Inspect schema',type='primary'):
            st.session_state['schema_view']=(domain,get_database_schema(domain))
        if 'schema_view' in st.session_state and st.session_state['schema_view'][0]==domain:
            schema=st.session_state['schema_view'][1]; st.metric('Tables',len(schema))
            render_browser(domain, schema, go_to_question)
            st.subheader('Schema and relationships')
            def quote(s): return json.dumps(str(s))
            dot=['digraph G {','rankdir=LR; bgcolor="transparent"; node [shape=box style="rounded,filled" fillcolor="#e0f2fe" fontcolor="#16324f" color="#80b9d6"]; edge [color="#0284c7"];']
            for table,info in schema.items():
                dot.append(quote(table)+';')
                for fk in info.get('foreign_keys',[]):
                    if isinstance(fk,dict):
                        target=fk.get('foreign_table') or fk.get('referenced_table') or fk.get('target_table')
                        if target in schema: dot.append(f'{quote(table)} -> {quote(target)};')
                with st.expander(table):
                    st.dataframe(pd.DataFrame(info.get('columns',[])),use_container_width=True,hide_index=True)
                    st.write('Primary keys',info.get('primary_keys',[])); st.write('Foreign keys',info.get('foreign_keys',[]))
            dot.append('}'); st.graphviz_chart('\n'.join(dot)); st.caption('Relationship edges are shown when the extractor exposes recognized foreign-table fields; raw keys are available above.')
    except Exception as e: st.error(f'Schema inspection unavailable ({type(e).__name__}). Check database connection and backend imports.')
else:
    hero('QUERY INSPECTION','Query playground','Inspect recorded candidates or run a new question after the held-out experiment completes.')
    mode=st.radio('Mode',['Recorded demonstration','Live generation'],horizontal=True,key='play_mode')
    record=None
    if mode=='Recorded demonstration':
        paths=sorted((EXP/'development'/'evaluation').glob('question_*.json'))
        if not paths: st.info('No recorded development evaluations found.'); st.stop()
        selected=st.selectbox('Recorded question',paths,format_func=lambda p:p.stem)
        record=read(selected)
    else:
        if count('evaluation')<200: st.warning('Live generation is disabled until 200 held-out evaluation files exist to avoid competing with Ollama.'); st.stop()
        try:
            from src.database.benchmark_loader import get_database_ids
            domain=st.selectbox('Database domain',available_domains(),key='play_domain'); question=st.text_area('Natural language question',key='play_question'); evidence=st.text_input('Optional context')
            if st.button('Generate and evaluate',type='primary',disabled=not question.strip()):
                st.session_state.pop('live_record', None)
                st.session_state.pop('schema_answer', None)
                if is_schema_question(question) and not evidence.strip():
                    from src.database.schema_extractor import get_database_schema
                    st.session_state['schema_answer']=(domain,question,list(get_database_schema(domain)))
                    st.rerun()
                from src.generation.candidate_generator import generate_candidates
                from src.validation.candidate_validator import validate_candidates
                from src.execution.candidate_executor import execute_candidates
                from src.agreement.agreement_pipeline import analyze_agreement
                with st.status('Running five-candidate pipeline…',expanded=True) as status:
                    st.write('Generating candidates'); r=generate_candidates({'question_id':-1,'db_id':domain,'question':question,'evidence':evidence,'difficulty':'custom'})
                    st.write('Validating'); r=validate_candidates(r)
                    st.write('Executing'); r=execute_candidates(r)
                    st.write('Comparing results'); r=analyze_agreement(r)
                    st.session_state['live_record']=r; status.update(label='Pipeline completed',state='complete')
            schema_answer=st.session_state.get('schema_answer')
            if schema_answer and schema_answer[:2]==(domain,question) and not evidence.strip():
                st.success('Schema information retrieved directly from the permitted domain.')
                st.dataframe(pd.DataFrame({'Available tables':schema_answer[2]}),hide_index=True,use_container_width=True)
                st.caption('No AI-generated SQL executed. Agreement score is not applicable.')
                st.stop()
            record=st.session_state.get('live_record')
            if record and (record.get('db_id'),record.get('question'),record.get('evidence') or '')!=(domain,question,evidence): record=None
        except Exception as e: st.error(f'Live pipeline failed ({type(e).__name__}). Check local terminal and backend configuration.')
    if not record: st.stop()
    st.subheader(record.get('question','Query')); st.caption(record.get('db_id',''))
    agreement=record.get('agreement',{}); score=agreement.get('agreement_score',0)
    t=st.select_slider('Agreement threshold',options=[.4,.6,.8,1.],value=frozen if frozen in [.4,.6,.8,1.] else 1.,format_func=lambda x:f'{x:.0%}')
    fig=go.Figure(go.Indicator(mode='gauge+number',value=score*100,number={'suffix':'%'},title={'text':'Execution agreement'},gauge={'axis':{'range':[0,100]},'bar':{'color':'#0284c7'},'threshold':{'line':{'color':'#b77908','width':4},'value':t*100}})); fig.update_layout(height=260); chart(fig)
    decision=next((d for d in record.get('threshold_decisions',[]) if d.get('threshold')==t),None)
    if decision:
        accepted=decision.get('decision')=='ACCEPTED'
        (st.success if accepted else st.warning)(('Answer accepted' if accepted else 'Not sure - Answer withheld')+' · '+str(decision.get('reason','')))
        if not accepted:
            explanations={'NO_VALID_CANDIDATES':'No candidate passed validation and execution. Inspect the details below or try a question about records in the selected domain.', 'INSUFFICIENT_AGREEMENT':'Not enough candidates returned matching results at this threshold.', 'TIED_GROUPS':'Multiple result groups tied; no answer was selected.'}
            st.info(explanations.get(decision.get('reason'),'The agreement acceptance rule was not satisfied.'))
        if accepted:
            c=next((c for c in record['candidates'] if c['candidate_id']==decision.get('selected_candidate_id')),None)
            if c:
                st.code(c.get('sql') or '',language='sql'); ex=c.get('execution',{}); render_result(ex)
        if 'correct' in decision and accepted: st.caption('Recorded benchmark correctness: '+str(decision['correct']))
    for c in record.get('candidates',[]):
        ex=c.get('execution',{}); val=c.get('validation',{}); status=ex.get('status','UNKNOWN')
        with st.expander(f"Candidate {c.get('candidate_id')} · {status}"):
            st.code(c.get('sql') or '-- No SQL generated',language='sql'); st.write('Validation:',val.get('checks',{})); st.write('Rejection:',val.get('rejection_reason')); st.write('Execution error:',ex.get('error')); st.write('Fingerprint:',ex.get('fingerprint')); st.write('Rows:',ex.get('row_count')); st.write('Execution seconds:',ex.get('execution_time_seconds'))
    st.caption('Agreement measures matching results, not semantic correctness. Recorded evaluations are not new model runs.')
