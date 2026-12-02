import math
from collections import defaultdict, deque
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="PERT/CPM Project Management Lab", page_icon="📊", layout="wide")
st.markdown("""<style>.main .block-container{padding-top:1.2rem} div[data-testid="stMetric"]{background:rgba(128,128,128,.07);padding:10px;border-radius:9px}</style>""",unsafe_allow_html=True)

DEFAULT=[
{"Activity":"A","Description":"Project initiation","Predecessors":"","Optimistic":2,"Most likely":3,"Pessimistic":4,"Cost":1200},
{"Activity":"B","Description":"Requirements analysis","Predecessors":"A","Optimistic":3,"Most likely":4,"Pessimistic":7,"Cost":2400},
{"Activity":"C","Description":"Technical design","Predecessors":"A","Optimistic":2,"Most likely":3,"Pessimistic":4,"Cost":1800},
{"Activity":"D","Description":"Procurement","Predecessors":"B","Optimistic":3,"Most likely":5,"Pessimistic":9,"Cost":3500},
{"Activity":"E","Description":"Prototype development","Predecessors":"B, C","Optimistic":4,"Most likely":6,"Pessimistic":8,"Cost":5000},
{"Activity":"F","Description":"Integration","Predecessors":"D, E","Optimistic":2,"Most likely":3,"Pessimistic":5,"Cost":3200},
{"Activity":"G","Description":"Testing","Predecessors":"F","Optimistic":3,"Most likely":4,"Pessimistic":6,"Cost":2600},
{"Activity":"H","Description":"Deployment","Predecessors":"G","Optimistic":1,"Most likely":2,"Pessimistic":3,"Cost":1500},
{"Activity":"I","Description":"Training and handover","Predecessors":"G","Optimistic":2,"Most likely":3,"Pessimistic":5,"Cost":1700},
{"Activity":"J","Description":"Project closure","Predecessors":"H, I","Optimistic":1,"Most likely":2,"Pessimistic":3,"Cost":900}]

def preds(v):
    if pd.isna(v) or not str(v).strip(): return []
    return [x.strip() for x in str(v).replace(";",",").split(",") if x.strip()]

def schedule(df, mode):
    R={}; errors=[]
    for _,x in df.iterrows():
        a=str(x["Activity"]).strip()
        if not a: errors.append("Activity IDs cannot be blank."); continue
        if a in R: errors.append(f"Duplicate activity ID: {a}"); continue
        lo,mid,hi=map(float,[x["Optimistic"],x["Most likely"],x["Pessimistic"]])
        if lo<0 or not lo<=mid<=hi: errors.append(f"{a}: require 0 ≤ optimistic ≤ most likely ≤ pessimistic."); continue
        d=(lo+4*mid+hi)/6 if mode=="PERT expected" else mid if mode=="Most likely" else (lo+hi)/2
        R[a]={"Activity":a,"Description":str(x["Description"]),"pred":preds(x["Predecessors"]),
              "a":lo,"m":mid,"b":hi,"d":d,"var":((hi-lo)/6)**2,"cost":float(x.get("Cost",0))}
    if errors:return None,errors
    for a,x in R.items():
        for p in x["pred"]:
            if p not in R: errors.append(f"{a}: predecessor {p} does not exist.")
            if p==a: errors.append(f"{a}: cannot depend on itself.")
    if errors:return None,errors
    succ={a:[] for a in R}; deg={a:len(x["pred"]) for a,x in R.items()}
    for a,x in R.items():
        for p in x["pred"]: succ[p].append(a)
    q=deque([a for a in R if deg[a]==0]); order=[]
    while q:
        u=q.popleft(); order.append(u)
        for v in succ[u]:
            deg[v]-=1
            if deg[v]==0:q.append(v)
    if len(order)!=len(R):return None,["Dependency network contains a cycle."]
    for a in order:
        R[a]["ES"]=max([R[p]["EF"] for p in R[a]["pred"]],default=0)
        R[a]["EF"]=R[a]["ES"]+R[a]["d"]
    duration=max(R[a]["EF"] for a in R)
    for a in reversed(order):
        R[a]["LF"]=min([R[s]["LS"] for s in succ[a]],default=duration)
        R[a]["LS"]=R[a]["LF"]-R[a]["d"]
        R[a]["TF"]=R[a]["LS"]-R[a]["ES"]
        R[a]["FF"]=min([R[s]["ES"] for s in succ[a]],default=duration)-R[a]["EF"]
        for k in ("TF","FF"):
            if abs(R[a][k])<1e-8:R[a][k]=0.0
    rows=[]
    for a in order:
        x=R[a]; rows.append({"Activity":a,"Description":x["Description"],"Predecessors":", ".join(x["pred"]) or "—",
        "Duration":x["d"],"Variance":x["var"],"Std Dev":math.sqrt(x["var"]),"ES":x["ES"],"EF":x["EF"],
        "LS":x["LS"],"LF":x["LF"],"Total Float":x["TF"],"Free Float":x["FF"],
        "Critical":abs(x["TF"])<1e-8,"Cost":x["cost"]})
    return {"R":R,"succ":succ,"order":order,"df":pd.DataFrame(rows),"duration":duration,
            "critical":[a for a in order if abs(R[a]["TF"])<1e-8],
            "variance":sum(R[a]["var"] for a in order if abs(R[a]["TF"])<1e-8)},[]

def paths(S, cap=30):
    R, succ, order=S["R"],S["succ"],S["order"]
    starts=[a for a in order if not R[a]["pred"]]; ends=[a for a in order if not succ[a]]
    out=[]
    def walk(a,path):
        if len(out)>=cap:return
        if a in ends:
            if abs(R[a]["EF"]-S["duration"])<1e-8 and all(abs(R[x]["TF"])<1e-8 for x in path):out.append(path[:])
            return
        for b in succ[a]:
            if abs(R[b]["ES"]-R[a]["EF"])<1e-8 and abs(R[b]["TF"])<1e-8:walk(b,path+[b])
    for a in starts:
        if abs(R[a]["TF"])<1e-8:walk(a,[a])
    return out

def network_fig(S):
    R,succ,order=S["R"],S["succ"],S["order"]; layer={}
    for a in order:layer[a]=0 if not R[a]["pred"] else 1+max(layer[p] for p in R[a]["pred"])
    groups=defaultdict(list)
    for a in order:groups[layer[a]].append(a)
    pos={}
    for x,items in groups.items():
        for j,a in enumerate(items):pos[a]=(x,(len(items)-1)/2-j)
    f=go.Figure()
    for a in order:
        for b in succ[a]:f.add_trace(go.Scatter(x=[pos[a][0],pos[b][0]],y=[pos[a][1],pos[b][1]],mode="lines",line=dict(color="#999",width=1.5),hoverinfo="skip",showlegend=False))
    for flag,color,name in [(True,"#d62728","Critical"),(False,"#2878b5","Non-critical")]:
        ns=[a for a in order if (abs(R[a]["TF"])<1e-8)==flag]
        if ns:f.add_trace(go.Scatter(x=[pos[a][0] for a in ns],y=[pos[a][1] for a in ns],mode="markers+text",
            text=[f"{a}<br>{R[a]['d']:.1f}" for a in ns],textposition="middle center",name=name,
            marker=dict(size=54,color=color,line=dict(color="white",width=2)),
            customdata=[[R[a]["ES"],R[a]["EF"],R[a]["LS"],R[a]["LF"],R[a]["TF"]] for a in ns],
            hovertemplate="%{text}<br>ES %{customdata[0]:.2f} EF %{customdata[1]:.2f}<br>LS %{customdata[2]:.2f} LF %{customdata[3]:.2f}<br>Float %{customdata[4]:.2f}<extra></extra>"))
    f.update_layout(title="Activity-on-node network",height=540,xaxis_title="Dependency layer",yaxis=dict(visible=False),plot_bgcolor="rgba(0,0,0,0)",margin=dict(t=55))
    return f

def gantt(S,latest=False):
    t=S["df"]; sc,ec=("LS","LF") if latest else ("ES","EF"); f=go.Figure()
    for _,r in t.iterrows():
        f.add_trace(go.Bar(x=[r[ec]-r[sc]],y=[r["Activity"]],base=[r[sc]],orientation="h",
            marker_color="#d62728" if r["Critical"] else "#4c78a8",name="Critical" if r["Critical"] else "Non-critical",
            text=[f"{r[sc]:.1f}–{r[ec]:.1f}"],textposition="inside",
            hovertemplate=f"{r['Activity']}<br>{sc}: {r[sc]:.2f}<br>{ec}: {r[ec]:.2f}<br>Float: {r['Total Float']:.2f}<extra></extra>"))
    f.update_layout(barmode="overlay",title="Project Gantt chart",xaxis_title="Time units",height=max(380,34*len(t)))
    return f

st.title("📊 PERT/CPM Project Management Laboratory")
st.caption("Interactive project scheduling, critical-path analysis, uncertainty modelling and visual analytics")
with st.sidebar:
    st.header("Project setup")
    choice=st.radio("Starting data",["Illustrative project","Enter my own activities"])
    initial=pd.DataFrame(DEFAULT if choice=="Illustrative project" else [
        {"Activity":"A","Description":"Example activity","Predecessors":"","Optimistic":2,"Most likely":3,"Pessimistic":4,"Cost":0},
        {"Activity":"B","Description":"Follow-on activity","Predecessors":"A","Optimistic":1,"Most likely":2,"Pessimistic":3,"Cost":0}])
    mode=st.selectbox("Duration basis for CPM",["PERT expected","Most likely","Optimistic / pessimistic midpoint"])
    threshold=st.number_input("Near-critical float threshold",min_value=0.0,value=1.0,step=.5)
    sims_on=st.checkbox("Enable Monte Carlo simulation",True)
    sims=st.select_slider("Simulation runs",options=[500,1000,2000,5000,10000],value=2000)
    buffer=st.number_input("Deadline buffer (time units)",min_value=0.0,value=0.0,step=1.0)
st.subheader("1. Define project activities")
st.write("Edit the table. Predecessors are comma-separated activity IDs. Use one consistent duration unit (e.g. days or weeks).")
data=st.data_editor(initial,num_rows="dynamic",use_container_width=True,hide_index=True,
    column_config={"Activity":st.column_config.TextColumn("Activity ID",required=True),
    "Predecessors":st.column_config.TextColumn("Predecessors"),
    "Optimistic":st.column_config.NumberColumn("Optimistic (a)",min_value=0,step=1),
    "Most likely":st.column_config.NumberColumn("Most likely (m)",min_value=0,step=1),
    "Pessimistic":st.column_config.NumberColumn("Pessimistic (b)",min_value=0,step=1),
    "Cost":st.column_config.NumberColumn("Direct cost",min_value=0,step=100)},key="activities")
S,errs=schedule(data,mode)
if errs:
    st.error("Correct the activity data:")
    for e in errs:st.write("• "+e)
    st.stop()
T=S["df"]; cp=paths(S); near=T[(T["Total Float"]>0)&(T["Total Float"]<=threshold)]
a,b,c,d,e=st.columns(5)
a.metric("Project duration",f"{S['duration']:.2f}")
b.metric("Critical activities",len(S["critical"]))
c.metric("Critical paths",len(cp))
d.metric("Total direct cost",f"{T['Cost'].sum():,.0f}")
e.metric("Near-critical activities",len(near))
tabs=st.tabs(["Dashboard","Network diagram","Gantt & schedule","CPM calculations","PERT uncertainty","Analytics","Learning & export"])
with tabs[0]:
    st.subheader("Project dashboard")
    for i,p in enumerate(cp,1):st.success(f"Critical path {i}: "+" → ".join(p))
    if not cp:st.info("No complete zero-float path was enumerated; inspect the network.")
    x,y=st.columns(2)
    with x:st.plotly_chart(px.pie(T,names=T["Critical"].map({True:"Critical",False:"Non-critical"}),hole=.45,title="Critical vs non-critical activities"),use_container_width=True)
    with y:st.plotly_chart(px.bar(T.sort_values("Duration"),x="Duration",y="Activity",orientation="h",color="Critical",title="Activity durations",color_discrete_map={True:"#d62728",False:"#4c78a8"}),use_container_width=True)
    st.dataframe(T[["Activity","Description","Duration","ES","EF","LS","LF","Total Float","Critical"]].round(2),use_container_width=True,hide_index=True)
with tabs[1]:
    st.subheader("Activity-on-node network")
    st.plotly_chart(network_fig(S),use_container_width=True)
    st.caption("Red nodes are critical. Hover over a node to inspect early/late dates and float.")
    edges=[{"Predecessor":p,"Successor":a} for a in S["order"] for p in S["R"][a]["pred"]]
    st.dataframe(pd.DataFrame(edges),use_container_width=True,hide_index=True)
with tabs[2]:
    latest=st.toggle("Show latest-start schedule (LS/LF)",False)
    st.plotly_chart(gantt(S,latest),use_container_width=True)
    f=T[["Activity","Total Float","Free Float"]].melt(id_vars="Activity",var_name="Float type",value_name="Time")
    st.plotly_chart(px.bar(f,x="Activity",y="Time",color="Float type",barmode="group",title="Total float vs free float"),use_container_width=True)
    st.write("ES/EF = earliest start/finish; LS/LF = latest start/finish without extending the calculated project completion. Total float = LS − ES. Free float = minimum successor ES − EF.")
with tabs[3]:
    st.subheader("Forward and backward pass")
    st.latex(r"ES_i=\\max_{j\\in Pred(i)}EF_j,\\quad EF_i=ES_i+d_i")
    st.latex(r"LF_i=\\min_{k\\in Succ(i)}LS_k,\\quad LS_i=LF_i-d_i")
    st.latex(r"TF_i=LS_i-ES_i,\\quad FF_i=\\min_{k\\in Succ(i)}ES_k-EF_i")
    st.dataframe(T[["Activity","Predecessors","Duration","ES","EF","LS","LF","Total Float","Free Float","Variance"]].round(3),use_container_width=True,hide_index=True)
    selected=st.selectbox("Inspect activity",S["order"])
    r=S["R"][selected]
    st.info(f"{selected}: ES={r['ES']:.2f}, EF={r['EF']:.2f}, LS={r['LS']:.2f}, LF={r['LF']:.2f}, total float={r['TF']:.2f}")
    st.write("Predecessors:",", ".join(r["pred"]) or "None")
    st.write("Successors:",", ".join(S["succ"][selected]) or "None")
with tabs[4]:
    st.subheader("PERT estimates and schedule uncertainty")
    st.latex(r"t_e=\\frac{a+4m+b}{6},\\qquad \\sigma^2=\\left(\\frac{b-a}{6}\\right)^2")
    st.dataframe(T[["Activity","Duration","Variance","Std Dev","Critical"]].round(3),use_container_width=True,hide_index=True)
    sd=math.sqrt(S["variance"]);st.metric("Approx. critical-path standard deviation",f"{sd:.2f}")
    if sims_on:
        rng=np.random.default_rng(2026); D={}
        for a in S["order"]:
            r=S["R"][a]; lo,mid,hi=r["a"],r["m"],r["b"]
            if hi==lo:D[a]=np.full(sims,lo)
            else:
                alpha=1+4*(mid-lo)/(hi-lo); beta=1+4*(hi-mid)/(hi-lo)
                D[a]=lo+(hi-lo)*rng.beta(alpha,beta,size=sims)
        finish={}
        for a in S["order"]:
            ps=S["R"][a]["pred"]
            start=np.maximum.reduce([finish[p] for p in ps]) if ps else np.zeros(sims)
            finish[a]=start+D[a]
        samples=np.maximum.reduce([finish[a] for a in S["order"] if not S["succ"][a]])
        deadline=S["duration"]+buffer; q10,q50,q90=np.quantile(samples,[.1,.5,.9])
        x,y,z=st.columns(3);x.metric("P(completion by deadline)",f"{np.mean(samples<=deadline):.1%}");y.metric("Median duration",f"{q50:.2f}");z.metric("90th percentile",f"{q90:.2f}")
        fig=px.histogram(pd.DataFrame({"Project duration":samples}),x="Project duration",nbins=35,marginal="box",title="Monte Carlo completion-time distribution")
        fig.add_vline(x=deadline,line_dash="dash",line_color="red",annotation_text=f"Deadline {deadline:.2f}")
        st.plotly_chart(fig,use_container_width=True)
        st.caption("Independent beta-PERT durations (λ=4) are sampled and the precedence network is rescheduled on each run. Correlation, calendars and resource constraints are not modelled.")
        st.download_button("Download simulation CSV",pd.DataFrame({"Project duration":samples}).to_csv(index=False).encode(), "pert_monte_carlo.csv","text/csv")
with tabs[5]:
    x,y=st.columns(2)
    with x:st.plotly_chart(px.scatter(T,x="Duration",y="Total Float",size="Cost",color="Critical",hover_name="Activity",title="Duration, float and cost"),use_container_width=True)
    with y:st.plotly_chart(px.bar(T.sort_values("Variance",ascending=False),x="Activity",y="Variance",color="Critical",title="Duration variance by activity"),use_container_width=True)
    st.plotly_chart(px.treemap(T,path=["Activity"],values="Cost",color="Critical",title="Direct cost composition"),use_container_width=True)
    st.subheader("Near-critical watchlist")
    st.dataframe(near[["Activity","Description","Duration","Total Float","Critical"]],use_container_width=True,hide_index=True)
with tabs[6]:
    with st.expander("PERT versus CPM"):
        st.write("CPM schedules a precedence network using selected activity durations. PERT adds three-point estimates to represent duration uncertainty and derives expected duration and variance.")
    with st.expander("Critical path"):
        st.write("A longest-duration path through the network. Critical activities have zero total float under the current schedule; multiple critical paths can exist.")
    with st.expander("Total float versus free float"):
        st.write("Total float is delay available without delaying project completion. Free float is delay available without delaying the earliest start of any immediate successor.")
    with st.expander("PERT risk approximation"):
        st.write("Summing variances on a critical path is a simplifying approximation. Multiple near-critical paths, correlation, resource constraints and path switching can change completion risk.")
    st.subheader("Knowledge check")
    q1=st.radio("Which pass computes earliest start and finish?",["Forward pass","Backward pass","Monte Carlo"],index=None)
    q2=st.radio("Zero total float generally indicates:",["Critical activity","Lowest cost","Dummy activity"],index=None)
    q3=st.radio("PERT expected duration is:",["(a+m+b)/3","(a+4m+b)/6","(a+b)/2"],index=None)
    if st.button("Check answers"):
        score=sum([q1=="Forward pass",q2=="Critical activity",q3=="(a+4m+b)/6"])
        st.metric("Score",f"{score}/3")
        st.success("Excellent!" if score==3 else "Review the notes and try again.")
    st.divider()
    st.download_button("Download full CPM schedule CSV",T.to_csv(index=False).encode(),"pert_cpm_schedule.csv","text/csv")
    st.download_button("Download activity input CSV",data.to_csv(index=False).encode(),"pert_cpm_activity_input.csv","text/csv")
st.divider()
st.caption("Educational precedence-based scheduler. Results depend on the quality of activity logic and estimates. Resource leveling and resource-constrained scheduling are not included.")
