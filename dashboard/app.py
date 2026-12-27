from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

R = Path(__file__).resolve().parents[1] / "results" / "dashboard"
NOMS = {"deny": "Connexion refusée", "drop": "Paquet rejeté", "reset-both": "Session réinitialisée"}
TEXTES = {"deny": "Sessions refusées par une règle du pare-feu.",
          "drop": "Paquets ignorés silencieusement par le pare-feu.",
          "reset-both": "Sessions coupées des deux côtés."}
BLEUS = {"Connexion refusée": "#cfe4ff", "Paquet rejeté": "#7fa8d9", "Session réinitialisée": "#47699a"}

st.set_page_config(page_title="CyberShield", page_icon="🛡️", layout="wide")
st.markdown("""<style>
.stApp{background:radial-gradient(1100px 600px at 10% 0,#1b447d 0,#08182f 45%,#030d1f 100%)}
header[data-testid="stHeader"]{background:transparent}
.block-container{max-width:1150px;padding-top:2rem}
div[data-testid="stVerticalBlockBorderWrapper"]{background:linear-gradient(140deg,#14305a99,#08182f99);border-radius:16px}
.nav a{color:#9db8da;margin-right:22px;text-decoration:none}.nav b{font-size:1.25rem;margin-right:30px}
.hero{font-size:3.1rem;font-weight:700;line-height:1.1;margin:20px 0}.hero span{color:#8fb8ea}
</style>""", unsafe_allow_html=True)

if not (R / "tranches.csv").exists():
    st.error("Lancez d’abord : python src/dashboard_data.py")
    st.stop()
t, ports, services = (pd.read_csv(R / f"{n}.csv") for n in ["tranches", "ports", "services"])

pivot = t.pivot_table(index="tranche", columns="action", values="total", aggfunc="sum", fill_value=0)
total = int(t.total.sum())
suspects = t[t.action != "allow"].groupby("action").total.sum().sort_values(ascending=False)
nb = int(suspects.sum())
taux = 100 * pivot.drop(columns="allow").sum(axis=1) / pivot.sum(axis=1)

def graphe(fig, h, **kw):
    fig.update_layout(height=h, margin=dict(l=0, r=0, t=5, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", legend_title_text="", **kw)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

def fmt(n):
    return f"{int(n):,}".replace(",", " ")

def titre(txt, ancre, note):
    st.header(txt, anchor=ancre)
    st.caption(note)

st.markdown('<div class="nav"><b>🛡️ CyberShield</b><a href="#categories">Catégories</a>'
            '<a href="#evolution">Évolution</a><a href="#cibles">Cibles</a><a href="#pics">Pics</a><a href="#synthese">Synthèse</a></div>',
            unsafe_allow_html=True)

gauche, droite = st.columns([1, 1.3])
with gauche:
    st.markdown('<div class="hero">Repérez la prochaine<br><span>menace réseau.</span></div>', unsafe_allow_html=True)
    st.write("Catégories d’événements bloqués par le pare-feu, à partir d’agrégats calculés par Spark SQL.")
with droite, st.container(border=True):
    st.markdown("**Mon périmètre réseau**")
    a, b = st.columns(2)
    with a:
        fig = go.Figure(go.Pie(labels=[NOMS[x] for x in suspects.index], values=suspects.values, hole=.75,
                               marker_colors=[BLEUS[NOMS[x]] for x in suspects.index], textinfo="none"))
        fig.add_annotation(text=f"Bloqués<br><b>{fmt(nb)}</b>", showarrow=False)
        graphe(fig, 200, showlegend=False)
    with b:
        st.caption("Taux bloqué par tranche (%)")
        graphe(px.bar(x=taux.index, y=taux.values, labels={"x": "", "y": ""}), 170)
    k1, k2, k3 = st.columns(3)
    k1.metric("Événements analysés", fmt(total))
    k2.metric("Types de blocage", len(suspects))
    k3.metric("Taux bloqué", f"{100 * nb / total:.1f} %")

titre("Explorer par catégorie", "categories", "Volume et profil de chaque décision de blocage.")
for col, (action, n) in zip(st.columns(len(suspects)), suspects.items()):
    with col, st.container(border=True):
        st.markdown(f"**{NOMS[action]}**")
        st.caption(TEXTES[action])
        st.metric(f"{100 * n / nb:.1f} % des blocages", fmt(n))
        fig = px.line(x=pivot.index, y=pivot[action], line_shape="hv")
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False)
        graphe(fig, 80)

titre("Évolution", "evolution", "Tranches de 2 500 lignes dans l’ordre du fichier. Le jeu de données n’a pas de date : ce n’est pas une évolution temporelle.")
with st.container(border=True):
    vue = t[t.action != "allow"].assign(categorie=lambda d: d.action.map(NOMS))
    graphe(px.area(vue, x="tranche", y="total", color="categorie", color_discrete_map=BLEUS,
                   labels={"tranche": "Tranche", "total": "Événements"}), 330)

titre("Cibles réseau", "cibles", "Ports et services les plus visés par les événements bloqués.")
a, b = st.columns(2)
with a, st.container(border=True):
    st.markdown("**Top ports de destination**")
    p = ports.assign(nom=ports.port.astype(str) + " · " + ports.service)
    fig = px.bar(p, x="total", y="nom", orientation="h", labels={"total": "", "nom": ""})
    fig.update_yaxes(autorange="reversed", type="category")
    graphe(fig, 360)
with b, st.container(border=True):
    st.markdown("**Services × catégories**")
    m = services.assign(c=services.action.map(NOMS)).pivot_table(index="service", columns="c", values="total", fill_value=0)
    graphe(px.imshow(m, color_continuous_scale=["#0b1c37", "#cfe4ff"], aspect="auto",
                     labels=dict(x="", y="", color="Événements")), 360)

titre("Pics d’activité", "pics", "Tranche la plus chargée pour chaque catégorie.")
pics = sorted((int(pivot[x].idxmax()), x) for x in suspects.index)
for col, (tranche, action) in zip(st.columns(len(pics)), pics):
    with col, st.container(border=True):
        st.caption(f"Tranche {tranche:02d} · {NOMS[action]}")
        st.metric("Pic", fmt(pivot[action].max()))
        st.caption(f"{100 * pivot[action].max() / suspects[action]:.1f} % de la catégorie")

titre("Synthèse", "synthese", "Trafic autorisé et bloqué, et interprétation des résultats.")
autorises = total - nb
premiere, haut = suspects.index[0], ports.iloc[0]
a, b = st.columns(2)
with a, st.container(border=True):
    st.markdown("**Autorisé et bloqué**")
    graphe(px.pie(names=["Autorisé", "Bloqué"], values=[autorises, nb], hole=.55,
                  color_discrete_sequence=["#47699a", "#cfe4ff"]), 260)
with b, st.container(border=True):
    st.metric("Blocage le plus fréquent", NOMS[premiere])
    st.markdown(
        f"- Le pare-feu autorise **{100 * autorises / total:.1f} %** des événements et en bloque **{100 * nb / total:.1f} %**.\n"
        f"- **{NOMS[premiere]}** représente **{100 * suspects.iloc[0] / nb:.1f} %** des blocages.\n"
        f"- Le port **{int(haut.port)} ({haut.service})** concentre **{100 * haut.total / nb:.1f} %** des blocages.\n"
        f"- La dernière tranche est incomplète ({fmt(pivot.iloc[-1].sum())} lignes) : sa baisse n’est pas un recul des blocages."
    )

with st.expander("Données agrégées (Spark SQL)"):
    st.dataframe(t, hide_index=True)
    st.dataframe(ports, hide_index=True)
st.caption("Source : Data/log2.csv, toutes les lignes (sans dédoublonnage). Un blocage n’est pas une attaque confirmée.")
