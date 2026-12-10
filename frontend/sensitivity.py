import pandas as pd
import plotly.express as px
import streamlit as st


def study_data(root):
    folder = root / 'results' / 'model_temperature_study' / 'analysis_50'
    try:
        summary, diversity, paired = [pd.read_csv(folder / name) for name in ('summary.csv','diversity.csv','paired_comparison.csv')]
        if len(summary) != 42 or len(diversity) != 6 or len(paired) != 6 or not diversity['questions'].eq(50).all():
            return None
        return summary, diversity, paired
    except (OSError, ValueError, KeyError):
        return None


def render_sensitivity(root, chart):
    st.header('Model and temperature sensitivity')
    data = study_data(root)
    if data is None:
        st.info('Complete sensitivity study aggregate files are unavailable.')
        return
    summary, diversity, paired = data
    st.caption('Recorded local Ollama benchmark: 50 identical held-out questions across 11 domains, five candidates per question, six configurations. 250 original attempts reused. These are not live cloud model results.')
    cols = st.columns(4)
    for col, label, value in zip(cols, ['Models','Temperatures','Question evaluations','Candidate attempts'], [2,3,300,1500]):
        col.metric(label,value)
    selected = st.selectbox('Agreement threshold for comparison',[40,60,80,100],index=3,key='sensitivity_threshold')
    compare = summary[summary.method.isin(['B',f'D_{selected}'])].copy()
    compare['Method'] = compare.method.map({'B':'First valid',f'D_{selected}':f'Agreement {selected}%'})
    fig = px.bar(compare,x='config',y='accuracy',color='Method',barmode='group',hover_data=['model','temperature','accepted_answers','correct_answers'],title='Accepted-answer accuracy')
    fig.update_yaxes(tickformat='.0%',range=[0,1.05]); chart(fig)
    st.dataframe(compare[['config','model','temperature','Method','accuracy','coverage','correct_answer_yield','correct_answers','accepted_answers']].style.format({'accuracy':'{:.2%}','coverage':'{:.2%}','correct_answer_yield':'{:.2%}'},na_rep='N/A'),hide_index=True,use_container_width=True)
    curve = summary[summary.method.str.startswith('D_')].copy()
    curve['threshold'] = curve.method.str.split('_').str[-1].astype(int)
    curve = curve.sort_values('threshold')
    curve['Temperature'] = curve.temperature.astype(str)
    for model in curve.model.unique():
        fig=px.line(curve[curve.model==model],x='coverage',y='accuracy',color='Temperature',markers=True,hover_data=['threshold','accepted_answers'],title=f'Accuracy–coverage: {model}')
        fig.update_xaxes(tickformat='.0%',range=[0,1]); fig.update_yaxes(tickformat='.0%',range=[0,1.05]); chart(fig)
    for metric,title in [('mean_distinct_parsed_sql','Mean distinct parsed SQL queries (out of five)'),('mean_distinct_results','Mean distinct execution results'),('mean_agreement','Mean execution agreement')]:
        fig=px.line(diversity.sort_values('temperature'),x='temperature',y=metric,color='model',markers=True,title=title)
        if metric=='mean_agreement': fig.update_yaxes(tickformat='.0%',range=[0,1])
        fig.update_xaxes(tickvals=[.2,.7,1.0]); chart(fig)
    st.subheader('Unanimous errors')
    st.dataframe(diversity[['config','model','temperature','unanimous_questions','incorrect_unanimous','generated','executed']],hide_index=True,use_container_width=True)
    st.subheader('Paired bootstrap: unanimous agreement vs first valid')
    st.dataframe(paired[['config','accuracy_difference','ci_lower','ci_upper','valid_bootstrap_draws']].style.format({'accuracy_difference':'{:+.2%}','ci_lower':'{:+.2%}','ci_upper':'{:+.2%}'}),hide_index=True,use_container_width=True)
    st.caption('Individual 95% intervals are unadjusted for multiple comparisons. Qwen3 thinking disabled. The study is exploratory; higher selective accuracy can reduce coverage and yield. A3 achieved 8/8 correct accepted answers, not general perfect accuracy.')
