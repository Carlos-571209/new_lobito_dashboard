import streamlit as st
import numpy as np
import numpy_financial as npf
import plotly.graph_objects as go

# 1. Page Configuration
st.set_page_config(page_title="Lobito Refinery Dashboard", layout="wide", initial_sidebar_state="expanded")

# 2. Sidebar: Inputs
st.sidebar.header("Macroeconomic Inputs (WACC)")
rf = st.sidebar.slider("US 10-Year Treasury Yield (%)", 0.0, 10.0, 4.30, 0.1) / 100
beta = st.sidebar.slider("Refining Industry Beta", 0.5, 2.0, 1.10, 0.01)
erp = st.sidebar.slider("Equity Risk Premium (%)", 0.0, 10.0, 5.50, 0.1) / 100
crp = st.sidebar.slider("Angola Country Risk Premium (%)", 0.0, 15.0, 7.20, 0.1) / 100

st.sidebar.divider()

st.sidebar.header("Financing Stress Test")
# New Slider: Interest Rate Stress
live_cost_of_debt = st.sidebar.slider("Cost of Debt (Interest Rate %)", 3.0, 12.0, 5.0, 0.25) / 100

st.sidebar.header("Project Stress Tests")
capex_stress = st.sidebar.slider("CAPEX Overrun/Savings (%)", -30, 50, 0, 1) / 100
rev_stress = st.sidebar.slider("Refining Margin Stress (%)", -30, 30, 0, 1) / 100

# 3. Base Project Parameters
base_capex = 4305.8
base_rev = 11050.0
base_opex = 10260.0

# Apply Stress Tests
live_capex = base_capex * (1 + capex_stress)
live_rev = base_rev * (1 + rev_stress)

debt_ratio = 0.70
debt_term = 15
tax_rate = 0.25
tax_holiday = 15

# Calculate WACC based on LIVE cost of debt
cost_of_equity = rf + (beta * erp) + crp
wacc = ((1 - debt_ratio) * cost_of_equity) + (debt_ratio * live_cost_of_debt)

# 4. Cash Flow Timeline Array Generation (2025-2056)
years = np.arange(2025, 2057)
n_years = len(years)

capex_schedule = np.zeros(n_years)
capex_schedule[0], capex_schedule[1], capex_schedule[2] = live_capex*0.20, live_capex*0.40, live_capex*0.40

capacity = np.zeros(n_years)
capacity[3], capacity[4], capacity[5:] = 0.90, 0.95, 1.00 

revenues = capacity * live_rev
opex = capacity * base_opex
ebitda = revenues - opex

depreciation = np.zeros(n_years)
depreciation[3:3+20] = live_capex / 20

# Debt Schedule based on LIVE cost of debt
total_debt = live_capex * debt_ratio
pmt = total_debt * (live_cost_of_debt * (1 + live_cost_of_debt)**debt_term) / ((1 + live_cost_of_debt)**debt_term - 1)

debt_service = np.zeros(n_years)
interest = np.zeros(n_years)
balance = total_debt
for i in range(n_years):
    if i >= 3 and i < (3 + debt_term):
        interest[i] = balance * live_cost_of_debt
        debt_service[i] = pmt
        balance -= (pmt - interest[i])

# Tax & CFADS
ebt = ebitda - depreciation - interest
taxes = np.zeros(n_years)
for i in range(n_years):
    if i >= (3 + tax_holiday) and ebt[i] > 0:
        taxes[i] = ebt[i] * tax_rate

cfads = ebitda - taxes
fcff = ebitda - capex_schedule - taxes

# 5. Metrics
project_irr = npf.irr(fcff)
project_npv = npf.npv(wacc, fcff) 

# Equity IRR (FIRR)
equity_outflow = capex_schedule * (1 - debt_ratio)
equity_inflow = (ebitda - taxes) - debt_service
fcf_equity = equity_inflow - equity_outflow
equity_irr = npf.irr(fcf_equity)

# 6. Dashboard Interface
st.title("Lobito Refinery: Board Presentation Dashboard")

m1, m2, m3, m4 = st.columns(4)
m1.metric("WACC", f"{wacc*100:.2f}%")
m2.metric("Project IRR (Unlevered)", f"{project_irr*100:.2f}%")
m3.metric("Equity IRR (FIRR)", f"{equity_irr*100:.2f}%", f"{equity_irr-project_irr:+.2%}")
m4.metric("NPV (MM USD)", f"${project_npv:,.1f}")

st.divider()

# 7. Visualizations
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Leverage Impact Analysis")
    st.write("Visualizing the spread between Project Return and Equity Return")
    irr_labels = ['Project IRR', 'Equity IRR (FIRR)', 'Cost of Debt']
    irr_values = [project_irr*100, equity_irr*100, live_cost_of_debt*100]
    fig_irr = go.Figure(data=[go.Bar(x=irr_labels, y=irr_values, marker_color=['#1F77B4', '#FF7F0E', '#D62728'])])
    fig_irr.update_layout(yaxis_title="Rate (%)", margin=dict(t=20))
    st.plotly_chart(fig_irr, use_container_width=True)

with col_right:
    st.subheader("FIRR Sensitivity to Interest Rates")
    rates = np.linspace(0.04, 0.10, 7)
    firr_sens = []
    for r in rates:
        # Simplified sensitivity for visual demonstration
        p = total_debt * (r * (1 + r)**debt_term) / ((1 + r)**debt_term - 1)
        sens_inflow = (ebitda - taxes) - p
        firr_sens.append(npf.irr(sens_inflow - equity_outflow) * 100)
    
    fig_sens = go.Figure()
    fig_sens.add_trace(go.Scatter(x=rates*100, y=firr_sens, mode='lines+markers', line=dict(color='#FF7F0E')))
    fig_sens.update_layout(xaxis_title="Interest Rate (%)", yaxis_title="Equity IRR (%)")
    st.plotly_chart(fig_sens, use_container_width=True)