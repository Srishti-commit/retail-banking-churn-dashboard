import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

st.set_page_config(page_title="Retail Banking | Churn Intelligence", page_icon="📊", layout="wide")

# ---------- Theme ----------
NAVY = "#14263D"
TEAL = "#1C8C82"
GOLD = "#D9A441"
PALE = "#F3F6F8"

st.markdown("""
<style>
    .stApp {background:#F7F9FB;}
    [data-testid="stSidebar"] {background:#14263D;}
    [data-testid="stSidebar"] * {color:#F4F7FA !important;}
    h1,h2,h3 {color:#14263D;}
    div[data-testid="stMetric"] {background:white;border:1px solid #E5EAF0;padding:16px;border-radius:12px;}
    .hero {background:linear-gradient(110deg,#14263D,#24566A);padding:26px 30px;border-radius:16px;color:white;margin-bottom:18px;}
    .hero h1 {color:white;margin:0;font-size:2rem;}
    .hero p {color:#DDE8EF;margin:8px 0 0 0;}
    .note {background:#EEF5F5;border-left:4px solid #1C8C82;padding:12px 15px;border-radius:6px;color:#233746;}
    .small-muted {color:#667788;font-size:0.88rem;}
</style>
""", unsafe_allow_html=True)

st.sidebar.markdown("## CHURN INTELLIGENCE")
st.sidebar.caption("Retail Banking · Customer Analytics")
page = st.sidebar.radio("Navigate", [
    "Executive overview", "01 · Data exploration", "02 · Churn analysis",
    "03 · Model performance", "04 · Risk segmentation",
    "05 · Customer explorer", "06 · Retention simulator"
])
st.sidebar.divider()
st.sidebar.caption("Use the filters on each page to interact with the analysis.")

@st.cache_data(show_spinner=False)
def load_data(file):
    if file is None:
        path = Path(__file__).parent / "scored_customer_predictions.xlsx"
        if not path.exists():
            return None
        data = pd.read_excel(path)
    else:
        data = pd.read_excel(file)
    # Remove completely empty export artefacts
    data = data.dropna(axis=1, how="all")
    return data

uploaded = st.sidebar.file_uploader("Upload / replace customer dataset", type=["xlsx", "csv"])
if uploaded:
    raw = pd.read_csv(uploaded) if uploaded.name.lower().endswith(".csv") else load_data(uploaded)
else:
    raw = load_data(None)

if raw is None:
    st.title("Customer Churn Intelligence")
    st.warning("Upload the scored_customer_predictions.xlsx file to begin.")
    st.stop()

df = raw.copy()
required = ["Exited"]
missing_required = [c for c in required if c not in df.columns]
if missing_required:
    st.error(f"Dataset is missing required column(s): {missing_required}. Expected an Exited target column.")
    st.stop()

# Standardize target and derived fields where possible
df["Exited"] = pd.to_numeric(df["Exited"], errors="coerce")
df = df[df["Exited"].isin([0,1])].copy()
for col in ["churn_probability", "Balance", "Age", "CreditScore", "Tenure", "NumOfProducts",
            "EstimatedSalary", "monthly_transaction_count", "average_transaction_value",
            "support_tickets_count", "resolved_tickets_ratio", "satisfaction_score"]:
    if col in df:
        df[col] = pd.to_numeric(df[col], errors="coerce")
if "age_group" not in df and "Age" in df:
    df["age_group"] = pd.cut(df["Age"], [0,30,40,50,120],
        labels=["Young Adults (18–30)","Adults (31–40)","Middle-Aged Adults (41–50)","Senior Adults (51+)"])
if "occupation_grouped" not in df and "occupation" in df:
    def group_occ(v):
        s = str(v).lower()
        if any(x in s for x in ["professional","professor","lawyer","engineer","doctor"]): return "Professional"
        if any(x in s for x in ["healthcare","health","education","teacher","nurse"]): return "Healthcare & Education"
        if any(x in s for x in ["business","finance","manager","accountant","analyst"]): return "Business & Finance"
        return "Skilled Trades & Services"
    df["occupation_grouped"] = df["occupation"].map(group_occ)

n = len(df)
churners = int(df["Exited"].sum())
churn_rate = df["Exited"].mean()
has_score = "churn_probability" in df.columns and df["churn_probability"].notna().any()
money = lambda x: f"₹{x:,.0f}"

def hero(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def kpis(items):
    cols = st.columns(len(items))
    for c, (label, value, helptext) in zip(cols, items):
        c.metric(label, value, help=helptext)

def filtered_data(data, key="filter"):
    with st.expander("Filter this view", expanded=True):
        cols = st.columns(3)
        out = data.copy()
        cat_candidates = [c for c in ["Geography","Gender","age_group","occupation_grouped","acquisition_channel","income_bracket","marital_status","churn_risk_band","Segment","Priority"] if c in out]
        for i, col in enumerate(cat_candidates[:6]):
            vals = sorted(out[col].dropna().astype(str).unique().tolist())
            selected = cols[i % 3].multiselect(col.replace("_"," ").title(), vals, default=vals, key=f"{key}_{col}")
            out = out[out[col].astype(str).isin(selected)]
        return out

# ---------- Pages ----------
if page == "Executive overview":
    hero("Customer Churn Intelligence", "A decision-support dashboard for identifying at-risk retail banking customers and prioritising retention.")
    kpis([
        ("Customers", f"{n:,}", "Rows in the uploaded scored dataset"),
        ("Actual churn", f"{churn_rate:.1%}", "Share with Exited = 1"),
        ("Customers churned", f"{churners:,}", "Observed churners in the dataset"),
        ("Average model score", f"{df.churn_probability.mean():.1%}" if has_score else "Not available", "Mean predicted probability; not the same as observed churn")
    ])
    st.markdown("")
    left,right=st.columns([1.2,1])
    with left:
        st.subheader("Customer outcome")
        outcome=df["Exited"].map({0:"Stayed",1:"Exited"}).value_counts().rename_axis("Outcome").reset_index(name="Customers")
        fig=px.pie(outcome,names="Outcome",values="Customers",hole=.62,color="Outcome",
                   color_discrete_map={"Stayed":TEAL,"Exited":GOLD})
        fig.update_layout(margin=dict(t=10,b=10,l=10,r=10),legend_title="")
        st.plotly_chart(fig,use_container_width=True)
    with right:
        st.subheader("What this dashboard supports")
        st.markdown("""
        - Explore customer composition and data quality.
        - Understand observed churn patterns across customer groups.
        - Review reported model performance and risk scores.
        - Prioritise retention using churn risk and balance-based value proxy.
        - Test illustrative retention economics before campaign design.
        """)
        st.markdown('<div class="note"><b>Interpretation:</b> Model scores rank customers by estimated risk. They should not be treated as calibrated probabilities or guaranteed outcomes.</div>',unsafe_allow_html=True)
    if "Segment" in df:
        st.subheader("Retention priority at a glance")
        seg=df.groupby(["Segment","Priority"],dropna=False).agg(Customers=("Exited","size"),Actual_Churn=("Exited","mean")).reset_index()
        seg["Actual churn"]=(seg["Actual_Churn"]*100).round(1).astype(str)+"%"
        st.dataframe(seg[["Segment","Priority","Customers","Actual churn"]],hide_index=True,use_container_width=True)
    st.caption("Source: uploaded scored_customer_predictions.xlsx and the supplied consultancy report. This is an analytical prototype, not a live bank system.")

elif page == "01 · Data exploration":
    hero("01 · Data exploration", "Start with the shape, structure, completeness and distribution of the customer dataset.")
    kpis([("Rows",f"{len(df):,}","Records after target validation"),
          ("Columns",f"{df.shape[1]:,}","Available fields"),
          ("Duplicate rows",f"{df.duplicated().sum():,}","Exact duplicate records"),
          ("Missing cells",f"{int(df.isna().sum().sum()):,}","Missing values across all fields")])
    st.subheader("Dataset preview")
    c1,c2=st.columns([1,2])
    with c1:
        rows=st.slider("Rows to preview",5,100,10,5)
    with c2:
        show_ids=st.checkbox("Include customer identifiers",False)
    preview=df.head(rows).copy()
    if not show_ids:
        preview=preview.drop(columns=[c for c in ["CustomerId","Surname","RowNumber"] if c in preview],errors="ignore")
    st.dataframe(preview,use_container_width=True,hide_index=True)
    st.subheader("Column-level data quality")
    quality=pd.DataFrame({"Column":df.columns,"Data type":[str(x) for x in df.dtypes],
                          "Missing":df.isna().sum().values,
                          "Missing %":(df.isna().mean().values*100).round(2),
                          "Unique values":df.nunique(dropna=True).values})
    q1,q2=st.columns([1,1])
    with q1:
        sort=st.selectbox("Sort quality table by",["Missing %","Unique values","Column"])
    with q2:
        threshold=st.slider("Highlight missingness above (%)",0,100,5)
    quality=quality.sort_values(sort,ascending=False)
    # Avoid deprecated Styler.applymap (removed in newer pandas releases).
    # Keep the quality table compatible across current Streamlit Cloud pandas versions.
    st.dataframe(quality, use_container_width=True, hide_index=True)
    st.subheader("Explore a variable")
    available=[c for c in df.columns if c not in ["CustomerId","Surname"]]
    selected=st.selectbox("Choose a column",available,index=available.index("Age") if "Age" in available else 0)
    if pd.api.types.is_numeric_dtype(df[selected]):
        fig=px.histogram(df,x=selected,nbins=35,marginal="box",color_discrete_sequence=[TEAL])
    else:
        vc=df[selected].fillna("Missing").astype(str).value_counts().head(25).reset_index()
        vc.columns=[selected,"Count"]
        fig=px.bar(vc,x=selected,y="Count",color="Count",color_continuous_scale="Teal")
    st.plotly_chart(fig,use_container_width=True)
    st.download_button("Download explored dataset (CSV)",df.to_csv(index=False).encode("utf-8"),"customer_data_exploration.csv","text/csv")

elif page == "02 · Churn analysis":
    hero("02 · Churn analysis", "Move from customer profile to observed churn behaviour and potential churn drivers.")
    d=filtered_data(df,"analysis")
    kpis([("Filtered customers",f"{len(d):,}","Records after selected filters"),
          ("Observed churn",f"{d.Exited.mean():.1%}" if len(d) else "—","Exited = 1 within filtered data"),
          ("Churners",f"{int(d.Exited.sum()):,}" if len(d) else "—","Observed exits"),
          ("Average balance",money(d.Balance.mean()) if len(d) and "Balance" in d else "—","Mean account balance")])
    st.subheader("Churn rate by customer characteristic")
    candidates=[c for c in ["Geography","Gender","age_group","occupation_grouped","occupation","income_bracket","education_level","marital_status","acquisition_channel","personal_loan","IsActiveMember","NumOfProducts","HasCrCard","satisfaction_score"] if c in d]
    if candidates:
        group=st.selectbox("Compare churn across",candidates)
        agg=d.groupby(group,dropna=False).agg(Customers=("Exited","size"),Churners=("Exited","sum"),Churn_Rate=("Exited","mean")).reset_index()
        agg["Churn rate %"]=agg["Churn_Rate"]*100
        fig=px.bar(agg,x=group,y="Churn rate %",hover_data=["Customers","Churners"],color="Churn rate %",color_continuous_scale="Teal")
        fig.update_layout(yaxis_title="Observed churn rate (%)")
        st.plotly_chart(fig,use_container_width=True)
        st.dataframe(agg[[group,"Customers","Churners","Churn rate %"]].sort_values("Churn rate %",ascending=False).style.format({"Churn rate %":"{:.1f}%"}),use_container_width=True,hide_index=True)
    numeric=[c for c in ["Age","CreditScore","Balance","Tenure","EstimatedSalary","monthly_transaction_count","average_transaction_value","support_tickets_count","resolved_tickets_ratio"] if c in d and d[c].notna().any()]
    if numeric:
        st.subheader("Numeric profile: churners vs customers who stayed")
        metric=st.selectbox("Select numeric measure",numeric)
        fig=px.histogram(d,x=metric,color=d["Exited"].map({0:"Stayed",1:"Exited"}),barmode="overlay",opacity=.65,
                         marginal="box",color_discrete_map={"Stayed":TEAL,"Exited":GOLD},nbins=35)
        st.plotly_chart(fig,use_container_width=True)
        stats=d.groupby("Exited")[metric].agg(["count","mean","median"]).reset_index()
        stats["Outcome"]=stats["Exited"].map({0:"Stayed",1:"Exited"})
        st.dataframe(stats[["Outcome","count","mean","median"]].rename(columns={"count":"Customers","mean":"Mean","median":"Median"}).style.format({"Mean":"{:,.2f}","Median":"{:,.2f}"}),use_container_width=True,hide_index=True)

elif page == "03 · Model performance":
    hero("03 · Model performance", "Review the model comparison and the selected XGBoost model using the metrics reported in the consultancy report.")
    st.markdown('<div class="note">The values below are transcribed from the supplied report. They are not recalculated from the scored file because the original fitted model objects and held-out predictions were not supplied.</div>',unsafe_allow_html=True)
    st.subheader("Selected tuned model: XGBoost")
    kpis([("ROC–AUC","88.28%","Reported tuned XGBoost result"),
          ("Recall","74.45%","Reported tuned XGBoost result"),
          ("F1-score","64.26%","Reported tuned XGBoost result"),
          ("Random Forest accuracy","85.60%","Reported tuned Random Forest result")])
    st.subheader("Why XGBoost was selected")
    st.write("The report prefers XGBoost because its higher recall makes it better at identifying likely churners. Random Forest recorded higher accuracy and precision in the reported tuned comparison.")
    comparison=pd.DataFrame([
        {"Model":"XGBoost (tuned)","ROC-AUC":88.28,"Recall":74.45,"F1-score":64.26,"Accuracy":np.nan,"Precision":np.nan},
        {"Model":"Random Forest (tuned)","ROC-AUC":np.nan,"Recall":np.nan,"F1-score":np.nan,"Accuracy":85.60,"Precision":65.70},
    ])
    st.dataframe(comparison.style.format("{:.2f}%",na_rep="Not stated"),use_container_width=True,hide_index=True)
    st.caption("Only metrics explicitly stated in the report are shown; blank cells mean the report summary did not provide that value.")
    if has_score:
        st.subheader("Predicted churn score distribution")
        fig=px.histogram(df,x="churn_probability",color=df["Exited"].map({0:"Stayed",1:"Exited"}),
                         barmode="overlay",opacity=.6,nbins=40,
                         color_discrete_map={"Stayed":TEAL,"Exited":GOLD})
        fig.update_layout(xaxis_title="Predicted churn probability",yaxis_title="Customers")
        st.plotly_chart(fig,use_container_width=True)
        st.markdown("**Calibration caution:** the report notes that average predicted probabilities are higher than the observed churn prevalence, which is expected after resampling. Use the scores primarily for ranking until calibration is assessed.")
    else:
        st.info("No churn_probability column was found in this dataset.")

elif page == "04 · Risk segmentation":
    hero("04 · Risk segmentation", "Translate model risk ranking and balance-based value proxy into differentiated retention priorities.")
    if "Segment" not in df or "Priority" not in df:
        st.warning("Segment and Priority fields are not present in this dataset.")
        st.stop()
    seg=df.groupby(["Segment","Priority"],dropna=False).agg(
        Customers=("Exited","size"),Actual_Churn_Rate=("Exited","mean"),
        Avg_Churn_Score=("churn_probability","mean") if has_score else ("Exited","mean"),
        Avg_Balance=("Balance","mean") if "Balance" in df else ("Exited","mean"),
        Avg_Products=("NumOfProducts","mean") if "NumOfProducts" in df else ("Exited","mean")
    ).reset_index()
    seg["Actual churn %"]=seg["Actual_Churn_Rate"]*100
    seg["Customer share %"]=seg["Customers"]/len(df)*100
    kpis([("High-risk customers",f"{int(df['churn_risk_band'].eq('High').sum()):,}" if "churn_risk_band" in df else "—","Risk band marked High"),
          ("High-risk share",f"{df['churn_risk_band'].eq('High').mean():.1%}" if "churn_risk_band" in df else "—","Share of scored base"),
          ("Priority 1 customers",f"{int(df['Priority'].str.contains('Priority 1',na=False).sum()):,}","High-risk, high-value segment"),
          ("Priority 1 churn",f"{seg.loc[seg.Priority.str.contains('Priority 1',na=False),'Actual_Churn_Rate'].iloc[0]:.1%}" if seg.Priority.str.contains("Priority 1",na=False).any() else "—","Observed churn rate")])
    st.subheader("Segment comparison")
    fig=px.bar(seg,x="Segment",y="Actual churn %",color="Priority",hover_data=["Customers","Customer share %","Avg_Balance"])
    fig.update_layout(xaxis_tickangle=-18)
    st.plotly_chart(fig,use_container_width=True)
    st.dataframe(seg[["Segment","Priority","Customers","Customer share %","Actual churn %","Avg_Churn_Score","Avg_Balance","Avg_Products"]].style.format({"Customer share %":"{:.1f}%","Actual churn %":"{:.1f}%","Avg_Churn_Score":"{:.1%}","Avg_Balance":"₹{:,.0f}","Avg_Products":"{:.2f}"}),use_container_width=True,hide_index=True)
    st.subheader("Retention playbook")
    playbook=[
        ("Priority 1 · High-risk, high-value","Personalised retention, relationship-manager outreach and tailored offers. Evaluate campaign economics before incentives."),
        ("Priority 2 · High-risk, low-value","Low-cost digital communication and targeted self-service journeys."),
        ("Priority 3 · Medium-risk","Periodic engagement, monitoring and incentives where justified."),
        ("Priority 4 · Low-risk","Regular service maintenance; avoid unnecessary high-cost interventions.")
    ]
    for title,desc in playbook:
        with st.expander(title): st.write(desc)
    st.caption("Value is proxied using account balance relative to the dataset median; it is not customer lifetime value.")

elif page == "05 · Customer explorer":
    hero("05 · Customer explorer", "Search and inspect individual scored records. Use this as an analyst workbench, not as a customer-facing decision engine.")
    d=df.copy()
    if "Priority" in d:
        priorities=sorted(d.Priority.dropna().unique())
        pr=st.multiselect("Retention priority",priorities,default=priorities)
        d=d[d.Priority.isin(pr)]
    if "churn_risk_band" in d:
        bands=sorted(d.churn_risk_band.dropna().unique())
        b=st.multiselect("Risk band",bands,default=bands)
        d=d[d.churn_risk_band.isin(b)]
    search=st.text_input("Search Customer ID or surname (if present)")
    if search:
        mask=pd.Series(False,index=d.index)
        for col in ["CustomerId","Surname"]:
            if col in d: mask=mask|d[col].astype(str).str.contains(search,case=False,na=False)
        d=d[mask]
    if has_score:
        lo,hi=st.slider("Churn score range",0.0,1.0,(0.0,1.0),0.01)
        d=d[d.churn_probability.between(lo,hi)]
    st.write(f"**{len(d):,} customers** match the current filters.")
    display_cols=[c for c in ["CustomerId","Surname","Age","Geography","Gender","Balance","NumOfProducts","IsActiveMember","churn_probability","churn_risk_band","Segment","Priority","Exited"] if c in d]
    st.dataframe(d[display_cols].sort_values("churn_probability",ascending=False) if has_score else d[display_cols],
                 use_container_width=True,hide_index=True)
    if len(d):
        options=d.index.tolist()
        chosen=st.selectbox("Inspect one customer",options,format_func=lambda ix: str(d.loc[ix].get("CustomerId",ix)))
        row=d.loc[chosen]
        st.subheader(f"Customer profile · {row.get('CustomerId',chosen)}")
        fields=[c for c in ["Age","Geography","Gender","occupation","income_bracket","Balance","CreditScore","Tenure","NumOfProducts","IsActiveMember","satisfaction_score","support_tickets_count","monthly_transaction_count","average_transaction_value","churn_probability","churn_risk_band","Segment","Priority","Exited"] if c in d]
        cards=st.columns(3)
        for i,col in enumerate(fields):
            val=row[col]
            if col=="Balance": val=money(val) if pd.notna(val) else "—"
            elif col=="churn_probability": val=f"{val:.1%}" if pd.notna(val) else "—"
            cards[i%3].write(f"**{col.replace('_',' ').title()}**")
            cards[i%3].write(str(val))

elif page == "06 · Retention simulator":
    hero("06 · Retention simulator", "Estimate an illustrative break-even retention spend using the framework in the consultancy report.")
    st.markdown("The report defines the maximum break-even campaign cost as **p × s × V**, where p is churn probability, s is retention success rate and V is value preserved.")
    c1,c2,c3=st.columns(3)
    p=c1.slider("Churn probability (p)",0.0,1.0,0.75,0.01)
    s=c2.slider("Retention success rate (s)",0.0,1.0,0.30,0.01)
    v=c3.number_input("Value preserved (₹)",min_value=0.0,value=100000.0,step=5000.0)
    breakeven=p*s*v
    st.metric("Maximum break-even retention cost per customer",money(breakeven))
    st.caption("Illustrative expected value, not a guaranteed return. Replace the assumptions with bank-specific, validated values before operational use.")
    st.subheader("Scenario sensitivity")
    success_rates=np.arange(0.05,0.81,0.05)
    scenarios=pd.DataFrame({"Retention success rate":success_rates,
                            "Break-even cost (₹)":p*success_rates*v})
    fig=px.line(scenarios,x="Retention success rate",y="Break-even cost (₹)",markers=True)
    st.plotly_chart(fig,use_container_width=True)
    st.subheader("Optional segment-level scenario")
    if "Segment" in df and has_score and "Balance" in df:
        segment=st.selectbox("Choose segment",df.Segment.dropna().unique().tolist())
        sd=df[df.Segment==segment]
        avgp=float(sd.churn_probability.mean())
        avgv=float(sd.Balance.mean())
        st.write(f"Segment average score: **{avgp:.1%}** · Average balance proxy: **{money(avgv)}**")
        st.metric("Illustrative break-even cost",money(avgp*s*avgv))
        st.caption("This uses the model score and average balance as proxies. The report cautions that probabilities require calibration and balance is not CLV.")

st.sidebar.divider()
st.sidebar.caption("Consultancy project prototype · Customer churn analytics")

