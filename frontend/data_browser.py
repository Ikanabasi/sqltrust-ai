import io
import json
import re
import zipfile
import pandas as pd
import streamlit as st

MAX_EXPORT_ROWS = 100_000
MAX_EXPORT_BYTES = 40 * 1024 * 1024


def read_table(domain, table, limit, offset=0, count=False):
    from psycopg import sql
    from src.database.connection import get_connection
    from src.database.schema_extractor import get_database_schema
    schema = get_database_schema(domain)
    if table not in schema:
        raise ValueError('Table outside selected domain')
    target = sql.Identifier('public', table)
    with get_connection() as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            cur.execute('SET LOCAL statement_timeout = 10000')
            cur.execute('SET LOCAL search_path = pg_catalog, public')
            cur.execute('SELECT current_user, current_setting(\'transaction_read_only\')')
            if tuple(cur.fetchone()) != ('sqltrust_reader', 'on'):
                raise RuntimeError('Read-only database account required')
            if count:
                cur.execute(sql.SQL('SELECT COUNT(*) FROM {}').format(target))
                return cur.fetchone()[0]
        keys = [k for k in schema[table].get('primary_keys', []) if isinstance(k, str)]
        query = sql.SQL('SELECT * FROM {}').format(target)
        if keys:
            query += sql.SQL(' ORDER BY {}').format(sql.SQL(', ').join(map(sql.Identifier, keys)))
        query += sql.SQL(' LIMIT %s OFFSET %s')
        with conn.cursor(name='ui_preview') as cur:
            cur.execute(query, (int(limit), int(offset)))
            rows = cur.fetchall()
            return pd.DataFrame(rows, columns=[c.name for c in cur.description])


def safe_name(name):
    return re.sub(r'[^a-zA-Z0-9_.-]', '_', name)


def table_csv(domain, table):
    if read_table(domain, table, 0, count=True) > MAX_EXPORT_ROWS:
        raise ValueError(f'{table} exceeds the {MAX_EXPORT_ROWS:,}-row export limit. Use the original dataset link.')
    df = read_table(domain, table, MAX_EXPORT_ROWS + 1)
    if len(df) > MAX_EXPORT_ROWS:
        raise ValueError('Export row limit exceeded')
    data = df.to_csv(index=False).encode('utf-8-sig')
    if len(data) > MAX_EXPORT_BYTES:
        raise ValueError('Export exceeds 40 MB. Use original dataset link.')
    return data


def questions_for(schema):
    questions = []
    for table, info in schema.items():
        questions.extend([f'How many records are in the {table} table?', f'Show 10 records from the {table} table.'])
        for col in info.get('columns', []):
            name = col.get('name')
            if not name: continue
            typ = str(col.get('type', '')).lower()
            if any(t in typ for t in ('text', 'char')):
                questions.append(f'What are the five most common values of {name} in the {table} table?')
                break
    return questions


def render_browser(domain, schema, go_to_question):
    preview, guide, downloads = st.tabs(['Data preview', 'Question guide', 'Downloads'])
    with preview:
        table = st.selectbox('Select table to browse', list(schema), key=f'browse_{domain}')
        size = st.selectbox('Rows per page', [25, 50, 100], key=f'size_{domain}_{table}')
        page = st.number_input('Page', min_value=1, value=1, step=1, key=f'page_{domain}_{table}')
        if st.button('Load actual records', key='load_preview', type='primary'):
            try:
                total = read_table(domain, table, 0, count=True)
                df = read_table(domain, table, size, (page-1)*size)
                st.session_state['preview_data'] = (domain, table, size, page, total, df)
            except Exception as exc:
                st.error(f'Preview failed: {type(exc).__name__}. Check database connection and permissions.')
        result = st.session_state.get('preview_data')
        if result and result[:4] == (domain, table, size, page):
            total, df = result[4:]
            st.metric('Total table records', f'{total:,}')
            st.caption(f'Page {page} · {len(df)} rows loaded. Pages without a primary key have no guaranteed ordering.')
            search = st.text_input('Search within loaded page', key=f'search_{domain}_{table}')
            visible = df
            if search:
                visible = df[df.astype(str).apply(lambda c: c.str.contains(search, case=False, regex=False)).any(axis=1)]
            st.dataframe(visible, hide_index=True, use_container_width=True)
            st.download_button('Download loaded page (CSV)', visible.to_csv(index=False).encode('utf-8-sig'), f'{safe_name(table)}_preview.csv', 'text/csv')
        else:
            st.caption('Choose a table and load a page to view actual records.')
    with guide:
        st.caption('Schema-derived examples; these are not guaranteed to produce accepted answers.')
        for i, question in enumerate(questions_for(schema)):
            a,b = st.columns([4,1])
            a.write(question)
            b.button('Ask', key=f'ask_{domain}_{i}', on_click=go_to_question, args=(domain,question))
    with downloads:
        st.caption('CSV exports contain table data, not a restorable PostgreSQL dump. Limits: 100,000 rows per table and 40 MB of CSV data per export.')
        st.download_button('Download schema (JSON)', json.dumps(schema, indent=2, default=str), f'{safe_name(domain)}_schema.json', 'application/json')
        target=st.selectbox('Table to export', list(schema), key=f'export_{domain}')
        if st.button('Prepare full table CSV'):
            try:
                st.session_state['table_export']=(domain,target,table_csv(domain,target))
            except Exception as exc:
                st.error(str(exc) if isinstance(exc, ValueError) else f'Export failed: {type(exc).__name__}')
        cached=st.session_state.get('table_export')
        if cached and cached[:2]==(domain,target):
            st.download_button('Download full table CSV',cached[2],f'{safe_name(target)}.csv','text/csv')
        if st.button('Prepare domain ZIP'):
            try:
                buf=io.BytesIO(); total=0
                with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
                    for t in schema:
                        data=table_csv(domain,t); total+=len(data)
                        if total>MAX_EXPORT_BYTES: raise ValueError('Domain exceeds the 40 MB export limit. Download individual tables or use the original dataset.')
                        z.writestr(safe_name(t)+'.csv',data)
                    z.writestr('schema.json',json.dumps(schema,indent=2,default=str))
                st.session_state['domain_export']=(domain,buf.getvalue())
            except Exception as exc:
                st.error(str(exc) if isinstance(exc,ValueError) else f'Export failed: {type(exc).__name__}')
        cached=st.session_state.get('domain_export')
        if cached and cached[0]==domain:
            st.download_button('Download domain ZIP',cached[1],f'{safe_name(domain)}.zip','application/zip')
        st.markdown('[Original BIRD Mini-Dev dataset and PostgreSQL download instructions](https://github.com/bird-bench/mini_dev) · [BIRD benchmark website](https://bird-bench.github.io/)')


def is_schema_question(question):
    q=re.sub(r'[^a-z0-9 ]',' ',question.lower())
    q=' '.join(q.split())
    return bool(re.fullmatch(r'(?:please )?(?:what (?:are|tables are)|which tables are|list|show(?: me)?|display|name) (?:all )?(?:the )?(?:available )?tables(?: (?:in|for) (?:this|the|selected|current) (?:database|domain))?',q)) or q in {'what tables are in this database','what tables are available','what are the tables in this database','list tables','show tables','which tables are available'}


def render_result(ex):
    rows=ex.get('rows',[])[:20]
    def decode(v):
        if isinstance(v,(list,tuple)) and len(v)==2:
            kind,value=v
            if kind=='null': return None
            if kind=='array': return json.dumps(value,ensure_ascii=False)
            return value
        return v
    decoded=[[decode(v) for v in row] for row in rows]
    columns=[str(c) for c in ex.get('columns',[])]
    if decoded and len(columns)!=len(decoded[0]): columns=[f'Column {i+1}' for i in range(len(decoded[0]))]
    # Disambiguate duplicate SQL output labels for dataframe display.
    if len(set(columns))!=len(columns): columns=[f'{c} ({i+1})' for i,c in enumerate(columns)]
    st.caption(f"Returned rows: {ex.get('row_count')} · Showing up to 20 rows")
    if len(decoded)==1 and len(decoded[0])==1:
        value=decoded[0][0]
        if isinstance(rows[0][0],(list,tuple)) and rows[0][0][0]=='number' and re.fullmatch(r'-?\d+',str(value)):
            value=f'{int(value):,}'
        st.metric('Returned value', 'NULL' if value is None else str(value))
    elif decoded:
        st.dataframe(pd.DataFrame(decoded,columns=columns),hide_index=True,use_container_width=True)
    else: st.info('Query executed successfully but returned no rows.')
    with st.expander('Technical details — normalized result'):
        st.json(rows)
