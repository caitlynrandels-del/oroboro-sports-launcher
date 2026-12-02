import json, csv, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s=json.load(open(f"{ROOT}/out/sim_results.json")); os.makedirs(f"{ROOT}/out/charts",exist_ok=True)
rows=list(csv.DictReader(open(f"{ROOT}/out/sim_timeseries.csv")))
m=[int(r["minute"]) for r in rows]
f=lambda k:[float(r[k]) for r in rows]
fig,ax=plt.subplots(figsize=(11,4.6),facecolor="#050a15");ax.set_facecolor("#050a15")
ax.plot(m,f("S140"),c="#00f3ff",lw=2,label="Sec 140 cone (whole-game run)");ax.plot(m,f("S342"),c="#ffc83d",lw=2,label="Sec 342 cone x0.5")
ax.plot(m,f("R1_S140"),c="#ff4fd8",ls=":",lw=1.8,label="Sec 140 recombined from R1 sectors");ax.plot(m,f("R2_S140"),c="#8f8",ls=":",lw=1.4,label="…from R2 sectors")
for e in s["events"]:
    ax.axvline(e["t"],c="#4aa3df" if e["team"]=="COL" else "#ff6b70",alpha=.5,lw=1);ax.text(e["t"],ax.get_ylim()[1]*.96,f'{e["scorer"]}\n{e["gate"]}',color="w",fontsize=7,ha="center",va="top")
for x in (20,40):ax.axvline(x,c="#2a4a82")
ax.set_xlabel("game minute (estimated)",color="w");ax.set_ylabel("cone-weighted mesh intensity",color="w");ax.tick_params(colors="w");ax.legend(facecolor="#0b1630",labelcolor="w",fontsize=8,loc="upper left")
ax.set_title("Oroboro hockey run — COL 5–2 NJD, 28 Oct 2026 (SPECULATIVE; goal clocks estimated)",color="w")
for sp in ax.spines.values():sp.set_color("#2a4a82")
fig.savefig(f"{ROOT}/out/charts/01_timeseries.png",dpi=130,facecolor=fig.get_facecolor());plt.close(fig)
fig,ax=plt.subplots(figsize=(8,4),facecolor="#050a15");ax.set_facecolor("#050a15")
labs=[f'#{e["n"]} {e["scorer"]}' for e in s["events"]];vals=[e["S"] for e in s["events"]]
ax.barh(labs[::-1],vals[::-1],color=["#00f3ff" if e["gate"]=="commit" else "#ffc83d" for e in s["events"]][::-1])
ax.axvline(.65,c="w",ls="--");ax.axvline(.325,c="#889",ls="--");ax.set_title("Oasis salience per goal (commit ≥0.65, buffer ≥0.325)",color="w");ax.tick_params(colors="w")
for sp in ax.spines.values():sp.set_color("#2a4a82")
fig.savefig(f"{ROOT}/out/charts/02_oasis.png",dpi=130,facecolor=fig.get_facecolor());plt.close(fig)
fig,ax=plt.subplots(figsize=(8,4),facecolor="#050a15");ax.set_facecolor("#050a15")
w=s["whatif"];ax.barh([x["removed"] for x in w][::-1],[x["delta_peak_S140"] for x in w][::-1],color="#ff4fd8")
ax.set_title("What-if: change in Sec 140 peak when one goal is switched off",color="w");ax.tick_params(colors="w")
for sp in ax.spines.values():sp.set_color("#2a4a82")
fig.tight_layout();fig.savefig(f"{ROOT}/out/charts/03_whatif.png",dpi=130,facecolor=fig.get_facecolor());plt.close(fig)
print("charts ok")
