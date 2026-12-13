import sys, os
import nbformat as nbf

OUT = sys.argv[1]
here = os.path.dirname(__file__)
cpath = os.path.join(here, "conclusions2.md")
CONCL = open(cpath, encoding="utf-8").read() if os.path.exists(cpath) else "_(sonuçlar çalıştırmadan sonra eklenecek)_"

cells = []
def md(t): cells.append(nbf.v4.new_markdown_cell(t.strip("\n")))
def code(t): cells.append(nbf.v4.new_code_cell(t.strip("\n")))

# ------------------------------------------------------------------ title
md(r'''
# SENG 331 – ER Simulation **v2 (Interactive & Extended)**
Emergency Room with Triage and Limited Beds · SimPy

**Grup / Group:** Yusuf Buğra Yaman (260201312), Zeynep Sude Develi (230204049), Ahmet Talha Akyol (230201006)

> Bu notebook, teslim edilen **`ER_Triage_Simulation.ipynb` (orijinal / baseline)** dosyasını **değiştirmez**; onun üstüne geliştirilmiş ayrı bir sürümdür.
> *This is a separate extension; the original notebook stays as the course baseline.*

## Yenilikler / What's new
| Özellik | Açıklama |
|---|---|
| **Yatak ve doktor ayrı kaynak** | Hasta triyajdan sonra önce **yatak**, sonra **doktor** bekler. Yatak sayısı ≠ doktor sayısı olabilir ("yatak artsın, doktor azalsın"). |
| **Triyaj hemşiresi sayısı** | Orijinalde 1; artık parametre. |
| **Öncelik seçeneği** | Yatak ve doktor kuyruklarında şiddete göre öncelik (High önce) ya da FCFS. |
| **Butonlu kontrol paneli** | Slider/checkbox ve butonlarla parametre değiştir → tek koşu, çoklu replikasyon (CI) veya animasyon. |
| **Yeni deneyler** | Yatak × doktor ısı haritası, hemşire sayısı etkisi, öncelik etkisi (şiddete göre). |

**Geriye dönük uyum:** `n_beds = n_doctors = 6`, `n_nurses = 1`, öncelik kapalı ayarı orijinal modelle **birebir aynı sonucu** verir (Bölüm 3'te kontrol edilir).

> Kurulum: `pip install simpy numpy pandas scipy matplotlib pillow ipywidgets` (Jupyter Notebook/Lab ya da VS Code'da çalışır; butonlar canlı kernel ister).
''')

# ------------------------------------------------------------------ model description
md(r'''
## 1. Genişletilmiş Model ve Event Graph

**Akış:** Varış → triyaj kuyruğu (FCFS) → triyaj hemşiresi(leri) → **yatak kuyruğu** → yatak → **doktor kuyruğu** (hasta yatakta doktor bekler) → tedavi (yatak + doktor) → taburcu.

*Hasta yatağı doktor gelene kadar tutar (gerçek hayatta da böyledir). Bu nedenle yatak > doktor ise bazı hastalar yatakta doktor bekler; doktor ≥ yatak ise doktor kuyruğu hiç oluşmaz (orijinal model).*

**Durum değişkenleri:** `Qn` triyaj kuyruğu · `Nf` boş hemşire · `Qb` yatak kuyruğu · `Bf` boş yatak · `Qd` doktor bekleyen (yatakta) hasta · `Df` boş doktor · `N` sistemdeki hasta.

**Yeni olay:** `AssignBed` (yatak atanır). Koşullu kenarlar kesikli çizilmiştir.
''')

code(r'''
import math, io, os
import numpy as np, pandas as pd, simpy
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
from matplotlib.animation import FuncAnimation, PillowWriter
from scipy import stats
from dataclasses import dataclass, replace
from IPython.display import display, clear_output, Image
import ipywidgets as W

plt.rcParams.update({"figure.dpi": 105, "axes.grid": True, "grid.alpha": .3})

def fig_path(name):
    """Save into ../figures when running from notebooks/, otherwise current directory."""
    d = os.path.join("..", "figures")
    return os.path.join(d, name) if os.path.isdir(d) else name

def draw_event_graph_v2(path=None):
    if path is None: path = fig_path("event_graph_v2.png")
    fig, ax = plt.subplots(figsize=(18, 7.6))
    ax.set_xlim(-2.4, 19.8); ax.set_ylim(-5.2, 3.6); ax.axis("off"); ax.grid(False)
    X = dict(Run=-1.0, Arrive=2.2, StartTriage=5.4, EndTriage=8.6, AssignBed=11.8, StartTreatment=15.0, EndTreatment=18.2)
    lab = dict(Run="Run", Arrive="Arrive", StartTriage="Start\nTriage", EndTriage="End\nTriage",
               AssignBed="Assign\nBed", StartTreatment="Start\nTreatment", EndTreatment="End\nTreatment")
    R = 0.78
    for k, x in X.items():
        ax.add_patch(Circle((x, 0), R, fc="#e8f1fb", ec="#1f4e79", lw=1.8, zorder=3))
        ax.text(x, 0, lab[k], ha="center", va="center", fontsize=9, weight="bold", zorder=4)
    # End event node
    ax.add_patch(Circle((X["Run"], -2.4), 0.66, fc="#fdecea", ec="#b3361b", lw=1.8, zorder=3))
    ax.text(X["Run"], -2.4, "End", ha="center", va="center", fontsize=9, weight="bold", zorder=4)
    ax.add_patch(FancyArrowPatch((X["Run"], -R), (X["Run"], -2.4 + 0.66), arrowstyle="-|>",
                                 mutation_scale=16, lw=1.6, color="#222", zorder=2))
    ax.text(X["Run"] + 0.18, -1.26, "horizon", ha="left", va="center", fontsize=8.5)
    mid = lambda a, b: (X[a] + X[b]) / 2

    def fwd(a, b, dashed=False):
        ax.add_patch(FancyArrowPatch((X[a] + R, 0), (X[b] - R, 0), arrowstyle="-|>", mutation_scale=16, lw=1.6,
                                     ls="--" if dashed else "-", color="#222", zorder=2))
    def back(xa, xb, y, rad):
        ax.add_patch(FancyArrowPatch((xa, y), (xb, y), arrowstyle="-|>", mutation_scale=16, lw=1.6, ls="--",
                                     color="#222", connectionstyle=f"arc3,rad={rad}", zorder=2))
    def lbl(a, b, top, bottom=None):
        ax.text(mid(a, b), 0.25, top, ha="center", fontsize=9)
        if bottom: ax.text(mid(a, b), -0.45, bottom, ha="center", fontsize=8.3, style="italic")

    fwd("Run", "Arrive"); lbl("Run", "Arrive", "0")
    fwd("Arrive", "StartTriage", True); lbl("Arrive", "StartTriage", "0", "[Nf > 0]")
    fwd("StartTriage", "EndTriage"); lbl("StartTriage", "EndTriage", "Tri(2,4,6)")
    fwd("EndTriage", "AssignBed", True); lbl("EndTriage", "AssignBed", "0", "[Bf > 0]")
    fwd("AssignBed", "StartTreatment", True); lbl("AssignBed", "StartTreatment", "0", "[Df > 0]")
    fwd("StartTreatment", "EndTreatment"); lbl("StartTreatment", "EndTreatment", "N(μs,σs)", "by severity")
    # self loop
    ax.add_patch(FancyArrowPatch((X["Arrive"] - 0.4, 0.72), (X["Arrive"] + 0.4, 0.72), arrowstyle="-|>", mutation_scale=16,
                                 lw=1.6, color="#222", connectionstyle="arc3,rad=-1.6", zorder=2))
    ax.text(X["Arrive"], 1.95, "Exp(3)", ha="center", fontsize=9)
    # back edges
    back(X["EndTriage"] - 0.35, X["StartTriage"] + 0.35, -0.65, -0.55)
    ax.text(mid("StartTriage", "EndTriage"), -2.0, "0   [Qn > 0]", ha="center", fontsize=8.3, style="italic")
    back(X["EndTreatment"] - 0.35, X["StartTreatment"] + 0.35, -0.65, -0.55)
    ax.text(mid("StartTreatment", "EndTreatment"), -1.9, "0   [Qd > 0]  (p=1)", ha="center", fontsize=8.3, style="italic",
            bbox=dict(fc="white", ec="none", pad=1))
    back(X["EndTreatment"] + 0.3, X["AssignBed"] + 0.3, -0.55, -0.9)
    ax.text(X["StartTreatment"], -3.75, "0   [Qb > 0]  (p=2)", ha="center", fontsize=8.3, style="italic")
    # state changes
    sc = {"Arrive": ("Qn ← Qn+1\nN ← N+1", -1.45),
          "StartTriage": ("Qn ← Qn−1\nNf ← Nf−1", 1.05),
          "EndTriage": ("Nf ← Nf+1\nQb ← Qb+1", 1.05),
          "AssignBed": ("Qb ← Qb−1\nBf ← Bf−1\nQd ← Qd+1", 1.05),
          "StartTreatment": ("Qd ← Qd−1\nDf ← Df−1", 1.05),
          "EndTreatment": ("Df ← Df+1\nBf ← Bf+1\nN ← N−1", 1.05)}
    for k, (txt, y) in sc.items():
        ax.text(X[k], y, txt, ha="center", va="bottom" if y > 0 else "top", fontsize=8.2,
                bbox=dict(boxstyle="round,pad=0.25", fc="#fff8e1", ec="#c9a227", lw=.8))
    ax.text(-2.3, -4.55,
            "Solid: unconditional edge · Dashed: conditional edge [condition] · Label: delay · (p=1,2): edge execution priority on tie.\n"
            "Nf: free nurses · Bf: free beds · Df: free doctors · Qn / Qb / Qd: triage / bed / doctor queues · N: patients in system · End: stops at t = horizon.\n"
            "Run initial state: Qn = Qb = Qd = N = 0, Nf = n_nurses, Bf = n_beds, Df = n_doctors.",
            fontsize=8.8, va="top")
    ax.set_title("Event Graph v2 – ER with separate beds and doctors", fontsize=13, weight="bold")
    fig.savefig(path, dpi=140, bbox_inches="tight"); plt.show()

draw_event_graph_v2()
''')

# ------------------------------------------------------------------ model code
md(r'''
## 2. SimPy Modeli (v2)
Orijinalden farklar: `beds` ve `doctors` iki ayrı kaynak; `nurses` kapasitesi parametre; `priority=True` iken bu iki kaynağın kuyruğu `PriorityResource` ile **High → Medium → Low** sırasında, aynı öncelikte FCFS işler (triyaj kuyruğu hep FCFS: şiddet triyajda belli olur). Rastgele sayı akışları ve hasta özellikleri orijinalle aynı (CRN korunur).
''')

code(r'''
SEV_NAMES = ("Low", "Medium", "High")

@dataclass(frozen=True)
class Params:
    mean_iat: float = 3.0
    n_nurses: int = 1                              # triage nurses
    n_beds: int = 6
    n_doctors: int = 6
    priority: bool = False                         # severity priority in bed/doctor queues
    sev_probs: tuple = (0.5, 0.3, 0.2)
    tri_params: tuple = (2.0, 4.0, 6.0)            # Triangular(min, mode, max)
    treat_params: tuple = ((15, 3), (25, 5), (45, 8))
    horizon: float = 480.0
    min_treat: float = 0.5

BASE = Params()

class StepMonitor:
    def __init__(self, env, init=0): self.env, self.t, self.v = env, [0.0], [init]
    def add(self, d):
        now = self.env.now
        if self.t[-1] == now: self.v[-1] += d
        else: self.t.append(now); self.v.append(self.v[-1] + d)
    def time_average(self, T):
        t = np.array(self.t + [T], float); v = np.array(self.v, float); return float(np.sum(v * np.diff(t)) / T)
    def cumulative_average(self, T, scale=1.0, n_grid=400):
        t = np.array(self.t + [T], float); v = np.array(self.v, float) / scale
        area = np.concatenate(([0.0], np.cumsum(v * np.diff(t))))
        grid = np.union1d(t, np.linspace(0.0, T, n_grid))
        a_grid = np.interp(grid, t, area)
        with np.errstate(divide="ignore", invalid="ignore"):
            avg = np.where(grid > 0, a_grid / grid, v[0])
        return grid, avg
    def maximum(self): return max(self.v)

class Run: pass

def run_er2(p: Params, seed: int) -> Run:
    env = simpy.Environment()
    rng_arr, rng_sev, rng_tri, rng_trt = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(4)]
    nurses = simpy.Resource(env, capacity=p.n_nurses)
    beds = simpy.PriorityResource(env, capacity=p.n_beds)
    doctors = simpy.PriorityResource(env, capacity=p.n_doctors)
    q_tri, b_tri, q_bed, b_bed, q_doc, b_doc, n_sys = [StepMonitor(env) for _ in range(7)]
    patients = []

    def patient(pid, sev, tri_time, treat_time):
        rec = dict(id=pid, sev=sev, arrive=env.now, tri_start=np.nan, tri_end=np.nan,
                   bed_start=np.nan, trt_start=np.nan, depart=np.nan)
        patients.append(rec)
        prio = (2 - sev) if p.priority else 0           # smaller number = served first (High = 0)
        n_sys.add(+1); q_tri.add(+1)                    # Arrive
        with nurses.request() as req:
            yield req
            rec["tri_start"] = env.now                  # StartTriage
            q_tri.add(-1); b_tri.add(+1)
            yield env.timeout(tri_time)
            rec["tri_end"] = env.now                    # EndTriage
            b_tri.add(-1)
        q_bed.add(+1)
        with beds.request(priority=prio) as breq:
            yield breq
            rec["bed_start"] = env.now                  # AssignBed
            q_bed.add(-1); b_bed.add(+1); q_doc.add(+1)
            with doctors.request(priority=prio) as dreq:
                yield dreq
                rec["trt_start"] = env.now              # StartTreatment
                q_doc.add(-1); b_doc.add(+1)
                yield env.timeout(treat_time)
                rec["depart"] = env.now                 # EndTreatment
                b_doc.add(-1)
            b_bed.add(-1); n_sys.add(-1)

    def arrivals():
        pid = 0
        while True:
            sev = int(rng_sev.choice(3, p=p.sev_probs))
            tri_time = rng_tri.triangular(*p.tri_params)
            mu, sd = p.treat_params[sev]
            treat_time = max(p.min_treat, rng_trt.normal(mu, sd))
            env.process(patient(pid, sev, tri_time, treat_time)); pid += 1
            yield env.timeout(rng_arr.exponential(p.mean_iat))

    env.process(arrivals()); env.run(until=p.horizon)
    r = Run(); r.p, r.df = p, pd.DataFrame(patients)
    r.q_tri, r.b_tri, r.q_bed, r.b_bed, r.q_doc, r.b_doc, r.n_sys = q_tri, b_tri, q_bed, b_bed, q_doc, b_doc, n_sys
    return r

def summarize2(r: Run) -> dict:
    p, df, T = r.p, r.df, r.p.horizon
    st_tri, st_bed, st_trt, dep = (df[c].notna() for c in ("tri_start", "bed_start", "trt_start", "depart"))
    tri_delay = (df.tri_start - df.arrive)[st_tri]
    bed_delay = (df.bed_start - df.tri_end)[st_bed]
    doc_delay = (df.trt_start - df.bed_start)[st_trt]
    post_wait = (df.trt_start - df.tri_end)[st_trt]               # bed wait + doctor wait
    tis = (df.depart - df.arrive)[dep]
    # % waiting > 30 min in total (queue waits; censoring-safe as in the baseline notebook)
    tri_w = np.where(st_tri, df.tri_start - df.arrive, T - df.arrive)
    post_w = np.where(st_trt, df.trt_start - df.tri_end, np.where(df.tri_end.notna(), T - df.tri_end, 0.0))
    lb = tri_w + post_w; determined = st_trt | (lb > 30)
    pct30 = 100.0 * np.mean(lb[determined] > 30) if determined.any() else np.nan
    out = dict(
        avg_triage_delay=tri_delay.mean() if len(tri_delay) else np.nan,
        avg_bed_delay=bed_delay.mean() if len(bed_delay) else np.nan,
        avg_doctor_delay=doc_delay.mean() if len(doc_delay) else np.nan,
        avg_post_triage_wait=post_wait.mean() if len(post_wait) else np.nan,
        avg_time_in_system=tis.mean() if len(tis) else np.nan,
        pct_wait_gt30=pct30,
        Lq_triage=r.q_tri.time_average(T), Lq_bed=r.q_bed.time_average(T), Lq_doctor=r.q_doc.time_average(T),
        L_system=r.n_sys.time_average(T),
        util_nurses=r.b_tri.time_average(T) / p.n_nurses,
        util_beds=r.b_bed.time_average(T) / p.n_beds,
        util_doctors=r.b_doc.time_average(T) / p.n_doctors,
        n_arrived=len(df), n_departed=int(dep.sum()), n_in_system_end=int(len(df) - dep.sum()))
    for s, nm in enumerate(("low", "med", "high")):
        d = df[df.sev == s]
        t_ = (d.depart - d.arrive).dropna(); w_ = (d.trt_start - d.tri_end).dropna()
        out[f"tis_{nm}"] = t_.mean() if len(t_) else np.nan
        out[f"postwait_{nm}"] = w_.mean() if len(w_) else np.nan
    return out

def replicate2(p, n, seed0=1000, start=0):
    return pd.DataFrame([summarize2(run_er2(p, seed0 + start + i)) for i in range(n)])

def mean_ci(x, alpha=0.05):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x)
    h = stats.t.ppf(1 - alpha / 2, n - 1) * x.std(ddof=1) / math.sqrt(n) if n > 1 else np.nan
    return x.mean(), h

LABELS = {
 "avg_triage_delay": "Avg delay – triage queue (min)", "avg_bed_delay": "Avg delay – bed queue (min)",
 "avg_doctor_delay": "Avg delay – doctor queue, patient in bed (min)", "avg_post_triage_wait": "Avg wait after triage = bed + doctor (min)",
 "avg_time_in_system": "Avg time in system (min, departed)", "pct_wait_gt30": "% waiting > 30 min (total queue wait)",
 "Lq_triage": "Time-avg # in triage queue", "Lq_bed": "Time-avg # in bed queue", "Lq_doctor": "Time-avg # waiting for doctor (in bed)",
 "L_system": "Time-avg # in system", "util_nurses": "Utilization – nurses", "util_beds": "Utilization – beds (occupied)",
 "util_doctors": "Utilization – doctors (treating)", "n_arrived": "Patients arrived", "n_departed": "Patients departed",
 "n_in_system_end": "Patients in system at end"}

def metrics_table(m):
    return pd.DataFrame({"value": {LABELS[k]: round(v, 3) for k, v in m.items() if k in LABELS}})
''')

# ------------------------------------------------------------------ validation
md(r'''
## 3. Doğrulama / Validation
1. **Orijinalle birebir uyum:** v2'yi `yatak = doktor = 6`, `hemşire = 1`, öncelik kapalı çalıştırınca, orijinal notebook'taki seed = 42 sonuçlarını (triyaj gecikmesi 73.183, oda gecikmesi 10.597, sistemde kalma 103.284) aynen vermeli.
2. **Alan eşitliği:** Her kuyruk ve N(t) için eğri altındaki alan = bireysel sürelerin toplamı (yatak ≠ doktor ayarında da).
''')

code(r'''
# --- check 1: identical to the original model ---
m = summarize2(run_er2(BASE, 42))
print(f"triage delay {m['avg_triage_delay']:.3f} (orig 73.183) | room/bed delay {m['avg_bed_delay']:.3f} (orig 10.597) | "
      f"time in system {m['avg_time_in_system']:.3f} (orig 103.284) | doctor delay {m['avg_doctor_delay']:.3f} (must be 0)")
assert abs(m["avg_triage_delay"] - 73.183) < 5e-4 and abs(m["avg_bed_delay"] - 10.597) < 5e-4
assert abs(m["avg_time_in_system"] - 103.284) < 5e-4 and m["avg_doctor_delay"] == 0

# --- check 2: area identities, with a non-trivial configuration (more beds than doctors, 2 nurses, priority) ---
def area_checks(p, seed=7):
    r = run_er2(p, seed); df, T = r.df, p.horizon
    pairs = [
      ("N(t)",  r.n_sys.time_average(T) * T, (np.where(df.depart.notna(), df.depart, T) - df.arrive).sum()),
      ("Qn(t)", r.q_tri.time_average(T) * T, (np.where(df.tri_start.notna(), df.tri_start, T) - df.arrive).sum()),
      ("Qb(t)", r.q_bed.time_average(T) * T, (np.where(df.bed_start.notna(), df.bed_start, T) - df.tri_end)[df.tri_end.notna()].sum()),
      ("Qd(t)", r.q_doc.time_average(T) * T, (np.where(df.trt_start.notna(), df.trt_start, T) - df.bed_start)[df.bed_start.notna()].sum())]
    for name, a, b in pairs: print(f"  area under {name:6s} = {a:10.3f} | sum of individual times = {b:10.3f}")
    assert np.allclose([a for _, a, _ in pairs], [b for _, _, b in pairs])
print("\nArea identities (10 beds, 4 doctors, 2 nurses, priority ON):")
area_checks(Params(n_beds=10, n_doctors=4, n_nurses=2, priority=True))
print("OK")
''')

# ------------------------------------------------------------------ interactive panel
md(r'''
## 4. 🎛️ Butonlu Kontrol Paneli / Interactive Control Panel

Slider'ları ayarlayın, sonra bir butona basın:

* **▶ Tek koşu:** metrik tablosu + Q(t), B(t), N(t) grafikleri
* **📊 Replikasyonlar (CI):** seçilen sayıda replikasyon → ortalama ± %95 güven aralığı
* **🎬 Animasyon:** ilk 240 dk'nın 2D animasyonu
* **🔥 Isı haritası:** seçtiğiniz metrik için **yatak × doktor** ızgarası; hemşire sayısı, varış hızı, öncelik, süre ve replikasyon slider'larından gelir. Yatak/doktor aralığını ayrı kaydırıcılarla seçersiniz (2'şer adım). Slider'daki mevcut yatak/doktor kombinasyonu siyah çerçeveyle işaretlenir. (Süre: ızgara × replikasyon kadar koşu, ≈ 5–15 sn.)
* **↺ Baseline:** orijinal parametrelere dön

Örnek: *"yatak artsın, doktor azalsın"* → Yatak = 10, Doktor = 4. Yataklar dolu görünür ama doktorlar darboğaz olur; hastalar **yatakta doktor bekler** (doktor kuyruğu oluşur).

> Butonlar canlı Jupyter kernel gerektirir. Kaydedilmiş çıktıda paneli göremezseniz hücreyi tekrar çalıştırın.
''')

code(r'''
# ---------- plotting for one run ----------
def plot_run2(r, fname=None):
    T = r.p.horizon; p = r.p
    fig, axs = plt.subplots(3, 2, figsize=(13, 9))
    def step(ax, mon, title, ylabel, color, show_avg=True):
        ax.step(mon.t + [T], mon.v + [mon.v[-1]], where="post", color=color, lw=1.3, label="instantaneous")
        if show_avg:
            gt, ga = mon.cumulative_average(T)
            ax.plot(gt, ga, color="#1f2a30", ls="--", lw=1.2, label=f"running avg ({ga[-1]:.2f})")
            ax.legend(loc="best", fontsize=8)
        ax.set_title(title); ax.set_xlabel("time (min)"); ax.set_ylabel(ylabel); ax.set_xlim(0, T)
    step(axs[0, 0], r.q_tri, "Q(t) – triage queue", "patients", "#c0392b")
    step(axs[0, 1], r.q_bed, "Q(t) – bed queue", "patients", "#d35400")
    step(axs[1, 0], r.q_doc, "Q(t) – doctor queue (patients lying in bed, waiting for a doctor)", "patients", "#8e44ad")
    step(axs[1, 1], r.n_sys, "N(t) – patients in system", "patients", "#6c3483")
    step(axs[2, 0], r.b_tri, f"B(t) – triage nurses busy (of {p.n_nurses})", "busy nurses", "#1f77b4")
    axs[2, 0].axhline(p.n_nurses, color="gray", ls=":", lw=1)
    step(axs[2, 1], r.b_bed, f"B(t) – beds occupied (of {p.n_beds}) and doctors treating (of {p.n_doctors})", "count", "#2e8b57", show_avg=False)
    axs[2, 1].step(r.b_doc.t + [T], r.b_doc.v + [r.b_doc.v[-1]], where="post", color="#e67e22", lw=1.3, label="doctors treating")
    axs[2, 1].lines[0].set_label("beds occupied")
    axs[2, 1].axhline(p.n_beds, color="#2e8b57", ls=":", lw=1); axs[2, 1].axhline(p.n_doctors, color="#e67e22", ls=":", lw=1)
    axs[2, 1].legend(loc="lower right", fontsize=8)
    for a in axs.ravel(): a.title.set_fontsize(9.5)
    fig.tight_layout()
    if fname: fig.savefig(fname, dpi=120)
    plt.show()

def show_single(p, seed=42):
    r = run_er2(p, seed); display(metrics_table(summarize2(r))); plot_run2(r); return r

def show_ci(p, n, alpha=0.05):
    df = replicate2(p, n)
    keys = ["avg_triage_delay", "avg_bed_delay", "avg_doctor_delay", "avg_post_triage_wait", "avg_time_in_system",
            "pct_wait_gt30", "Lq_triage", "Lq_bed", "Lq_doctor", "L_system", "util_nurses", "util_beds", "util_doctors"]
    rows = []
    for k in keys:
        m, h = mean_ci(df[k], alpha); rows.append((LABELS[k], round(m, 3), round(h, 3), f"[{m-h:.2f}, {m+h:.2f}]"))
    print(f"{n} replications, {100*(1-alpha):.0f}% confidence intervals (seeds 1000…{999+n}, horizon {p.horizon:.0f} min)")
    display(pd.DataFrame(rows, columns=["metric", "mean", "± half-width", "CI"]).set_index("metric"))

# ---------- animation (also used by the panel) ----------
SEV_COL = ("#2e8b57", "#f39c12", "#c0392b")

def _assign(df, start_col, end_col, n):
    """Offline slot assignment (lowest free index) for beds / nurses so we can draw who is where."""
    ev = []
    for i, r in df.iterrows():
        if not np.isnan(r[start_col]): ev.append((r[start_col], 1, i))
        if not np.isnan(r[end_col]):   ev.append((r[end_col], 0, i))
    ev.sort(); free, slot = list(range(n)), {}
    for t, kind, i in ev:
        if kind == 0: free.append(slot[i]); free.sort()
        else: slot[i] = free.pop(0)
    return slot

def animate2(run, t_end=240.0, step=2.0, fps=10, fname=None):
    if fname is None: fname = fig_path("er_animation_v2.gif")
    df, p = run.df, run.p; inf = np.inf
    g = lambda c: df[c].fillna(inf).to_numpy()
    A, TS, TE, BS, RS, D, S = g("arrive"), g("tri_start"), g("tri_end"), g("bed_start"), g("trt_start"), g("depart"), df.sev.to_numpy()
    bed_of = _assign(df.assign(bed_end=df.depart), "bed_start", "bed_end", p.n_beds)
    nurse_of = _assign(df, "tri_start", "tri_end", p.n_nurses)
    ncols = 4; nrows = math.ceil(p.n_beds / ncols)
    fig, ax = plt.subplots(figsize=(12, 5.2)); fig.subplots_adjust(0.01, 0.01, 0.99, 0.93)
    bed_xy = lambda k: (11.0 + (k % ncols) * 1.6, 6.3 - (k // ncols) * 1.55)
    nurse_xy = lambda k: (6.35, 6.4 - k * 1.05)

    def dot(x, y, s, size=140): ax.scatter([x], [y], s=size, c=SEV_COL[s], edgecolors="k", linewidths=.5, zorder=5)
    def queue(idx, x0, y0, per_row, rows, dx=-0.36, dy=-0.5):
        for k, i in enumerate(idx[: per_row * rows]): dot(x0 + (k % per_row) * dx, y0 + (k // per_row) * dy, S[i], 95)
        if len(idx) > per_row * rows: ax.text(x0, y0 + 0.6, f"+{len(idx) - per_row * rows} more", ha="right", fontsize=9)

    def draw(t):
        ax.clear(); ax.set_xlim(0, 17); ax.set_ylim(0, 8.2); ax.axis("off")
        tq = np.where((A <= t) & (t < TS))[0]; tr = np.where((TS <= t) & (t < TE))[0]
        bq = np.where((TE <= t) & (t < BS))[0]; inbed = np.where((BS <= t) & (t < D))[0]
        treating = (RS <= t) & (t < D)
        ax.text(2.9, 7.6, "Triage queue (FCFS)", ha="center", weight="bold")
        ax.text(6.35, 7.6, f"Nurses ({p.n_nurses})", ha="center", weight="bold", fontsize=9)
        ax.text(9.0, 7.6, "Bed queue" + (" (priority)" if p.priority else ""), ha="center", weight="bold")
        ax.text(13.4, 7.6, f"Beds ({p.n_beds})  ·  doctors ({p.n_doctors}): ✚ = being treated", ha="center", weight="bold", fontsize=9.5)
        queue(tq[np.argsort(A[tq])], 5.3, 6.4, 12, 3)
        for k in range(p.n_nurses):
            x, y = nurse_xy(k); ax.add_patch(Rectangle((x - 0.45, y - 0.4), 0.9, 0.8, fc="#dbe9f6", ec="#1f4e79", lw=1.4, zorder=1))
        for i in tr: x, y = nurse_xy(nurse_of[i]); dot(x, y, S[i], 170)
        bqs = bq[np.argsort(TE[bq])] if not p.priority else bq[np.lexsort((TE[bq], 2 - S[bq]))]
        queue(bqs, 9.9, 6.3, 6, 3)
        for k in range(p.n_beds):
            x, y = bed_xy(k); ax.add_patch(Rectangle((x - 0.62, y - 0.55), 1.24, 1.1, fc="#f2f2f2", ec="#555", lw=1.3, zorder=1))
            ax.text(x, y - 0.8, f"Bed {k+1}", ha="center", fontsize=7)
        for i in inbed:
            x, y = bed_xy(bed_of[i]); dot(x, y, S[i], 260)
            if treating[i]: ax.scatter([x + 0.38], [y + 0.32], marker="P", s=110, c="#1f4e79", zorder=6)
        busy_docs = int(treating.sum()); waiting_doc = len(inbed) - busy_docs
        for s_, nm in enumerate(SEV_NAMES): dot(0.5 + s_ * 1.9, 1.3, s_, 90); ax.text(0.8 + s_ * 1.9, 1.2, nm, fontsize=9)
        ax.text(0.2, 0.2, f"t = {t:6.1f} min  ({int(t)//60} h {int(t)%60:02d} min)", fontsize=12, weight="bold")
        ax.text(16.8, 0.2, f"triage queue: {len(tq)}  ·  bed queue: {len(bq)}  ·  in bed waiting for doctor: {waiting_doc}  ·  treating: {busy_docs}  ·  done: {int(np.sum(D <= t))}",
                ha="right", fontsize=9)
        ax.set_title(f"ER – {p.n_nurses} nurse(s), {p.n_beds} beds, {p.n_doctors} doctors, mean interarrival {p.mean_iat:g} min", fontsize=11.5)

    frames = np.arange(0, t_end + 1e-9, step)
    FuncAnimation(fig, draw, frames=frames, interval=1000 / fps).save(fname, writer=PillowWriter(fps=fps), dpi=60)
    plt.close(fig); return fname

def show_anim(p, seed=42, t_end=240):
    gif = animate2(run_er2(p, seed), t_end=min(t_end, p.horizon)); display(Image(data=open(gif, "rb").read(), format="gif"))

# ---------- heatmap (also used by the panel) ----------
HEAT_METRICS = {
 "Triyaj sonrası bekleme (yatak+doktor, dk)": "avg_post_triage_wait",
 "Sistemde kalma süresi (dk)": "avg_time_in_system",
 "30 dk'dan fazla bekleyen (%)": "pct_wait_gt30",
 "Yatak kuyruğu gecikmesi (dk)": "avg_bed_delay",
 "Doktor kuyruğu gecikmesi (dk)": "avg_doctor_delay",
 "Sistemdeki ort. hasta sayısı": "L_system"}

def show_heatmap(p, beds, docs, metric_title, n):
    key = HEAT_METRICS[metric_title]
    Z = np.array([[replicate2(replace(p, n_beds=b_, n_doctors=d_), n)[key].mean() for b_ in beds] for d_ in docs])
    fig, ax = plt.subplots(figsize=(8, 5.2))
    im = ax.imshow(Z, origin="lower", cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(beds))); ax.set_xticklabels(beds); ax.set_yticks(range(len(docs))); ax.set_yticklabels(docs)
    ax.set_xlabel("beds"); ax.set_ylabel("doctors"); ax.grid(False)
    for i in range(len(docs)):
        for j in range(len(beds)):
            ax.text(j, i, f"{Z[i, j]:.1f}", ha="center", va="center", fontsize=9, color="white" if Z[i, j] > np.nanmax(Z) * .6 else "black")
    if p.n_beds in beds and p.n_doctors in docs:                    # outline the current slider setting
        ax.add_patch(Rectangle((beds.index(p.n_beds) - .5, docs.index(p.n_doctors) - .5), 1, 1, fill=False, ec="black", lw=2.5))
    fig.colorbar(im, ax=ax, fraction=0.046)
    ax.set_title(f"{metric_title}\n{p.n_nurses} nurse(s), mean interarrival {p.mean_iat:g} min, horizon {p.horizon:.0f} min, "
                 f"{'priority' if p.priority else 'FCFS'}, mean of {n} reps", fontsize=9.5)
    fig.tight_layout(); plt.show()

# ---------- widgets ----------
sty = {"description_width": "130px"}; lay = W.Layout(width="430px")
w_beds  = W.IntSlider(value=6, min=1, max=16, description="Yatak sayısı", style=sty, layout=lay)
w_docs  = W.IntSlider(value=6, min=1, max=16, description="Doktor sayısı", style=sty, layout=lay)
w_nurse = W.IntSlider(value=1, min=1, max=4, description="Triyaj hemşiresi", style=sty, layout=lay)
w_iat   = W.FloatSlider(value=3.0, min=1.0, max=10.0, step=0.5, description="Ort. varış (dk)", style=sty, layout=lay)
w_hor   = W.IntSlider(value=480, min=120, max=1440, step=60, description="Süre (dk)", style=sty, layout=lay)
w_reps  = W.IntSlider(value=30, min=5, max=200, step=5, description="Replikasyon", style=sty, layout=lay)
w_seed  = W.IntText(value=42, description="Seed (tek koşu)", style=sty, layout=W.Layout(width="250px"))
w_prio  = W.Checkbox(value=False, description="Şiddete göre öncelik (High önce)", indent=False, layout=lay)
w_hm    = W.Dropdown(options=list(HEAT_METRICS), description="Isı haritası metriği", style=sty, layout=W.Layout(width="560px"))
w_brng  = W.IntRangeSlider(value=(4, 12), min=2, max=16, step=2, description="Yatak aralığı", style=sty, layout=lay)
w_drng  = W.IntRangeSlider(value=(4, 12), min=2, max=16, step=2, description="Doktor aralığı", style=sty, layout=lay)
b_run   = W.Button(description="▶ Tek koşu", button_style="primary", icon="play")
b_ci    = W.Button(description="📊 Replikasyonlar (CI)", button_style="info")
b_anim  = W.Button(description="🎬 Animasyon", button_style="success")
b_heat  = W.Button(description="🔥 Isı haritası", button_style="danger")
b_reset = W.Button(description="↺ Baseline", button_style="warning")
out = W.Output()

def cur():
    return Params(mean_iat=w_iat.value, n_nurses=w_nurse.value, n_beds=w_beds.value, n_doctors=w_docs.value,
                  priority=w_prio.value, horizon=float(w_hor.value))

def _wrap(fn):
    def handler(_):
        for b in (b_run, b_ci, b_anim, b_heat): b.disabled = True
        with out:
            clear_output(wait=True)
            try: fn()
            finally:
                for b in (b_run, b_ci, b_anim, b_heat): b.disabled = False
    return handler

b_run.on_click(_wrap(lambda: show_single(cur(), w_seed.value)))
b_ci.on_click(_wrap(lambda: show_ci(cur(), w_reps.value)))
b_anim.on_click(_wrap(lambda: show_anim(cur(), w_seed.value)))
b_heat.on_click(_wrap(lambda: show_heatmap(cur(), list(range(w_brng.value[0], w_brng.value[1] + 1, 2)),
                                           list(range(w_drng.value[0], w_drng.value[1] + 1, 2)), w_hm.value, w_reps.value)))
def _reset(_):
    w_beds.value = w_docs.value = 6; w_nurse.value = 1; w_iat.value = 3.0; w_hor.value = 480; w_prio.value = False
b_reset.on_click(_reset)

panel = W.VBox([W.HBox([W.VBox([w_beds, w_docs, w_nurse]), W.VBox([w_iat, w_hor, w_reps])]),
                W.HBox([w_prio, w_seed]), w_hm, W.HBox([w_brng, w_drng]), W.HBox([b_run, b_ci, b_anim, b_heat, b_reset]), out])
display(panel)
''')

md(r'''
**Örnek (panelin yaptığı işin kayıtlı hali):** *yatak artsın, doktor azalsın* → 10 yatak, 4 doktor, 1 hemşire, ort. varış 3 dk.
''')

code(r'''
_ = show_single(Params(n_beds=10, n_doctors=4), seed=42)
''')

# ------------------------------------------------------------------ experiments
md(r'''
## 5. Deneyler / Experiments (CRN, 40 replikasyon, %95 CI)

### 5.1 Hemşire sayısı etkisi
Darboğaz triyaj olduğundan ikinci hemşire akışı artırır; ama odalara (yatak/doktor) giren yük de **4 → 8 erlang**'a çıkar. Yani yatak/doktor aynı kalırsa darboğaz yer değiştirir.
''')

code(r'''
N_REP = 40
scenarios = {
  "baseline: 1 nurse, 6 beds, 6 doctors": Params(),
  "2 nurses, 6 beds, 6 doctors":          Params(n_nurses=2),
  "2 nurses, 8 beds, 8 doctors":          Params(n_nurses=2, n_beds=8, n_doctors=8),
  "2 nurses, 10 beds, 10 doctors":        Params(n_nurses=2, n_beds=10, n_doctors=10),
}
cols = ["avg_triage_delay", "avg_post_triage_wait", "avg_time_in_system", "pct_wait_gt30", "L_system",
        "util_nurses", "util_beds", "util_doctors"]
rows = []
for name, p in scenarios.items():
    d = replicate2(p, N_REP); row = {"scenario": name}
    for c in cols: m, h = mean_ci(d[c]); row[c] = f"{m:.2f} ± {h:.2f}"
    rows.append(row)
display(pd.DataFrame(rows).set_index("scenario"))
''')

md(r'''
### 5.2 Yatak × Doktor ısı haritası
> 🔥 Bu bölüm sabit parametrelerle bir kez hesaplanan **statik** halidir; kendi parametrelerinizle üretmek için panelin **🔥 Isı haritası** butonunu kullanın.

**Metrik:** triyajdan sonraki ortalama bekleme (yatak + doktor kuyruğu). Solda 1 hemşire (orijinal akış ≈ 6 erlang), sağda 2 hemşire (≈ 8 erlang).
Yatak sayısı arttıkça sorun çözülmüyorsa **doktor darboğazdır**; hücre içindeki sayı dakikadır.
''')

code(r'''
BEDS = [4, 6, 8, 10, 12]; DOCS = [4, 6, 8, 10, 12]; NH = 30
fig, axs = plt.subplots(1, 2, figsize=(13, 4.8))
heat = {}
for ax, nn in zip(axs, (1, 2)):
    Z = np.zeros((len(DOCS), len(BEDS)))
    for i, d_ in enumerate(DOCS):
        for j, b_ in enumerate(BEDS):
            Z[i, j] = replicate2(Params(n_nurses=nn, n_beds=b_, n_doctors=d_), NH)["avg_post_triage_wait"].mean()
    heat[nn] = Z
    im = ax.imshow(Z, origin="lower", cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(BEDS))); ax.set_xticklabels(BEDS); ax.set_yticks(range(len(DOCS))); ax.set_yticklabels(DOCS)
    ax.set_xlabel("beds"); ax.set_ylabel("doctors"); ax.grid(False)
    ax.set_title(f"{nn} triage nurse(s): avg wait after triage (min)")
    for i in range(len(DOCS)):
        for j in range(len(BEDS)):
            ax.text(j, i, f"{Z[i, j]:.0f}", ha="center", va="center", fontsize=9,
                    color="white" if Z[i, j] > Z.max() * .6 else "black")
    fig.colorbar(im, ax=ax, fraction=0.046)
fig.suptitle(f"Mean over {NH} replications, mean interarrival 3 min, horizon 480 min", fontsize=10)
fig.tight_layout(); fig.savefig(fig_path("heatmap_beds_doctors.png"), dpi=120); plt.show()
''')

md(r'''
### 5.3 Öncelik etkisi (şiddete göre)
Odalar sıkıştığında (2 hemşire, 8 yatak, 8 doktor → ρ ≈ 1) **High** hastalara öncelik vermek, onların triyaj sonrası beklemesini azaltır; bedeli **Low** hastaların beklemesidir.
''')

code(r'''
stress = Params(n_nurses=2, n_beds=8, n_doctors=8)
fc, pr = replicate2(stress, 40), replicate2(replace(stress, priority=True), 40)
rows = []
for s, nm in enumerate(("low", "med", "high")):
    for metric, key in (("wait after triage (min)", "postwait"), ("time in system (min)", "tis")):
        a, ha = mean_ci(fc[f"{key}_{nm}"]); b, hb = mean_ci(pr[f"{key}_{nm}"])
        diff = pr[f"{key}_{nm}"].to_numpy() - fc[f"{key}_{nm}"].to_numpy(); dm, dh = mean_ci(diff)
        rows.append({"severity": SEV_NAMES[s], "metric": metric, "FCFS": f"{a:.1f} ± {ha:.1f}", "Priority": f"{b:.1f} ± {hb:.1f}",
                     "Priority − FCFS (paired)": f"{dm:+.1f} ± {dh:.1f}"})
display(pd.DataFrame(rows).set_index(["severity", "metric"]))
''')

# ------------------------------------------------------------------ animation
md(r'''
## 6. Animasyon (v2)
Yataklar numaralı kutular; yataktaki hasta **✚** işareti alınca doktor tedaviye başlamış demektir (✚ yoksa hasta yatakta doktor bekliyor). Aşağıdaki örnek "yatak artsın, doktor azalsın" senaryosunu gösterir (10 yatak, 4 doktor). Panel'deki 🎬 düğmesi aynısını istediğiniz parametrelerle üretir.
''')

code(r'''
show_anim(Params(n_beds=10, n_doctors=4), seed=42, t_end=240)
''')

md(CONCL)

nb = nbf.v4.new_notebook(); nb["cells"] = cells
nb["metadata"] = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}
nbf.write(nb, OUT); print("written", OUT, len(cells), "cells")
