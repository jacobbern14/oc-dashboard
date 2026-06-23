"""
HR Analytics Dashboard  ·  Plotly Dash  ·  Osborne Clarke
Run:  python hr_dashboard.py   →  open http://127.0.0.1:8050
"""

import os
import dash
from dash import dcc, html, Input, Output
import plotly.graph_objects as go
import plotly.express as px
import plotly.io as pio
import pandas as pd
import numpy as np

# ═══════════════════════════════════════════════════════════════════════════════
#  CONSTANTS & THEME
# ═══════════════════════════════════════════════════════════════════════════════

TODAY       = pd.Timestamp('2026-06-16')
GRADE_ORDER = ['Paralegal', 'Associate', 'Senior Associate', 'Manager', 'Senior Manager', 'Partner']
GRADE_RANK  = {g: i for i, g in enumerate(GRADE_ORDER)}

# ── Colours ──────────────────────────────────────────────────────────────────
BG      = '#0d0d14'
SURFACE = '#141420'
CARD    = '#1c1c2a'
BORDER  = '#2d2d40'
TEXT    = '#e6ddd8'
MUTED   = '#8a8098'
BRIGHT  = '#ffffff'

ACCENT  = '#E8690B'   # Osborne Clarke brand orange
ACCENT2 = '#F7A24A'   # lighter orange
GREEN   = '#43c59e'
RED     = '#f46d6d'
YELLOW  = '#fbbf24'
PURPLE  = '#a78bfa'
BLUE    = '#4895ef'
TEAL    = '#22d3ee'
PINK    = '#f472b6'
ORANGE  = '#f49c4b'   # semantic chart colour (medium severity)

PALETTE = [ACCENT, BLUE, GREEN, PURPLE, RED, YELLOW, TEAL, PINK]

# Orange/blue shades palette — used for multi-bar charts without implied grouping
OB_PALETTE = ['#E8690B', '#4895ef', '#F7A24A', '#22d3ee', '#d4570a', '#1a65c0', '#FAC08A', '#7ab8f5']

def _rgba(hex_color: str, alpha: float) -> str:
    """Convert '#rrggbb' hex to 'rgba(r,g,b,alpha)' for Plotly fillcolor."""
    h = hex_color.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f'rgba({r},{g},{b},{alpha})'

# ── Plotly template ───────────────────────────────────────────────────────────
_t = go.layout.Template()
_t.layout = go.Layout(
    plot_bgcolor=CARD, paper_bgcolor=CARD,
    font=dict(color=TEXT, family='Segoe UI, system-ui, sans-serif', size=12),
    colorway=PALETTE,
    xaxis=dict(gridcolor=BORDER, linecolor=BORDER, zeroline=False,
               tickfont=dict(color=MUTED, weight='bold'),
               title=dict(font=dict(color=TEXT, size=12, weight='bold'))),
    yaxis=dict(gridcolor=BORDER, linecolor=BORDER, zeroline=False,
               tickfont=dict(color=MUTED, weight='bold'),
               title=dict(font=dict(color=TEXT, size=12, weight='bold'))),
    legend=dict(bgcolor='rgba(0,0,0,0)', font=dict(color=TEXT, weight='bold'), bordercolor=BORDER),
    hoverlabel=dict(bgcolor='#261508', font=dict(color=TEXT, size=12), bordercolor=BORDER),
    title=dict(font=dict(color=BRIGHT, size=14, weight='bold'), x=0.01),
    margin=dict(t=50, r=24, b=50, l=70),
)
pio.templates['oc_brand'] = _t
pio.templates.default = 'oc_brand'

CFG = {'displayModeBar': False, 'responsive': True}

# ═══════════════════════════════════════════════════════════════════════════════
#  DATA LOADING & PROCESSING
# ═══════════════════════════════════════════════════════════════════════════════

def _load() -> pd.DataFrame:
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'data', 'HR Data Sample.csv')
    df = pd.read_csv(path)
    for col in ['Hire Date', 'Continuous Service Date', 'Date of Birth',
                'Date of last promotion', 'Leaver Date']:
        df[col] = pd.to_datetime(df[col], dayfirst=True, errors='coerce')

    df['Age']             = ((TODAY - df['Date of Birth']).dt.days / 365.25).round(0)
    df['Tenure_Years']    = ((TODAY - df['Hire Date']).dt.days / 365.25).round(1)
    df['Is_Leaver']       = df['Leaver Date'].notna()
    df['Tenure_at_Leave'] = np.where(
        df['Is_Leaver'],
        ((df['Leaver Date'] - df['Hire Date']).dt.days / 365.25).round(1),
        np.nan)
    df['Yrs_Since_Promo'] = np.where(
        df['Date of last promotion'].notna(),
        ((TODAY - df['Date of last promotion']).dt.days / 365.25).round(1),
        np.nan)
    df['Ever_Promoted']   = df['Date of last promotion'].notna()
    df['Hire_Year']       = df['Hire Date'].dt.year.astype('Int64')
    df['Leave_Quarter']   = df['Leaver Date'].dt.to_period('Q').astype(str)
    df['Grade_Rank']      = df['Grade'].map(GRADE_RANK)
    df['Overall Performance Rating'] = pd.to_numeric(df['Overall Performance Rating'], errors='coerce')
    df['Salary']          = pd.to_numeric(df['Salary'], errors='coerce')
    df['Utilisation %']   = pd.to_numeric(df['Utilisation %'], errors='coerce')
    return df

DF           = _load()
DEPARTMENTS  = sorted(DF['Department'].dropna().unique())
LOCATIONS    = sorted(DF['Location'].dropna().unique())
WORKER_TYPES = sorted(DF['Worker Type'].dropna().unique())

# ═══════════════════════════════════════════════════════════════════════════════
#  HELPER UTILITIES
# ═══════════════════════════════════════════════════════════════════════════════

def _filter(dept, location, wtype, grade) -> pd.DataFrame:
    d = DF.copy()
    if dept:     d = d[d['Department'].isin(dept)]
    if location: d = d[d['Location'].isin(location)]
    if wtype:    d = d[d['Worker Type'].isin(wtype)]
    if grade:    d = d[d['Grade'].isin(grade)]
    return d

def _card(children, extra=None):
    style = {'backgroundColor': CARD, 'border': f'1px solid {BORDER}',
             'borderRadius': '12px', 'padding': '4px', 'height': '100%'}
    if extra:
        style.update(extra)
    return html.Div(children, style=style)

def _G(fig):
    return dcc.Graph(figure=fig, config=CFG, style={'height': '100%'})

def _kpi(label, value, sub='', color=ACCENT):
    return html.Div([
        html.Div(value, style={'fontSize': '30px', 'fontWeight': '700',
                               'color': color, 'lineHeight': '1'}),
        html.Div(label, style={'fontSize': '11px', 'color': MUTED,
                               'textTransform': 'uppercase', 'letterSpacing': '.07em',
                               'marginTop': '6px', 'fontWeight': '600'}),
        html.Div(sub,   style={'fontSize': '11px', 'color': MUTED, 'marginTop': '3px'}),
    ], className='kpi-card', style={
        'backgroundColor': CARD, 'border': f'1px solid {BORDER}',
        'borderRadius': '12px', 'padding': '20px 24px',
        'flex': '1', 'minWidth': '145px',
        'borderTop': f'3px solid {color}',
    })

# BUG FIX: removed id='kpi-row' from this returned div — it was duplicating
# the id already present on the container div in app.layout, which broke
# Dash's component tree and prevented tab callbacks from firing.
def _kpi_row(d):
    curr    = d[~d['Is_Leaver']]
    fee     = curr[(curr['Chargeable'] == 'Y') & (curr['Utilisation %'] > 0)]
    total   = len(d)
    n_leave = int(d['Is_Leaver'].sum())
    avg_perf = curr['Overall Performance Rating'].mean()
    return html.Div([
        _kpi('Headcount',       f"{len(curr):,}",                  'Current employees',          ACCENT),
        _kpi('Avg Salary',      f"€{curr['Salary'].mean():,.0f}",  'Current employees',          GREEN),
        _kpi('Avg Performance', f"{avg_perf:.2f} / 5",             '1 = Poor · 5 = Outstanding', YELLOW),
        _kpi('Total Leavers',   f"{n_leave}",                      f'{n_leave/total*100:.1f}% of all records', RED),
        _kpi('Avg Utilisation', f"{fee['Utilisation %'].mean():.1f}%", 'Chargeable fee earners', PURPLE),
        _kpi('Avg Tenure',      f"{curr['Tenure_Years'].mean():.1f} yrs", 'Current employees',   TEAL),
    ], style={
        'display': 'flex', 'gap': '14px', 'flexWrap': 'wrap',
        'padding': '20px 40px',
        'backgroundColor': SURFACE,
        'borderBottom': f'1px solid {BORDER}',
    })

def _dd(id_, opts, ph, width='180px'):
    return dcc.Dropdown(
        id=id_,
        options=[{'label': o, 'value': o} for o in opts],
        multi=True, placeholder=ph,
        style={'minWidth': width, 'fontSize': '12px'},
    )

def _filter_group(label, id_, opts, ph, width='180px'):
    return html.Div([
        html.Label(label, style={
            'color': MUTED, 'fontSize': '9px', 'letterSpacing': '.1em',
            'fontWeight': '700', 'marginBottom': '5px', 'display': 'block',
            'textTransform': 'uppercase',
        }),
        _dd(id_, opts, ph, width),
    ])

# ═══════════════════════════════════════════════════════════════════════════════
#  CHART BUILDERS
# ═══════════════════════════════════════════════════════════════════════════════

# ── Workforce ─────────────────────────────────────────────────────────────────

def fig_headcount_dept(d):
    curr   = d[~d['Is_Leaver']]
    counts = curr.groupby('Department').size().reset_index(name='n').sort_values('n')
    colors = [OB_PALETTE[i % len(OB_PALETTE)] for i in range(len(counts))]
    fig = go.Figure(go.Bar(
        x=counts['n'], y=counts['Department'], orientation='h',
        marker_color=colors, text=counts['n'],
        textposition='outside', textfont=dict(color=TEXT, weight='bold'),
        hovertemplate='%{y}: %{x} employees<extra></extra>',
    ))
    fig.update_layout(title='Headcount by Department',
                      xaxis_title='', yaxis_title='', margin=dict(l=200))
    fig.update_yaxes(tickfont=dict(color=TEXT, size=12, weight='bold'))
    return fig

def fig_grade_pyramid(d):
    # Colours: Partner→Senior Mgr→Mgr in orange shades, Senior Assoc→Assoc→Paralegal in blue shades
    _GRADE_OB = {'Partner': '#E8690B', 'Senior Manager': '#F7A24A', 'Manager': '#FAC08A',
                 'Senior Associate': '#7ab8f5', 'Associate': '#4895ef', 'Paralegal': '#1a65c0'}
    curr   = d[~d['Is_Leaver']]
    counts = curr.groupby('Grade').size().reset_index(name='n')
    counts['rank'] = counts['Grade'].map(GRADE_RANK)
    counts = counts.sort_values('rank', ascending=False)
    bar_colors = [_GRADE_OB.get(g, OB_PALETTE[i % len(OB_PALETTE)]) for i, g in enumerate(counts['Grade'])]
    fig = go.Figure(go.Bar(
        x=counts['n'], y=counts['Grade'], orientation='h',
        marker_color=bar_colors, text=counts['n'],
        textposition='outside', textfont=dict(color=TEXT, weight='bold'),
        hovertemplate='%{y}: %{x} employees<extra></extra>',
    ))
    fig.update_layout(title='Headcount by Grade', xaxis_title='Headcount', yaxis_title='',
                      margin=dict(l=160))
    fig.update_yaxes(tickfont=dict(color=TEXT, size=12, weight='bold'))
    return fig

def fig_worker_type_donut(d):
    curr   = d[~d['Is_Leaver']]
    counts = curr['Worker Type'].value_counts()
    fig = go.Figure(go.Pie(
        labels=counts.index, values=counts.values, hole=0.58,
        marker=dict(colors=['#E8690B', '#4895ef', '#F7A24A'], line=dict(color=BG, width=2)),
        textfont=dict(color=TEXT, size=12),
        hovertemplate='%{label}: %{value} (%{percent})<extra></extra>',
    ))
    fig.update_layout(title='Worker Type Mix',
                      legend=dict(orientation='h', y=-0.15, x=0.5, xanchor='center'))
    return fig

def fig_location_donut(d):
    curr   = d[~d['Is_Leaver']]
    counts = curr['Location'].value_counts()
    fig = go.Figure(go.Pie(
        labels=counts.index, values=counts.values, hole=0.58,
        marker=dict(colors=['#4895ef', '#E8690B', '#22d3ee'], line=dict(color=BG, width=2)),
        textfont=dict(color=TEXT, size=12),
        hovertemplate='%{label}: %{value} (%{percent})<extra></extra>',
    ))
    fig.update_layout(title='Headcount by Location',
                      legend=dict(orientation='h', y=-0.15, x=0.5, xanchor='center'))
    return fig

def fig_fee_vs_bs(d):
    curr = d[~d['Is_Leaver']]
    grp  = curr.groupby(['Department', 'Job Category']).size().reset_index(name='n')
    fig  = px.bar(grp, x='Department', y='n', color='Job Category', barmode='stack',
                  color_discrete_map={'Fee Earner': ACCENT, 'Business Services': GREEN},
                  labels={'n': 'Headcount', 'Job Category': ''},
                  custom_data=['Job Category'])
    fig.update_traces(hovertemplate='%{x}<br>%{customdata[0]}: %{y}<extra></extra>')
    fig.update_layout(title='Fee Earner vs Business Services by Department',
                      xaxis_tickangle=-25, yaxis_title='Headcount')
    return fig

def fig_fte_hist(d):
    curr = d[~d['Is_Leaver']]
    vals = curr['FTE'].dropna()
    fig  = go.Figure(go.Histogram(x=vals, nbinsx=10, marker_color=ACCENT, opacity=0.85,
                                   hovertemplate='FTE %{x}: %{y} employees<extra></extra>'))
    fig.update_layout(title='FTE Distribution', xaxis_title='FTE', yaxis_title='Count')
    return fig

# ── Compensation ──────────────────────────────────────────────────────────────

def fig_avg_salary_grade(d):
    # Junior grades in blue shades → senior grades in orange shades
    _SALARY_OB = ['#1a65c0', '#4895ef', '#7ab8f5', '#FAC08A', '#F7A24A', '#E8690B']
    curr = d[~d['Is_Leaver']]
    grp  = curr.groupby('Grade')['Salary'].mean().reset_index(name='Avg_Salary')
    grp['rank'] = grp['Grade'].map(GRADE_RANK)
    grp  = grp.sort_values('rank')
    colors = [_SALARY_OB[i % len(_SALARY_OB)] for i in range(len(grp))]
    fig = go.Figure(go.Bar(
        x=grp['Grade'], y=grp['Avg_Salary'],
        marker_color=colors,
        text=grp['Avg_Salary'].apply(lambda v: f'€{v/1000:.0f}k'),
        textposition='outside', textfont=dict(color=TEXT, weight='bold'),
        hovertemplate='%{x}: €%{y:,.0f}<extra></extra>',
    ))
    fig.update_layout(title='Average Salary by Grade',
                      yaxis_title='Average Salary (€)',
                      yaxis_tickprefix='€', yaxis_tickformat=',',
                      xaxis=dict(categoryorder='array', categoryarray=GRADE_ORDER))
    return fig

def fig_salary_by_location(d):
    curr = d[~d['Is_Leaver']]
    grp  = curr.groupby('Location')['Salary'].mean().reset_index(name='Avg_Salary')
    grp  = grp.sort_values('Avg_Salary', ascending=False)
    colors = [OB_PALETTE[i % len(OB_PALETTE)] for i in range(len(grp))]
    fig = go.Figure(go.Bar(
        x=grp['Location'], y=grp['Avg_Salary'],
        marker_color=colors,
        text=grp['Avg_Salary'].apply(lambda v: f'€{v/1000:.0f}k'),
        textposition='outside', textfont=dict(color=TEXT, weight='bold'),
        hovertemplate='%{x}: €%{y:,.0f}<extra></extra>',
    ))
    fig.update_layout(title='Salary Distribution by Location',
                      yaxis_title='Average Salary (€)',
                      yaxis_tickprefix='€', yaxis_tickformat=',')
    return fig

def fig_salary_box_grade(d):
    curr = d[~d['Is_Leaver']]
    fig  = go.Figure()
    for i, g in enumerate(GRADE_ORDER):
        sub = curr[curr['Grade'] == g]['Salary'].dropna()
        if sub.empty: continue
        c   = PALETTE[i % len(PALETTE)]
        fig.add_trace(go.Box(
            y=sub, name=g, marker_color=c, line_color=c,
            fillcolor=_rgba(c, 0.16), boxpoints='outliers',
            hovertemplate=f'<b>{g}</b><br>€%{{y:,.0f}}<extra></extra>',
        ))
    fig.update_layout(title='Salary Distribution by Grade',
                      yaxis_title='Annual Salary (€)', showlegend=False,
                      yaxis_tickprefix='€', yaxis_tickformat=',')
    return fig

def fig_salary_vs_perf(d):
    curr = d[~d['Is_Leaver']].dropna(subset=['Salary', 'Overall Performance Rating'])
    fig  = px.scatter(curr, x='Overall Performance Rating', y='Salary',
                      color='Department', symbol='Grade',
                      hover_data={'Employee ID': True, 'Grade': True,
                                  'Department': True, 'Location': True},
                      color_discrete_sequence=PALETTE,
                      labels={'Overall Performance Rating': 'Performance Rating (1–5)',
                              'Salary': 'Salary (€)'})
    fig.update_traces(marker=dict(size=9, opacity=0.8, line=dict(width=0.5, color=BG)))
    fig.update_layout(title='Salary vs Performance Rating',
                      yaxis_tickprefix='€', yaxis_tickformat=',',
                      xaxis=dict(tickvals=[1, 2, 3, 4, 5]))
    return fig

def fig_salary_heatmap(d):
    curr  = d[~d['Is_Leaver']]
    pivot = curr.groupby(['Department', 'Grade'])['Salary'].mean().reset_index()
    pt    = pivot.pivot(index='Department', columns='Grade', values='Salary')
    cols  = [g for g in GRADE_ORDER if g in pt.columns]
    pt    = pt[cols]
    z     = pt.values
    def fmt(v):
        return '' if np.isnan(v) else f'€{v/1000:.0f}k'
    z_txt = [[fmt(v) for v in row] for row in z]
    fig   = go.Figure(go.Heatmap(
        z=z, x=cols, y=pt.index.tolist(),
        colorscale=[[0, '#0d0d14'], [0.5, ACCENT], [1, ACCENT2]],
        text=z_txt, texttemplate='%{text}', textfont=dict(size=12, color=BRIGHT, weight='bold'),
        hovertemplate='%{y} · %{x}<br>Avg Salary: €%{z:,.0f}<extra></extra>',
        showscale=True, colorbar=dict(tickfont=dict(color=MUTED)),
    ))
    fig.update_layout(title='Average Salary Heatmap — Department × Grade',
                      xaxis_tickangle=-20, margin=dict(l=200))
    return fig

def fig_contractor_premium(d):
    curr = d[~d['Is_Leaver']]
    grp  = curr.groupby(['Grade', 'Worker Type'])['Salary'].mean().reset_index()
    grp['rank'] = grp['Grade'].map(GRADE_RANK)
    grp  = grp.sort_values('rank')
    fig  = px.bar(grp, x='Grade', y='Salary', color='Worker Type', barmode='group',
                  color_discrete_map={'Permanent': ACCENT, 'Fixed Term Contract': GREEN,
                                      'Contractor': YELLOW},
                  category_orders={'Grade': GRADE_ORDER},
                  labels={'Salary': 'Avg Salary (€)'},
                  custom_data=['Worker Type'])
    fig.update_traces(hovertemplate='%{x} · %{customdata[0]}<br>€%{y:,.0f}<extra></extra>')
    fig.update_layout(title='Average Salary by Grade & Worker Type',
                      yaxis_tickprefix='€', yaxis_tickformat=',', xaxis_tickangle=-15)
    return fig

# ── Performance ───────────────────────────────────────────────────────────────

def fig_perf_dist(d):
    curr   = d[~d['Is_Leaver']].dropna(subset=['Overall Performance Rating'])
    counts = curr['Overall Performance Rating'].astype(int).value_counts().sort_index().reset_index()
    counts.columns = ['Rating', 'Count']
    cmap = {1: '#f46d6d', 2: '#f49c4b', 3: '#fbbf24', 4: '#86efac', 5: '#43c59e'}
    fig  = go.Figure(go.Bar(
        x=counts['Rating'].astype(str), y=counts['Count'],
        marker_color=[cmap.get(r, ACCENT) for r in counts['Rating']],
        text=counts['Count'], textposition='outside', textfont=dict(color=TEXT, weight='bold'),
        hovertemplate='Rating %{x}: %{y} employees<extra></extra>',
    ))
    fig.update_layout(title='Performance Rating Distribution',
                      xaxis_title='Performance Rating  (1 = Poor → 5 = Outstanding)',
                      yaxis_title='Employees')
    return fig

def fig_perf_by_dept(d):
    curr = d[~d['Is_Leaver']].dropna(subset=['Overall Performance Rating'])
    fig  = go.Figure()
    for i, dept in enumerate(sorted(curr['Department'].unique())):
        sub = curr[curr['Department'] == dept]['Overall Performance Rating']
        c   = PALETTE[i % len(PALETTE)]
        fig.add_trace(go.Box(
            y=sub, name=dept, marker_color=c, line_color=c,
            fillcolor=_rgba(c, 0.16), boxpoints='outliers',
        ))
    fig.update_layout(title='Performance Distribution by Department',
                      yaxis_title='Rating', xaxis_tickangle=-25,
                      yaxis=dict(tickvals=[1, 2, 3, 4, 5]))
    return fig

def fig_perf_by_source(d):
    curr = d[~d['Is_Leaver']].dropna(subset=['Overall Performance Rating', 'Hiring Source'])
    grp  = curr.groupby('Hiring Source')['Overall Performance Rating'].mean().reset_index()
    grp  = grp.sort_values('Overall Performance Rating', ascending=False)
    fig  = go.Figure(go.Bar(
        x=grp['Hiring Source'], y=grp['Overall Performance Rating'],
        marker_color=PALETTE[:len(grp)],
        text=grp['Overall Performance Rating'].round(2),
        textposition='outside', textfont=dict(color=TEXT),
        hovertemplate='%{x}<br>Avg Rating: %{y:.2f}<extra></extra>',
    ))
    fig.update_layout(title='Avg Performance Rating by Hiring Source',
                      yaxis_title='Avg Rating', xaxis_tickangle=-15,
                      yaxis=dict(range=[0, 5.5]))
    return fig

def fig_util_vs_perf(d):
    fee = d[(~d['Is_Leaver']) & (d['Chargeable'] == 'Y') & (d['Utilisation %'] > 0)]
    fee = fee.dropna(subset=['Utilisation %', 'Overall Performance Rating'])
    fig = px.scatter(fee, x='Utilisation %', y='Overall Performance Rating',
                     color='Department', color_discrete_sequence=PALETTE,
                     hover_data={'Employee ID': True, 'Grade': True, 'Salary': True},
                     labels={'Overall Performance Rating': 'Performance Rating (1–5)'})
    fig.add_vline(x=80, line_dash='dash', line_color=MUTED,
                  annotation_text='80% target', annotation_font_color=MUTED,
                  annotation_position='top right')
    fig.add_vline(x=100, line_dash='dash', line_color=RED,
                  annotation_text='100%', annotation_font_color=RED,
                  annotation_position='top right')
    fig.update_traces(marker=dict(size=9, opacity=0.8, line=dict(width=0.5, color=BG)))
    fig.update_layout(title='Utilisation vs Performance (Fee Earners)',
                      yaxis=dict(tickvals=[1, 2, 3, 4, 5]))
    return fig

def fig_low_perf_tenure(d):
    curr  = d[~d['Is_Leaver']].dropna(subset=['Overall Performance Rating', 'Tenure_Years'])
    risk  = curr[curr['Overall Performance Rating'] <= 2].copy()
    risk  = risk.sort_values('Tenure_Years', ascending=False).head(20)
    label = (risk['Employee ID'] + '  ·  ' + risk['Department'] +
             '  (' + risk['Grade'] + ')')
    colors = [RED if x >= 10 else ORANGE for x in risk['Tenure_Years']]
    fig = go.Figure(go.Bar(
        x=risk['Tenure_Years'], y=label, orientation='h',
        marker_color=colors,
        text=risk['Tenure_Years'].round(1).astype(str) + ' yrs',
        textposition='outside', textfont=dict(color=TEXT, size=10),
        hovertemplate='%{y}<br>Tenure: %{x:.1f} yrs<extra></extra>',
    ))
    fig.update_layout(title='Low Performers (Rating ≤ 2) — Longest Tenured · Flight Risk / Capability Flag',
                      xaxis_title='Tenure (Years)', yaxis_title='', margin=dict(l=320))
    return fig

# ── Utilisation ────────────────────────────────────────────────────────────────

def fig_util_hist(d):
    fee = d[(~d['Is_Leaver']) & (d['Chargeable'] == 'Y') & (d['Utilisation %'] > 0)]
    # Explicit 10-point bins so each band renders as a distinct separated bar
    bins   = list(range(0, 121, 10))
    labels = [f'{b}–{b+10}%' for b in bins[:-1]]
    banded = pd.cut(fee['Utilisation %'], bins=bins, labels=labels, right=False, include_lowest=True)
    counts = banded.value_counts().reindex(labels, fill_value=0).reset_index()
    counts.columns = ['Band', 'Count']
    counts = counts[counts['Count'] > 0]
    fig = go.Figure(go.Bar(
        x=counts['Band'], y=counts['Count'],
        marker_color=ACCENT, opacity=0.9,
        text=counts['Count'], textposition='outside', textfont=dict(color=TEXT, weight='bold'),
        hovertemplate='%{x}: %{y} employees<extra></extra>',
    ))
    # Add reference lines — with categorical axis use shapes anchored to category positions
    cats = counts['Band'].tolist()
    def _cat_x(threshold):
        # Find the category index where the band starts at or just before the threshold
        for i, label in enumerate(cats):
            low = int(label.split('–')[0])
            high = int(label.split('–')[1].rstrip('%'))
            if low <= threshold <= high:
                frac = (threshold - low) / (high - low)
                return i + frac - 0.5
        return None
    x80  = _cat_x(80)
    x100 = _cat_x(100)
    if x80 is not None:
        fig.add_vline(x=x80,  line_dash='dash', line_color=YELLOW,
                      annotation_text='80% target', annotation_font_color=YELLOW,
                      annotation_position='top right')
    if x100 is not None:
        fig.add_vline(x=x100, line_dash='dash', line_color=RED,
                      annotation_text='Overutilised', annotation_font_color=RED,
                      annotation_position='top right')
    fig.update_layout(title='Utilisation Distribution — Chargeable Fee Earners',
                      xaxis_title='Utilisation Band', yaxis_title='Employees',
                      bargap=0.15)
    return fig

def fig_util_by_dept(d):
    fee = d[(~d['Is_Leaver']) & (d['Chargeable'] == 'Y') & (d['Utilisation %'] > 0)]
    fig = go.Figure()
    for i, dept in enumerate(sorted(fee['Department'].unique())):
        sub = fee[fee['Department'] == dept]['Utilisation %']
        c   = PALETTE[i % len(PALETTE)]
        fig.add_trace(go.Box(
            y=sub, name=dept, marker_color=c, line_color=c,
            fillcolor=_rgba(c, 0.16), boxpoints='outliers',
        ))
    fig.add_hline(y=100, line_dash='dash', line_color=RED,
                  annotation_text='100%', annotation_font_color=RED)
    fig.add_hline(y=80,  line_dash='dot',  line_color=YELLOW,
                  annotation_text='80% target', annotation_font_color=YELLOW)
    fig.update_layout(title='Utilisation by Department', yaxis_title='Utilisation %',
                      xaxis_tickangle=-20)
    return fig

def fig_burnout_risk(d):
    fee = d[(~d['Is_Leaver']) & (d['Utilisation %'] >= 95)].copy()
    if fee.empty:
        fig = go.Figure()
        fig.update_layout(title='No employees at ≥95% utilisation in current selection')
        return fig
    fee    = fee.sort_values('Utilisation %', ascending=True)
    label  = fee['Employee ID'] + '  ·  ' + fee['Department'] + '  (' + fee['Grade'] + ')'
    colors = [RED if x >= 100 else ORANGE for x in fee['Utilisation %']]
    fig = go.Figure(go.Bar(
        x=fee['Utilisation %'], y=label, orientation='h',
        marker_color=colors,
        text=fee['Utilisation %'].round(1).astype(str) + '%',
        textposition='outside', textfont=dict(color=TEXT, size=10),
        hovertemplate='%{y}<br>Utilisation: %{x:.1f}%<extra></extra>',
    ))
    fig.add_vline(x=100, line_dash='dash', line_color=RED)
    fig.update_layout(title='Burnout Risk — Employees at ≥95% Utilisation',
                      xaxis_title='Utilisation %', yaxis_title='', margin=dict(l=300))
    return fig

def fig_util_grade_box(d):
    fee = d[(~d['Is_Leaver']) & (d['Chargeable'] == 'Y') & (d['Utilisation %'] > 0)]
    fig = go.Figure()
    for i, g in enumerate(GRADE_ORDER):
        sub = fee[fee['Grade'] == g]['Utilisation %']
        if sub.empty: continue
        c   = PALETTE[i % len(PALETTE)]
        fig.add_trace(go.Box(
            y=sub, name=g, marker_color=c, line_color=c,
            fillcolor=_rgba(c, 0.16), boxpoints='outliers',
        ))
    fig.add_hline(y=80,  line_dash='dot',  line_color=YELLOW)
    fig.add_hline(y=100, line_dash='dash', line_color=RED)
    fig.update_layout(title='Utilisation Distribution by Grade', yaxis_title='Utilisation %')
    return fig

# ── Attrition ──────────────────────────────────────────────────────────────────

def fig_attrition_reasons(d):
    def _short(r):
        if r.startswith('Resignation'):
            parts = r.split(' - ', 1)
            return parts[1].strip() if len(parts) > 1 else r
        return r
    lv = d[d['Is_Leaver']].copy()
    lv['Leaving Reason'] = lv['Leaving Reason'].fillna('Unknown')
    counts = lv['Leaving Reason'].value_counts().reset_index()
    counts.columns = ['Reason', 'n']
    counts['Reason'] = counts['Reason'].apply(_short)
    counts = counts.sort_values('n', ascending=True)
    colors = [OB_PALETTE[i % len(OB_PALETTE)] for i in range(len(counts))]
    fig = go.Figure(go.Bar(
        x=counts['n'], y=counts['Reason'], orientation='h',
        marker_color=colors,
        text=counts['n'], textposition='outside', textfont=dict(color=TEXT, weight='bold'),
        hovertemplate='%{y}: %{x} leavers<extra></extra>',
    ))
    fig.update_layout(title='Leavers by Reason', xaxis_title='', yaxis_title='Reason',
                      margin=dict(l=180))
    fig.update_yaxes(tickfont=dict(color=TEXT, size=12, weight='bold'))
    return fig

def fig_attrition_rate_dept(d):
    total  = d.groupby('Department').size().reset_index(name='Total')
    left   = d[d['Is_Leaver']].groupby('Department').size().reset_index(name='Leavers')
    merged = total.merge(left, on='Department', how='left').fillna({'Leavers': 0})
    merged['Rate'] = (merged['Leavers'] / merged['Total'] * 100).round(1)
    merged = merged.sort_values('Rate', ascending=True)
    colors = [RED if r > 20 else YELLOW if r > 12 else GREEN for r in merged['Rate']]
    fig = go.Figure(go.Bar(
        x=merged['Rate'], y=merged['Department'], orientation='h',
        marker_color=colors,
        text=merged['Rate'].astype(str) + '%',
        textposition='outside', textfont=dict(color=TEXT),
        hovertemplate='%{y}: %{x}% attrition<extra></extra>',
    ))
    fig.update_layout(title='Attrition Rate by Department',
                      xaxis_title='Attrition Rate (%)', yaxis_title='', margin=dict(l=200))
    return fig

def fig_attrition_rate_grade(d):
    total  = d.groupby('Grade').size().reset_index(name='Total')
    left   = d[d['Is_Leaver']].groupby('Grade').size().reset_index(name='Leavers')
    merged = total.merge(left, on='Grade', how='left').fillna({'Leavers': 0})
    merged['Rate']       = (merged['Leavers'] / merged['Total'] * 100).round(1)
    merged['Grade_Rank'] = merged['Grade'].map(GRADE_RANK)
    merged = merged.sort_values('Grade_Rank')
    fig = px.bar(merged, x='Grade', y='Rate', color='Rate',
                 color_continuous_scale=[[0, GREEN], [0.4, YELLOW], [1, RED]],
                 text='Rate', category_orders={'Grade': GRADE_ORDER},
                 labels={'Rate': 'Attrition Rate (%)'})
    fig.update_traces(texttemplate='%{text}%', textposition='outside', textfont_color=TEXT)
    fig.update_layout(title='Attrition Rate by Grade', coloraxis_showscale=False,
                      yaxis_title='Attrition Rate (%)')
    return fig

def fig_tenure_at_leaving(d):
    lv = d[d['Is_Leaver']].dropna(subset=['Tenure_at_Leave']).copy()
    lv['Leaving Reason'] = lv['Leaving Reason'].fillna('Unknown')
    fig = px.histogram(lv, x='Tenure_at_Leave', nbins=15,
                       color='Leaving Reason', barmode='stack',
                       color_discrete_sequence=PALETTE,
                       labels={'Tenure_at_Leave': 'Years of Service at Leaving'})
    fig.update_layout(title='Tenure at Point of Leaving',
                      xaxis_title='Years of Service', yaxis_title='Leavers')
    return fig

def fig_attrition_timeline(d):
    lv = d[d['Is_Leaver'] & d['Leaver Date'].notna()].copy()
    if lv.empty:
        fig = go.Figure()
        fig.update_layout(title='No leaver data in selection')
        return fig
    qt = lv.groupby('Leave_Quarter').size().reset_index(name='n')
    qt = qt[qt['Leave_Quarter'] != 'NaT'].sort_values('Leave_Quarter')
    fig = go.Figure(go.Bar(
        x=qt['Leave_Quarter'], y=qt['n'], marker_color=ACCENT,
        text=qt['n'], textposition='outside', textfont=dict(color=TEXT),
        hovertemplate='%{x}: %{y} leavers<extra></extra>',
    ))
    fig.update_layout(title='Quarterly Leaver Trend',
                      xaxis_title='Quarter', yaxis_title='Leavers',
                      xaxis_tickangle=-30)
    return fig

def fig_attrition_yearly(d):
    lv = d[d['Is_Leaver'] & d['Leaver Date'].notna()].copy()
    if lv.empty:
        fig = go.Figure()
        fig.update_layout(title='No leaver data in selection')
        return fig
    lv['Leave_Year'] = lv['Leaver Date'].dt.year.astype('Int64')
    yt = lv.groupby('Leave_Year').size().reset_index(name='n')
    yt = yt.dropna().sort_values('Leave_Year')
    yt['Leave_Year'] = yt['Leave_Year'].astype(int).astype(str)
    fig = go.Figure(go.Bar(
        x=yt['Leave_Year'], y=yt['n'],
        marker_color=[ACCENT if i % 2 == 0 else BLUE for i in range(len(yt))],
        text=yt['n'], textposition='outside', textfont=dict(color=TEXT),
        hovertemplate='%{x}: %{y} leavers<extra></extra>',
    ))
    fig.update_layout(title='Yearly Leaver Trend',
                      xaxis_title='Year', yaxis_title='Leavers',
                      xaxis=dict(type='category'))
    return fig

# ── Promotion & Tenure ────────────────────────────────────────────────────────

def fig_tenure_by_dept(d):
    curr = d[~d['Is_Leaver']]
    fig  = go.Figure()
    for i, dept in enumerate(sorted(curr['Department'].unique())):
        sub = curr[curr['Department'] == dept]['Tenure_Years']
        c   = PALETTE[i % len(PALETTE)]
        fig.add_trace(go.Box(
            y=sub, name=dept, marker_color=c, line_color=c,
            fillcolor=_rgba(c, 0.16), boxpoints='outliers',
        ))
    fig.update_layout(title='Tenure Distribution by Department',
                      yaxis_title='Years', xaxis_tickangle=-20)
    return fig

def fig_promo_velocity(d):
    curr = d[~d['Is_Leaver']].dropna(subset=['Yrs_Since_Promo'])
    fig  = go.Figure()
    for i, g in enumerate(GRADE_ORDER):
        sub = curr[curr['Grade'] == g]['Yrs_Since_Promo']
        if sub.empty: continue
        c = PALETTE[i % len(PALETTE)]
        fig.add_trace(go.Box(
            y=sub, name=g, marker_color=c, line_color=c,
            fillcolor=_rgba(c, 0.16), boxpoints='outliers',
        ))
    fig.add_hline(y=3, line_dash='dot', line_color=YELLOW,
                  annotation_text='3-yr mark', annotation_font_color=YELLOW)
    fig.update_layout(title='Years Since Last Promotion by Grade',
                      yaxis_title='Years Since Promotion')
    return fig

def fig_promotion_history(d):
    curr   = d[~d['Is_Leaver']]
    result = curr.groupby('Department').apply(
        lambda x: pd.Series({
            'Never Promoted': int((~x['Ever_Promoted']).sum()),
            'Ever Promoted':  int(x['Ever_Promoted'].sum()),
        })
    ).reset_index()
    melted = result.melt(id_vars='Department', var_name='Status', value_name='n')
    fig = px.bar(melted, x='Department', y='n', color='Status', barmode='stack',
                 color_discrete_map={'Never Promoted': ORANGE, 'Ever Promoted': ACCENT},
                 labels={'n': 'Employees'})
    fig.update_layout(title='Promotion History by Department', xaxis_tickangle=-20)
    return fig

# ── Hiring Pipeline ────────────────────────────────────────────────────────────

def fig_hiring_source_donut(d):
    curr   = d[~d['Is_Leaver']]
    counts = curr['Hiring Source'].value_counts()
    fig = go.Figure(go.Pie(
        labels=counts.index, values=counts.values, hole=0.58,
        marker=dict(colors=PALETTE, line=dict(color=BG, width=2)),
        textfont=dict(color=TEXT, size=11),
        hovertemplate='%{label}: %{value} (%{percent})<extra></extra>',
    ))
    fig.update_layout(title='Hiring Source Distribution',
                      legend=dict(orientation='v', yanchor='middle', y=0.5,
                                  xanchor='left', x=1.02))
    return fig

def fig_hiring_source_bar(d):
    curr   = d[~d['Is_Leaver']]
    counts = curr['Hiring Source'].value_counts().reset_index()
    counts.columns = ['Source', 'n']
    counts = counts.sort_values('n', ascending=False)
    colors = [OB_PALETTE[i % len(OB_PALETTE)] for i in range(len(counts))]
    fig = go.Figure(go.Bar(
        x=counts['Source'], y=counts['n'],
        marker_color=colors,
        text=counts['n'], textposition='outside', textfont=dict(color=TEXT, weight='bold'),
        hovertemplate='%{x}: %{y} hires<extra></extra>',
    ))
    fig.update_layout(title='Hiring Source Distribution',
                      xaxis_title='', yaxis_title='Number of Hires',
                      xaxis_tickangle=-15)
    return fig

def fig_hiring_trend(d):
    by_yr = d.groupby('Hire_Year').size().reset_index(name='Hires')
    by_yr = by_yr.dropna().sort_values('Hire_Year')
    by_yr['Hire_Year'] = by_yr['Hire_Year'].astype(int)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=by_yr['Hire_Year'], y=by_yr['Hires'],
        mode='lines+markers+text',
        line=dict(color=ACCENT, width=2.5),
        marker=dict(size=9, color=ACCENT, line=dict(width=1.5, color=BG)),
        text=by_yr['Hires'],
        textposition='top center',
        textfont=dict(color=TEXT, size=11),
        fill='tozeroy', fillcolor=_rgba(ACCENT, 0.09),
        hovertemplate='%{x}: %{y} hires<extra></extra>',
    ))
    fig.update_layout(title='Number of Hires per Year',
                      xaxis_title='Year', yaxis_title='Employees Hired',
                      xaxis=dict(tickformat='d'))
    return fig

def fig_source_tenure(d):
    curr = d[~d['Is_Leaver']].dropna(subset=['Hiring Source', 'Tenure_Years'])
    grp  = curr.groupby('Hiring Source')['Tenure_Years'].mean().reset_index()
    grp  = grp.sort_values('Tenure_Years', ascending=False)
    fig = go.Figure(go.Bar(
        x=grp['Hiring Source'], y=grp['Tenure_Years'],
        marker_color=PALETTE[:len(grp)],
        text=grp['Tenure_Years'].round(1),
        textposition='outside', textfont=dict(color=TEXT),
        hovertemplate='%{x}: %{y:.1f} yrs avg tenure<extra></extra>',
    ))
    fig.update_layout(title='Average Tenure by Hiring Source',
                      yaxis_title='Avg Tenure (Years)', xaxis_tickangle=-15)
    return fig

def fig_source_by_dept(d):
    curr = d[~d['Is_Leaver']]
    grp  = curr.groupby(['Department', 'Hiring Source']).size().reset_index(name='n')
    fig  = px.bar(grp, x='Department', y='n', color='Hiring Source',
                  barmode='stack', color_discrete_sequence=PALETTE,
                  labels={'n': 'Employees', 'Hiring Source': 'Source'})
    fig.update_layout(title='Hiring Source Mix by Department', xaxis_tickangle=-20)
    return fig

def fig_source_perf(d):
    curr = d[~d['Is_Leaver']].dropna(subset=['Hiring Source', 'Overall Performance Rating'])
    grp  = curr.groupby(['Hiring Source', 'Overall Performance Rating']).size().reset_index(name='n')
    grp['Rating'] = grp['Overall Performance Rating'].astype(int).astype(str)
    fig = px.bar(grp, x='Hiring Source', y='n', color='Rating', barmode='stack',
                 color_discrete_map={'1': RED, '2': ORANGE, '3': YELLOW, '4': GREEN, '5': TEAL},
                 labels={'n': 'Employees', 'Rating': 'Perf Rating'},
                 category_orders={'Rating': ['1', '2', '3', '4', '5']})
    fig.update_layout(title='Performance Profile by Hiring Source', xaxis_tickangle=-15)
    return fig

# ═══════════════════════════════════════════════════════════════════════════════
#  PANEL RENDERER  (called by callback — one function, all tabs)
# ═══════════════════════════════════════════════════════════════════════════════

TAB_VALUES = ['workforce', 'compensation', 'performance', 'utilisation', 'attrition', 'hiring']

_PANEL_STYLE = {'padding': '28px 40px', 'backgroundColor': BG, 'minHeight': '80vh'}

def _render_panel(tab, d):
    H = 390

    def row2(a, b, h=H):
        return html.Div([
            html.Div(_card(_G(a)), style={'minWidth': 0}),
            html.Div(_card(_G(b)), style={'minWidth': 0}),
        ], style={'display': 'grid', 'gridTemplateColumns': '1fr 1fr',
                  'gap': '16px', 'marginBottom': '16px', 'height': f'{h}px'})

    def row3(a, b, c, h=H):
        return html.Div([
            html.Div(_card(_G(a)), style={'minWidth': 0}),
            html.Div(_card(_G(b)), style={'minWidth': 0}),
            html.Div(_card(_G(c)), style={'minWidth': 0}),
        ], style={'display': 'grid', 'gridTemplateColumns': '1fr 1fr 1fr',
                  'gap': '16px', 'marginBottom': '16px', 'height': f'{h}px'})

    def row1(a, h=H):
        return html.Div(
            html.Div(_card(_G(a)), style={'minWidth': 0, 'height': f'{h}px'}),
            style={'marginBottom': '16px'})

    def subtitle(text):
        return html.P(text, style={'color': MUTED, 'fontSize': '13px',
                                   'margin': '0 0 18px 0'})

    try:
        if tab == 'workforce':
            return html.Div([
                subtitle('Headcount composition, grade structure, and office footprint.'),
                row2(fig_headcount_dept(d), fig_grade_pyramid(d)),
                row2(fig_worker_type_donut(d), fig_location_donut(d)),
            ])

        if tab == 'compensation':
            return html.Div([
                subtitle('Salary benchmarks across grades and locations, with a full department × grade breakdown.'),
                row2(fig_avg_salary_grade(d), fig_salary_by_location(d)),
                row1(fig_salary_heatmap(d), h=450),
            ])

        if tab == 'performance':
            return html.Div([
                subtitle('Overall performance rating distribution across current employees.'),
                row1(fig_perf_dist(d)),
            ])

        if tab == 'utilisation':
            return html.Div([
                subtitle('Chargeable fee earner utilisation — distribution and grade-level breakdown.'),
                row2(fig_util_hist(d), fig_util_grade_box(d)),
            ])

        if tab == 'attrition':
            return html.Div([
                subtitle('Leaver analysis — reasons for leaving and annual trend.'),
                row2(fig_attrition_reasons(d), fig_attrition_yearly(d)),
            ])

        if tab == 'hiring':
            return html.Div([
                subtitle('Hiring channel volumes and annual recruitment trend.'),
                row2(fig_hiring_source_bar(d), fig_hiring_trend(d)),
            ])

    except Exception:
        import traceback
        return html.Pre(traceback.format_exc(),
                        style={'color': RED, 'padding': '20px',
                               'fontSize': '11px', 'whiteSpace': 'pre-wrap'})

    return html.Div()


# ═══════════════════════════════════════════════════════════════════════════════
#  APP + LAYOUT
# ═══════════════════════════════════════════════════════════════════════════════

app = dash.Dash(__name__, suppress_callback_exceptions=False)
app.title = 'HR Analytics · Osborne Clarke'

_TAB = dict(
    style=dict(
        backgroundColor=SURFACE, color=MUTED,
        border=f'1px solid {BORDER}', borderBottom='none',
        padding='11px 22px', fontWeight='500', fontSize='13px',
    ),
    selected_style=dict(
        backgroundColor=CARD, color=BRIGHT,
        border=f'1px solid {BORDER}', borderBottom='none',
        borderTop=f'3px solid {ACCENT}',
        padding='11px 22px', fontWeight='600', fontSize='13px',
    ),
)

_LABEL_STYLE = {
    'color': MUTED, 'fontSize': '9px', 'letterSpacing': '.1em',
    'fontWeight': '700', 'marginBottom': '5px', 'display': 'block',
    'textTransform': 'uppercase',
}

app.layout = html.Div([

    # ── Header: branding (left) + filters (right) ────────────────────────────
    html.Div([

        # Left — OC branding
        html.Div([
            html.Div([
                html.Span('OC', style={
                    'fontSize': '26px', 'fontWeight': '900', 'color': ACCENT,
                    'letterSpacing': '-.03em', 'marginRight': '12px',
                }),
                html.Span('|', style={'color': BORDER, 'fontSize': '20px',
                                      'marginRight': '12px'}),
                html.Div([
                    html.Div('HR Analytics Dashboard', style={
                        'color': BRIGHT, 'fontSize': '18px', 'fontWeight': '700',
                        'letterSpacing': '-.02em', 'lineHeight': '1.1',
                    }),
                    html.Div('People Insights  ·  Workforce Intelligence  ·  Talent Strategy',
                             style={'color': MUTED, 'fontSize': '11px', 'marginTop': '3px'}),
                ]),
            ], style={'display': 'flex', 'alignItems': 'center'}),
        ]),

        # Right — filters
        html.Div([
            html.Div([
                html.Label('DEPARTMENT', style=_LABEL_STYLE),
                dcc.Dropdown(
                    id='f-dept',
                    options=[{'label': o, 'value': o} for o in DEPARTMENTS],
                    multi=True, placeholder='All departments',
                    style={'minWidth': '190px', 'fontSize': '12px'},
                ),
            ]),
            html.Div([
                html.Label('LOCATION', style=_LABEL_STYLE),
                dcc.Dropdown(
                    id='f-loc',
                    options=[{'label': o, 'value': o} for o in LOCATIONS],
                    multi=True, placeholder='All locations',
                    style={'minWidth': '150px', 'fontSize': '12px'},
                ),
            ]),
            html.Div([
                html.Label('WORKER TYPE', style=_LABEL_STYLE),
                dcc.Dropdown(
                    id='f-wtype',
                    options=[{'label': o, 'value': o} for o in WORKER_TYPES],
                    multi=True, placeholder='All types',
                    style={'minWidth': '160px', 'fontSize': '12px'},
                ),
            ]),
            html.Div([
                html.Label('GRADE', style=_LABEL_STYLE),
                dcc.Dropdown(
                    id='f-grade',
                    options=[{'label': g, 'value': g} for g in GRADE_ORDER],
                    multi=True, placeholder='All grades',
                    style={'minWidth': '160px', 'fontSize': '12px'},
                ),
            ]),
        ], style={
            'display': 'flex', 'gap': '12px', 'alignItems': 'flex-end',
        }),

    ], style={
        'background': f'linear-gradient(135deg, #1a1008 0%, {BG} 60%)',
        'padding': '18px 40px',
        'borderBottom': f'1px solid {BORDER}',
        'display': 'flex',
        'justifyContent': 'space-between',
        'alignItems': 'flex-end',
        'gap': '24px',
    }),

    # ── Key Metrics ───────────────────────────────────────────────────────────
    html.Div(id='kpi-row'),

    # ── Tabs — each Tab owns its content div so Dash CSS-toggles it natively ──
    dcc.Tabs(id='tabs', value='workforce',
             style={'backgroundColor': SURFACE},
             children=[
        dcc.Tab(label='Workforce',       value='workforce',
                children=html.Div(id='panel-workforce',    style=_PANEL_STYLE), **_TAB),
        dcc.Tab(label='Compensation',    value='compensation',
                children=html.Div(id='panel-compensation', style=_PANEL_STYLE), **_TAB),
        dcc.Tab(label='Performance',     value='performance',
                children=html.Div(id='panel-performance',  style=_PANEL_STYLE), **_TAB),
        dcc.Tab(label='Utilisation',     value='utilisation',
                children=html.Div(id='panel-utilisation',  style=_PANEL_STYLE), **_TAB),
        dcc.Tab(label='Leavers',          value='attrition',
                children=html.Div(id='panel-attrition',    style=_PANEL_STYLE), **_TAB),
        dcc.Tab(label='Recruitment',     value='hiring',
                children=html.Div(id='panel-hiring',       style=_PANEL_STYLE), **_TAB),
    ]),

], style={
    'backgroundColor': BG, 'minHeight': '100vh',
    'fontFamily': 'Segoe UI, system-ui, sans-serif', 'color': TEXT,
})

# ═══════════════════════════════════════════════════════════════════════════════
#  CALLBACKS
# ═══════════════════════════════════════════════════════════════════════════════

INPUTS = [
    Input('f-dept',  'value'),
    Input('f-loc',   'value'),
    Input('f-wtype', 'value'),
    Input('f-grade', 'value'),
]

@app.callback(Output('kpi-row', 'children'), INPUTS)
def cb_kpis(dept, loc, wtype, grade):
    return _kpi_row(_filter(dept, loc, wtype, grade))

# One output per panel. Dash CSS-toggles which panel is visible when tabs are
# clicked — no callback needed for that. This callback only populates the
# panel that just became active, leaving all others as dash.no_update.
@app.callback(
    [Output(f'panel-{t}', 'children') for t in TAB_VALUES],
    [Input('tabs', 'value')] + INPUTS,
)
def cb_panels(active_tab, dept, loc, wtype, grade):
    d       = _filter(dept, loc, wtype, grade)
    outputs = [dash.no_update] * len(TAB_VALUES)
    if active_tab in TAB_VALUES:
        outputs[TAB_VALUES.index(active_tab)] = _render_panel(active_tab, d)
    return outputs

# ═══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

server = app.server  # exposed for gunicorn (Render deployment)

if __name__ == '__main__':
    print('\n  Osborne Clarke — HR Analytics Dashboard')
    print('  Open:  http://127.0.0.1:8050\n')
    app.run(debug=False, port=8050)
