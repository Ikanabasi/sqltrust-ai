from pathlib import Path
import json
import pandas as pd
import plotly.express as px
import streamlit as st
from html import escape

COLORS=['#0284c7','#d9a514','#0d9488','#b77908','#dc6464','#64748b']

def kpis(items):
    cards=''.join(f'<div class="kpi"><div class="kpi-value">{escape(str(value))}</div><div class="kpi-label">{escape(str(label))}</div></div>' for label,value in items)
    st.markdown('<div class="kpi-grid">'+cards+'</div>',unsafe_allow_html=True)

def workflow():
    steps=[('01 / INPUT','Natural language question','User question and domain schema.'),('02 / PROCESS','Generate · validate · compare','Five local SQL candidates, policy and schema checks, read-only execution and matching result groups.'),('03 / OUTPUT','Accept or abstain','Return a result only if the chosen agreement rule is satisfied.')]
    st.markdown('<div class="workflow">'+''.join(f'<div class="step"><b>{n}</b><strong>{t}</strong><p>{d}</p></div>' for n,t,d in steps)+'</div>',unsafe_allow_html=True)

def render_analytics(root,split,chart):
    folder=root/'results'/'statistical_analysis'
    def csv(name):
        p=folder/name
        if not p.exists(): return None
        try: return pd.read_csv(p)
        except (OSError,ValueError): return None
    def download(name):
        p=folder/name
        if p.exists(): st.download_button('Download '+name,p.read_bytes(),file_name=name,key='dl_'+name)
    st.subheader('Statistical evidence')
    tabs=st.tabs(['Confidence intervals','Matched coverage','Error analysis','Runtime','Domains & difficulty','Case studies'])
    with tabs[0]:
        df=csv('confidence_intervals.csv')
        if df is not None:
            d=df[(df['split']==('heldout' if split=='evaluation' else 'development')) & (df.metric=='accuracy')].copy()
            if not d.empty:
                d['plus']=d.ci_upper-d.observed; d['minus']=d.observed-d.ci_lower
                fig=px.scatter(d,x='observed',y='method',error_x='plus',error_x_minus='minus',color_discrete_sequence=COLORS); fig.update_xaxes(tickformat='.0%',range=[0,1]); fig.update_traces(marker_size=10); chart(fig)
                st.caption('95% percentile bootstrap intervals; 2,000 question-level resamples, conditional on cached model outputs.')
            download('confidence_intervals.csv')
        else: st.info('Confidence interval file unavailable.')
        if split=='evaluation':
            p=csv('paired_comparisons.csv')
            if p is not None:
                st.subheader('Paired differences'); st.dataframe(p,hide_index=True,use_container_width=True); download('paired_comparisons.csv')
    with tabs[1]:
        d=csv('matched_coverage.csv')
        if d is not None:
            st.caption('Held-out data only · Random subsets from Condition B at equal coverage.')
            fig=px.bar(d,x='method',y=['observed_accuracy','simulated_random_accuracy'],barmode='group',color_discrete_sequence=COLORS,labels={'value':'Accuracy','variable':'Selection'}); fig.update_yaxes(tickformat='.0%',range=[0,1]); chart(fig)
            st.dataframe(d,hide_index=True,use_container_width=True); download('matched_coverage.csv')
            st.caption('Simulation tail probabilities describe the random-selection comparison, not a general causal test.')
        else: st.info('Matched-coverage file unavailable.')
    with tabs[2]:
        d=csv('error_summary.csv')
        if d is not None:
            d=d[d['split']==split].sort_values('count'); fig=px.bar(d,x='count',y='error_category',orientation='h',color='error_category',color_discrete_sequence=COLORS); fig.update_layout(showlegend=False); chart(fig); download('error_summary.csv')
            st.caption('Recorded validator and execution categories; benchmark mismatches are not always semantic mistakes.')
        else: st.info('Error summary unavailable.')
    with tabs[3]:
        p=folder/'runtime_summary.json'
        if p.exists():
            d=json.loads(p.read_text(encoding='utf-8-sig'))
            def fmt(key,unit):
                v=d.get(key); return 'N/A' if v is None else f'{v:.2f}{unit}'
            kpis([('Mean candidate',fmt('mean_candidate_seconds','s')),('Mean five-candidate generation',fmt('mean_question_generation_seconds','s')),('Recorded generation',fmt('total_recorded_generation_hours','h')),('Recorded timings',f"{d.get('recorded_candidate_timings','?')}/{d.get('heldout_candidates','?')}")]); st.caption('Held-out recorded generation only; excludes unrecorded attempts and other overhead.'); download('runtime_summary.json')
        else: st.info('Runtime summary unavailable.')
    with tabs[4]:
        st.caption('Held-out subgroup results; small groups may have unstable accuracy.')
        for name,col in [('domain_analysis.csv','db_id'),('difficulty_analysis.csv','difficulty')]:
            d=csv(name)
            if d is not None:
                method=st.selectbox('Method · '+col,sorted(d.method.unique()),key=col)
                q=d[d.method==method]; fig=px.bar(q,x=col,y=['accuracy','coverage','yield'],barmode='group',color_discrete_sequence=COLORS); fig.update_yaxes(tickformat='.0%',range=[0,1]); chart(fig); st.dataframe(q,hide_index=True,use_container_width=True); download(name)
    with tabs[5]:
        p=folder/'high_agreement_errors.json'
        if p.exists():
            records=json.loads(p.read_text(encoding='utf-8-sig')); records=[r for r in records if r['split']==split]
            st.write(f'{len(records)} unanimous benchmark mismatches in this split.')
            for r in records:
                with st.expander(f"Question {r['question_id']} · {r['db_id']}"):
                    st.write(r['question']); st.markdown('**Generated SQL**'); st.code(r.get('selected_sql') or '',language='sql'); st.markdown('**Reference SQL**'); st.code(r.get('reference_sql') or '',language='sql'); st.write('Predicted preview',r.get('predicted_answer_preview')); st.write('Reference preview',r.get('reference_answer_preview'))
            st.caption('Differences may reflect benchmark ambiguity, numeric precision or model errors; inspect before assigning a cause.'); download('high_agreement_errors.json')
        else: st.info('Case study file unavailable.')
