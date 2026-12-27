from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

R = Path(__file__).resolve().parents[1] / "results" / "dashboard"
FICHIERS = ["actions", "trafic", "ports", "services", "tranches"]
NOMS = {"allow": "Autorisé", "deny": "Connexion refusée", "drop": "Paquet rejeté",
        "reset-both": "Session réinitialisée"}
TEXTES = {"deny": "Sessions refusées par une règle du pare-feu.",
          "drop": "Paquets ignorés silencieusement par le pare-feu.",
          "reset-both": "Sessions coupées des deux côtés."}
BLEUS = {"Connexion refusée": "#cfe4ff", "Paquet rejeté": "#7fa8d9",
         "Session réinitialisée": "#47699a", "Autorisé": "#2f6bb5"}

st.set_page_config(page_title="CyberShield", page_icon="🛡️", layout="wide")
st.markdown("""<style>
.stApp{background:radial-gradient(1100px 600px at 10% 0,#1b447d 0,#08182f 45%,#030d1f 100%)}
header[data-testid="stHeader"]{background:transparent}
.block-container{max-width:1150px;padding-top:2rem}
[class*="st-key-c_"]{background:linear-gradient(140deg,#14305a99,#08182f99);border:1px solid #2b4568;
 border-radius:16px;padding:18px}
.nav a{color:#9db8da;margin-right:22px;text-decoration:none}.nav b{font-size:1.25rem;margin-right:30px}
.hero{font-size:3.1rem;font-weight:700;line-height:1.1;margin:20px 0}.hero span{color:#8fb8ea}
</style>""", unsafe_allow_html=True)

if not all((R / f"{n}.csv").exists() for n in FICHIERS):
    st.error("Lancez d’abord : python src/dashboard_data.py")
    st.stop()
actions, trafic, ports, services, t = (pd.read_csv(R / f"{n}.csv") for n in FICHIERS)

pivot = t.pivot_table(index="tranche", columns="action", values="total", aggfunc="sum", fill_value=0)
total = int(actions.total.sum())
blocs = actions[actions.action != "allow"].set_index("action").total.sort_values(ascending=False)
nb = int(blocs.sum())
taux = 100 * pivot.drop(columns="allow").sum(axis=1) / pivot.sum(axis=1)

def fmt(n):
    return f"{int(n):,}".replace(",", " ")

def graphe(fig, h, **kw):
    fig.update_layout(height=h, margin=dict(l=0, r=0, t=5, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", legend_title_text="", **kw)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

def titre(txt, ancre, note):
    st.header(txt, anchor=ancre)
    st.caption(note)

st.markdown('<div class="nav"><b>🛡️ CyberShield</b><a href="#categories">Catégories</a>'
            '<a href="#evolution">Évolution</a><a href="#cibles">Cibles</a><a href="#pics">Pics</a>'
            '<a href="#synthese">Synthèse</a></div>', unsafe_allow_html=True)

gauche, droite = st.columns([1, 1.3])
with gauche:
    st.markdown('<div class="hero">Analysez les<br>décisions de votre<br><span>pare-feu.</span></div>',
                unsafe_allow_html=True)
    st.write("Événements bloqués par le pare-feu, à partir d’agrégats calculés par Spark SQL.")
with droite, st.container(key="c_hero"):
    st.markdown("**Mon périmètre réseau**")
    a, b = st.columns(2)
    with a:
        fig = go.Figure(go.Pie(labels=[NOMS[x] for x in blocs.index], values=blocs.values, hole=.75,
                               marker_colors=[BLEUS[NOMS[x]] for x in blocs.index], textinfo="none"))
        fig.add_annotation(text=f"Bloqués<br><b>{fmt(nb)}</b>", showarrow=False)
        graphe(fig, 200, showlegend=False)
    with b:
        st.caption("Taux bloqué par tranche (%)")
        graphe(px.bar(x=taux.index, y=taux.values, labels={"x": "", "y": ""}), 170)
    k1, k2, k3 = st.columns(3)
    k1.metric("Événements analysés", fmt(total))
    k2.metric("Types de blocage", len(blocs))
    k3.metric("Taux bloqué", f"{100 * nb / total:.1f} %")

titre("Explorer par catégorie", "categories", "Volume et profil de chaque décision de blocage.")
for col, (action, n) in zip(st.columns(len(blocs)), blocs.items()):
    with col, st.container(key=f"c_cat_{action}"):
        st.markdown(f"**{NOMS[action]}**")
        st.caption(TEXTES[action])
        st.metric(f"{100 * n / nb:.1f} % des blocages", fmt(n))
        fig = px.line(x=pivot.index, y=pivot[action], line_shape="hv")
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False)
        graphe(fig, 80)

titre("Évolution par tranches", "evolution",
      "Tranches de 2 500 lignes dans l’ordre du fichier. Sans date, ce n’est pas une évolution temporelle.")
with st.container(key="c_evo"):
    vue = t[t.action != "allow"].assign(categorie=lambda d: d.action.map(NOMS))
    graphe(px.area(vue, x="tranche", y="total", color="categorie", color_discrete_map=BLEUS,
                   labels={"tranche": "Tranche", "total": "Événements"}), 330)

titre("Cibles réseau", "cibles", "Ports et services les plus visés par les événements bloqués.")
a, b = st.columns(2)
with a, st.container(key="c_ports"):
    st.markdown("**Top ports de destination**")
    fig = px.bar(ports, x="total", y=ports.port.astype(str), orientation="h", labels={"total": "", "y": ""})
    fig.update_yaxes(type="category", autorange="reversed")
    graphe(fig, 360)
with b, st.container(key="c_serv"):
    st.markdown("**Services × catégories**")
    m = services.assign(c=services.action.map(NOMS)).pivot_table(index="service", columns="c", values="total", fill_value=0)
    graphe(px.imshow(m, color_continuous_scale=["#0b1c37", "#cfe4ff"], aspect="auto",
                     labels=dict(x="", y="", color="Événements")), 360)

titre("Pics d’activité", "pics", "Tranche la plus chargée pour chaque catégorie.")
for col, action in zip(st.columns(len(blocs)), blocs.index):
    with col, st.container(key=f"c_pic_{action}"):
        st.caption(f"Tranche {int(pivot[action].idxmax()):02d} · {NOMS[action]}")
        st.metric("Pic", fmt(pivot[action].max()))
        st.caption(f"{100 * pivot[action].max() / blocs[action]:.1f} % de la catégorie")

titre("Synthèse", "synthese", "Trafic autorisé et bloqué, volumes et interprétation.")
a, b = st.columns(2)
with a, st.container(key="c_vol"):
    st.markdown("**Octets par décision (échelle log)**")
    v = trafic.assign(decision=trafic.action.map(NOMS))
    graphe(px.bar(v, x="decision", y="total_bytes", log_y=True, color="decision", color_discrete_map=BLEUS,
                  labels={"decision": "", "total_bytes": ""}), 280, showlegend=False)
with b, st.container(key="c_txt"):
    st.markdown(
        f"- Le pare-feu autorise **{100 * (total - nb) / total:.1f} %** des événements et en bloque **{100 * nb / total:.1f} %**.\n"
        f"- **{NOMS[blocs.index[0]]}** représente **{100 * blocs.iloc[0] / nb:.1f} %** des blocages.\n"
        f"- Le port **{int(ports.port.iloc[0])}** concentre **{100 * ports.total.iloc[0] / nb:.1f} %** des blocages.\n"
        "- Un blocage n’est pas une attaque confirmée.")

with st.expander("Données agrégées (Spark SQL)"):
    for df in (actions, trafic, ports):
        st.dataframe(df, hide_index=True, width="stretch")
st.caption("Source : journaux du pare-feu, lignes identiques supprimées.")
