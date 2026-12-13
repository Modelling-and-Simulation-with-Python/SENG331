import sys, os
import nbformat as nbf

OUT = sys.argv[1]
CONCL = open(os.path.join(os.path.dirname(__file__), "conclusions.md"), encoding="utf-8").read() \
    if os.path.exists(os.path.join(os.path.dirname(__file__), "conclusions.md")) else "_(sonuçlar çalıştırmadan sonra eklenecek)_"

cells = []
def md(t): cells.append(nbf.v4.new_markdown_cell(t.strip("\n")))
def code(t): cells.append(nbf.v4.new_code_cell(t.strip("\n")))

# ---------------------------------------------------------------- 0. Title
md(r'''
# SENG 331 – Term Project: Emergency Room with Triage and Limited Beds
**Discrete-Event Simulation with SimPy** · Project 1

**Grup / Group:** Yusuf Buğra Yaman (260201312), Zeynep Sude Develi (230204049), Ahmet Talha Akyol (230201006)

Bu notebook şunları içerir / This notebook contains:

1. Problem tanımı ve varsayımlar (Problem definition & assumptions)
2. **Event Graph** (olay çizgesi)
3. SimPy modeli (kodlar açıklamalı)
4. Tek koşu: tüm çıktı metrikleri, **Q(t)** ve **B(t)** grafikleri
5. Doğrulama (validation) kontrolleri
6. Çoklu replikasyon, güven aralıkları (CI) ve hedef hata payı β için replikasyon sayısı
7. Faktör deneyleri: oda sayısı (4, 8) × varış hızı (ortalama 6, 3 dk)
8. **Animasyon** (bonus %10)
9. Sonuçlar ve yorum

> Kurulum: `pip install simpy numpy pandas scipy matplotlib pillow`
''')

# ---------------------------------------------------------------- 1. Problem
md(r'''
## 1. Problem ve Varsayımlar / Problem & Assumptions

Hastalar acil servise gelir → **1 triyaj hemşiresi** (FCFS kuyruk) → **6 tedavi odası** (her birinde 1 doktor; oda boş değilse **bekleme kuyruğu**).
*Patients arrive, are assessed by one triage nurse (FCFS), then wait in a holding queue until one of the 6 treatment rooms is free.*

| Girdi / Input | Dağılım / Distribution |
|---|---|
| Varışlar arası süre (interarrival) | Exponential, ortalama 3 dk |
| Şiddet (severity) | Low / Medium / High, olasılık 0.5 / 0.3 / 0.2 |
| Triyaj süresi | Triangular(min 2, mode 4, max 6) dk |
| Tedavi süresi | Low: N(15, 3) · Medium: N(25, 5) · High: N(45, 8) dk |

**Modelleme kararları (spesifikasyon bunları belirtmiyor, biz seçtik):**

* **Kuyruk disiplini:** Her iki kuyruk da FCFS. Şiddet sadece **tedavi süresini** etkiler, öncelik vermez (metinde öncelikli kuyruk yok).
* **Simülasyon türü: terminating (sonlanan).** Servis boş ve hasta yok durumunda başlar, **480 dk (8 saatlik vardiya)** sonra durur. Neden: verilen parametrelerle sistem kararlı hale gelmez (aşağıya bakın), bu yüzden "steady-state" ortalaması anlamsızdır; horizon `Params.horizon` ile değiştirilebilir.
* **Normal dağılım** negatif değer üretebilir; süreyi en az 0.5 dk'ya kırpıyoruz (N(15,3) için P(<0) ≈ 3·10⁻⁷, etkisi ihmal edilebilir).
* **"30 dakikadan fazla bekleyen hasta %'si":** Hastanın **toplam kuyruk beklemesi** (triyaj kuyruğu + oda bekleme kuyruğu) > 30 dk. Simülasyon bittiğinde hâlâ bekleyen hastalar için o ana kadarki bekleme süresi 30 dk'yı geçtiyse "evet" sayılır (sağdan kesilmiş/censored veri hatasını önler). Spesifikasyonun farklı okunuşları için aynı yüzde **her kuyruk için ayrı ayrı** (sadece triyaj kuyruğu, sadece oda kuyruğu) da raporlanır.
* **Ortalama gecikme (delay)** = hizmete *başlayan* hastaların kuyruk bekleme ortalaması. **Time-average Q(t), L(t)** ise tüm horizon üzerinden integral alınarak hesaplanır.
* **Ortalama sistemde kalma süresi** = horizon içinde taburcu olan (sistemi terk eden) hastalar üzerinden.

### ⚠️ Yük analizi / Load analysis (önemli bulgu)
Ortalama tedavi süresi = 0.5·15 + 0.3·25 + 0.2·45 = **24 dk**.

| | ρ (kullanım) |
|---|---|
| Triyaj hemşiresi, varış ort. 3 dk | 4 / 3 = **1.33 > 1** → triyaj kuyruğu sürekli büyür |
| Triyaj hemşiresi, varış ort. 6 dk | 4 / 6 = 0.67 |
| Odalar (varışların hepsi odalara ulaşırsa), 3 dk | 8 erlang → 4 oda: 2.0, 6 oda: 1.33, 8 oda: 1.0 |
| Odalar, 6 dk | 4 erlang → 4 oda: 1.0, 6 oda: 0.67, 8 oda: 0.5 |

*Varış ortalaması 3 dk iken **darboğaz triyaj hemşiresidir**: oda sayısını artırmak triyaj gecikmesini düzeltmez.*
''')

# ---------------------------------------------------------------- 2. Event graph
md(r'''
## 2. Event Graph (Olay Çizgesi)

**Durum değişkenleri / State variables**

* `Qn` = triyaj kuyruğundaki hasta sayısı, `Bn` ∈ {0,1} = hemşire meşgul mü
* `Qr` = oda bekleme kuyruğundaki hasta sayısı, `Rf` = boş oda sayısı (`Bo = n_rooms − Rf` meşgul oda)
* `N` = sistemdeki toplam hasta sayısı

**Olaylar / Events:** `Run` (başlangıç), `Arrive`, `StartTriage`, `EndTriage`, `StartTreatment`, `EndTreatment`, `End` (`t = 480`'de simülasyon sonu).

**Kenarlar / Edges** (kenar etiketi = gecikme; kesikli çizgi = koşullu kenar, `[ ]` içinde koşul)

| Kaynak → Hedef | Gecikme | Koşul |
|---|---|---|
| Run → Arrive | 0 | – |
| Run → End | 480 | – (simülasyon sonu) |
| Arrive → Arrive | Exp(3) | – (sonraki varış) |
| Arrive → StartTriage | 0 | hemşire boş (`Bn = 0`) |
| StartTriage → EndTriage | Tri(2,4,6) | – |
| EndTriage → StartTriage | 0 | triyaj kuyruğu dolu (`Qn > 0`) |
| EndTriage → StartTreatment | 0 | boş oda var (`Rf > 0`) |
| StartTreatment → EndTreatment | N(μₛ, σₛ), şiddete göre | – |
| EndTreatment → StartTreatment | 0 | oda kuyruğu dolu (`Qr > 0`) |
''')

code(r'''
import math, os
import numpy as np, pandas as pd, simpy
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch
from scipy import stats
from dataclasses import dataclass, replace

plt.rcParams.update({"figure.dpi": 110, "axes.grid": True, "grid.alpha": .3})

def fig_path(name):
    """Save into ../figures when running from notebooks/, otherwise current directory."""
    d = os.path.join("..", "figures")
    return os.path.join(d, name) if os.path.isdir(d) else name

def draw_event_graph(path=None):
    """Draws the event graph of the ER model (matplotlib only, no Graphviz needed)."""
    if path is None: path = fig_path("event_graph.png")
    fig, ax = plt.subplots(figsize=(16, 7.0))
    ax.set_xlim(-2.6, 17.6); ax.set_ylim(-5.0, 3.6); ax.axis("off"); ax.grid(False)
    X = dict(Run=-1.2, Arrive=2.2, StartTriage=5.7, EndTriage=9.2, StartTreatment=12.7, EndTreatment=16.2)
    label = dict(Run="Run", Arrive="Arrive", StartTriage="Start\nTriage", EndTriage="End\nTriage",
                 StartTreatment="Start\nTreatment", EndTreatment="End\nTreatment")
    R = 0.8
    for k, x in X.items():
        ax.add_patch(Circle((x, 0), R, fc="#e8f1fb", ec="#1f4e79", lw=1.8, zorder=3))
        ax.text(x, 0, label[k], ha="center", va="center", fontsize=9.5, weight="bold", zorder=4)
    # End event node (terminating horizon)
    ax.add_patch(Circle((X["Run"], -2.4), 0.68, fc="#fdecea", ec="#b3361b", lw=1.8, zorder=3))
    ax.text(X["Run"], -2.4, "End", ha="center", va="center", fontsize=9.5, weight="bold", zorder=4)
    ax.add_patch(FancyArrowPatch((X["Run"], -R), (X["Run"], -2.4 + 0.68), arrowstyle="-|>",
                                 mutation_scale=16, lw=1.6, color="#222", zorder=2))
    ax.text(X["Run"] + 0.18, -1.26, "480", ha="left", va="center", fontsize=9)

    def arrow(a, b, dashed=False, rad=0.0, ya=0, yb=0, shrinkA=0, shrinkB=0):
        xa = X[a] + (R if X[b] > X[a] else -R) if rad == 0 else X[a] + (-0.35 if X[b] < X[a] else 0.35)
        xb = X[b] - (R if X[b] > X[a] else -R) if rad == 0 else X[b] + (0.35 if X[b] < X[a] else -0.35)
        p = FancyArrowPatch((xa, ya), (xb, yb), arrowstyle="-|>", mutation_scale=16,
                            lw=1.6, ls="--" if dashed else "-", color="#222",
                            connectionstyle=f"arc3,rad={rad}", zorder=2)
        ax.add_patch(p)

    mid = lambda a, b: (X[a] + X[b]) / 2
    # forward edges
    arrow("Run", "Arrive");                       ax.text(mid("Run", "Arrive"), 0.25, "0", ha="center", fontsize=9)
    arrow("Arrive", "StartTriage", dashed=True)
    ax.text(mid("Arrive", "StartTriage"), 0.25, "0", ha="center", fontsize=9)
    ax.text(mid("Arrive", "StartTriage"), -0.45, "[Bn = 0]", ha="center", fontsize=8.5, style="italic")
    arrow("StartTriage", "EndTriage");            ax.text(mid("StartTriage", "EndTriage"), 0.25, "Tri(2,4,6)", ha="center", fontsize=9)
    arrow("EndTriage", "StartTreatment", dashed=True)
    ax.text(mid("EndTriage", "StartTreatment"), 0.25, "0", ha="center", fontsize=9)
    ax.text(mid("EndTriage", "StartTreatment"), -0.45, "[Rf > 0]", ha="center", fontsize=8.5, style="italic")
    arrow("StartTreatment", "EndTreatment")
    ax.text(mid("StartTreatment", "EndTreatment"), 0.25, "N(μs,σs)", ha="center", fontsize=9)
    ax.text(mid("StartTreatment", "EndTreatment"), -0.45, "by severity", ha="center", fontsize=8, style="italic")
    # back edges (curved, below)
    arrow("EndTriage", "StartTriage", dashed=True, rad=-0.55, ya=-0.62, yb=-0.62)
    ax.text(mid("StartTriage", "EndTriage"), -2.1, "0   [Qn > 0]", ha="center", fontsize=8.5, style="italic")
    arrow("EndTreatment", "StartTreatment", dashed=True, rad=-0.55, ya=-0.62, yb=-0.62)
    ax.text(mid("StartTreatment", "EndTreatment"), -2.1, "0   [Qr > 0]", ha="center", fontsize=8.5, style="italic")
    # self loop on Arrive
    ax.add_patch(FancyArrowPatch((X["Arrive"] - 0.4, 0.7), (X["Arrive"] + 0.4, 0.7), arrowstyle="-|>",
                                 mutation_scale=16, lw=1.6, color="#222", connectionstyle="arc3,rad=-1.6", zorder=2))
    ax.text(X["Arrive"], 1.95, "Exp(3)", ha="center", fontsize=9)

    # state changes
    sc = {"Arrive": ("Qn ← Qn+1\nN ← N+1", -1.45),
          "StartTriage": ("Qn ← Qn−1\nBn ← 1", 1.05),
          "EndTriage": ("Bn ← 0\nQr ← Qr+1", 1.05),
          "StartTreatment": ("Qr ← Qr−1\nRf ← Rf−1", 1.05),
          "EndTreatment": ("Rf ← Rf+1\nN ← N−1", 1.05)}
    for k, (txt, y) in sc.items():
        ax.text(X[k], y, txt, ha="center", va="bottom" if y > 0 else "top", fontsize=8.3,
                bbox=dict(boxstyle="round,pad=0.25", fc="#fff8e1", ec="#c9a227", lw=.8))
    ax.text(-2.4, -3.7,
            "Solid arrow: unconditional edge · Dashed arrow: conditional edge [condition] · Edge label: delay\n"
            "Qn/Bn: triage queue length / nurse busy · Qr: room-queue length · Rf: free rooms · N: patients in system · "
            "End: terminates simulation at t = 480 min.\n"
            "Run initial state: Qn = Qr = N = 0, Bn = 0, Rf = n_rooms.",
            fontsize=9, va="top")
    ax.set_title("Event Graph – Emergency Room with Triage and Limited Beds", fontsize=13, weight="bold")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.show()

draw_event_graph()
''')

# ---------------------------------------------------------------- 3. Model
md(r'''
## 3. SimPy Modeli / SimPy Model

* `simpy.Resource(env, 1)` → triyaj hemşiresi (kendi FCFS kuyruğu var)
* `simpy.Resource(env, n_rooms)` → tedavi odaları (bekleme kuyruğu = Resource'un FCFS kuyruğu)
* `StepMonitor` → her durum değişiminde `(zaman, değer)` kaydeder; bu **adım fonksiyonlarının** (Q(t), B(t), N(t)) integrali alınarak time-average hesaplanır, örnekleme hatası yoktur.
* **Common Random Numbers (CRN):** Her rastgele kaynak için ayrı bir bağımsız akış (arrival, severity, triage, treatment) kullanılır ve her hastanın tüm özellikleri varış anında çekilir. Böylece farklı senaryolar **aynı hasta akışıyla** karşılaştırılır (varyans azaltma, eşleştirilmiş karşılaştırma).

*Her replikasyon farklı tohum (seed) ile çalışır; aynı seed farklı senaryolarda aynı hastaları üretir.*
''')

code(r'''
SEV_NAMES = ("Low", "Medium", "High")

@dataclass(frozen=True)
class Params:
    mean_iat: float = 3.0                         # mean interarrival time (min)
    n_rooms: int = 6                              # treatment rooms (1 physician each)
    sev_probs: tuple = (0.5, 0.3, 0.2)            # P(Low), P(Medium), P(High)
    tri_params: tuple = (2.0, 4.0, 6.0)           # Triangular(min, mode, max)
    treat_params: tuple = ((15, 3), (25, 5), (45, 8))  # N(mu, sigma) per severity
    horizon: float = 480.0                        # simulation length (min) = 8-hour shift
    min_treat: float = 0.5                        # truncation of the normal draws

class StepMonitor:
    """Records a piecewise-constant state variable X(t) at every change (coalescing same-timestamp transitions)."""
    def __init__(self, env, init=0):
        self.env, self.t, self.v = env, [0.0], [init]
    def add(self, d):
        now = self.env.now
        if self.t[-1] == now:
            self.v[-1] += d
        else:
            self.t.append(now)
            self.v.append(self.v[-1] + d)
    def time_average(self, T):
        t = np.array(self.t + [T], float); v = np.array(self.v, float)
        return float(np.sum(v * np.diff(t)) / T)
    def cumulative_average(self, T, scale=1.0, n_grid=400):
        t = np.array(self.t + [T], float); v = np.array(self.v, float) / scale
        area = np.concatenate(([0.0], np.cumsum(v * np.diff(t))))
        grid = np.union1d(t, np.linspace(0.0, T, n_grid))
        a_grid = np.interp(grid, t, area)
        with np.errstate(divide="ignore", invalid="ignore"):
            avg = np.where(grid > 0, a_grid / grid, v[0])
        return grid, avg
    def maximum(self):
        return max(self.v)

class Run:  # container for one replication's raw output
    pass

def run_er(p: Params, seed: int) -> Run:
    env = simpy.Environment()
    # independent random streams -> Common Random Numbers across scenarios
    rng_arr, rng_sev, rng_tri, rng_trt = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(4)]

    nurse = simpy.Resource(env, capacity=1)            # triage nurse (FCFS queue)
    rooms = simpy.Resource(env, capacity=p.n_rooms)    # treatment rooms (FCFS holding queue)
    q_tri, b_tri = StepMonitor(env), StepMonitor(env)  # Qn(t), Bn(t)
    q_room, b_room = StepMonitor(env), StepMonitor(env)  # Qr(t), Bo(t) = busy rooms
    n_sys = StepMonitor(env)                           # N(t)
    patients = []

    def patient(pid, sev, tri_time, treat_time):
        rec = dict(id=pid, sev=sev, arrive=env.now, tri_start=np.nan, tri_end=np.nan,
                   trt_start=np.nan, depart=np.nan)
        patients.append(rec)
        n_sys.add(+1); q_tri.add(+1)                   # event: Arrive
        with nurse.request() as req:                   # wait for the triage nurse
            yield req
            rec["tri_start"] = env.now                 # event: StartTriage
            q_tri.add(-1); b_tri.add(+1)
            yield env.timeout(tri_time)
            rec["tri_end"] = env.now                   # event: EndTriage
            b_tri.add(-1)
        q_room.add(+1)                                 # join the holding queue
        with rooms.request() as req:                   # wait for a free room
            yield req
            rec["trt_start"] = env.now                 # event: StartTreatment
            q_room.add(-1); b_room.add(+1)
            yield env.timeout(treat_time)
            rec["depart"] = env.now                    # event: EndTreatment
            b_room.add(-1); n_sys.add(-1)

    def arrivals():
        pid = 0
        while True:                                    # first patient arrives at t = 0 (Run -> Arrive, delay 0)
            sev = int(rng_sev.choice(3, p=p.sev_probs))
            tri_time = rng_tri.triangular(*p.tri_params)            # numpy order: (left, mode, right)
            mu, sd = p.treat_params[sev]
            treat_time = max(p.min_treat, rng_trt.normal(mu, sd))
            env.process(patient(pid, sev, tri_time, treat_time))
            pid += 1
            yield env.timeout(rng_arr.exponential(p.mean_iat))      # Arrive -> Arrive

    env.process(arrivals())
    env.run(until=p.horizon)

    r = Run()
    r.p, r.df = p, pd.DataFrame(patients)
    r.q_tri, r.b_tri, r.q_room, r.b_room, r.n_sys = q_tri, b_tri, q_room, b_room, n_sys
    return r

def summarize(r: Run) -> dict:
    """All required output metrics of one replication."""
    p, df, T = r.p, r.df, r.p.horizon
    started_tri = df["tri_start"].notna(); started_trt = df["trt_start"].notna(); departed = df["depart"].notna()
    tri_delay = (df["tri_start"] - df["arrive"])[started_tri]
    room_delay = (df["trt_start"] - df["tri_end"])[started_trt]
    tis = (df["depart"] - df["arrive"])[departed]

    # % of patients whose total queueing wait exceeds 30 min (censoring-safe, see Section 1)
    tri_w = np.where(started_tri, df["tri_start"] - df["arrive"], T - df["arrive"])
    room_w = np.where(started_trt, df["trt_start"] - df["tri_end"],
                      np.where(df["tri_end"].notna(), T - df["tri_end"], 0.0))
    total_lb = tri_w + room_w
    determined = started_trt | (total_lb > 30)
    pct30 = 100.0 * np.mean(total_lb[determined] > 30) if determined.any() else np.nan
    # the same percentage for each queue separately (alternative reading of the spec)
    det_tri = started_tri.to_numpy() | (tri_w > 30)
    pct30_tri = 100.0 * np.mean(tri_w[det_tri] > 30) if det_tri.any() else np.nan
    triaged = df["tri_end"].notna().to_numpy()
    det_room = triaged & (started_trt.to_numpy() | (room_w > 30))
    pct30_room = 100.0 * np.mean(room_w[det_room] > 30) if det_room.any() else np.nan

    return dict(
        avg_triage_delay=tri_delay.mean() if len(tri_delay) else np.nan,
        avg_room_delay=room_delay.mean() if len(room_delay) else np.nan,
        avg_time_in_system=tis.mean() if len(tis) else np.nan,
        pct_wait_gt30=pct30, pct_tri_gt30=pct30_tri, pct_room_gt30=pct30_room,
        Lq_triage=r.q_tri.time_average(T), Lq_room=r.q_room.time_average(T), L_system=r.n_sys.time_average(T),
        util_nurse=r.b_tri.time_average(T), util_rooms=r.b_room.time_average(T) / p.n_rooms,
        max_Qn=r.q_tri.maximum(), max_Qr=r.q_room.maximum(),
        n_arrived=len(df), n_departed=int(departed.sum()), n_in_system_end=int(len(df) - departed.sum()),
    )

def replicate(p, n, seed0=1000, start=0):
    """n independent replications (seeds seed0+start ... seed0+start+n-1)."""
    return pd.DataFrame([summarize(run_er(p, seed0 + start + i)) for i in range(n)])

def mean_ci(x, alpha=0.05):
    x = np.asarray(x, float); n = len(x)
    h = stats.t.ppf(1 - alpha / 2, n - 1) * x.std(ddof=1) / math.sqrt(n)
    return x.mean(), h
''')

# ---------------------------------------------------------------- 4. Single run
md(r'''
## 4. Tek Koşu: Metrikler ve Grafikler / Single Run
Başlangıç (baseline): 6 oda, ortalama varış aralığı 3 dk, seed = 42.
''')

code(r'''
BASE = Params()
run1 = run_er(BASE, seed=42)
m1 = summarize(run1)

labels = {
 "avg_triage_delay": "Average delay in triage queue (min)",
 "avg_room_delay": "Average delay in room (holding) queue (min)",
 "avg_time_in_system": "Average time in system (min, departed patients)",
 "pct_wait_gt30": "% patients waiting > 30 min (total queue wait)",
 "pct_tri_gt30": "% patients waiting > 30 min in triage queue",
 "pct_room_gt30": "% patients waiting > 30 min in room queue",
 "Lq_triage": "Time-average number in triage queue",
 "Lq_room": "Time-average number in room queue",
 "L_system": "Time-average number in system",
 "util_nurse": "Utilization – triage nurse",
 "util_rooms": "Utilization – treatment rooms (avg busy / rooms)",
 "max_Qn": "Max triage queue length", "max_Qr": "Max room queue length",
 "n_arrived": "Patients arrived", "n_departed": "Patients departed", "n_in_system_end": "Patients still in system at t = 480",
}
pd.DataFrame({"value": {labels[k]: round(v, 3) for k, v in m1.items()}})
''')

code(r'''
def plot_run(r, fname=None):
    if fname is None: fname = fig_path("single_run_plots.png")
    T = r.p.horizon
    fig, axs = plt.subplots(3, 2, figsize=(14, 10))
    def step(ax, mon, title, ylabel, color, scale=1.0, avg_label="running time-avg"):
        t_step = mon.t + [T]; v_step = [x / scale for x in mon.v] + [mon.v[-1] / scale]
        ax.step(t_step, v_step, where="post", color=color, lw=1.4, label="instantaneous")
        gt, ga = mon.cumulative_average(T, scale=scale)
        ax.plot(gt, ga, color="#1f2a30", ls="--", lw=1.3, label=f"{avg_label} ({ga[-1]:.2f})")
        ax.set_title(title); ax.set_xlabel("time (min)"); ax.set_ylabel(ylabel); ax.set_xlim(0, T)
        ax.legend(loc="best", fontsize=8.5)
    step(axs[0, 0], r.q_tri, "Q(t) – triage queue", "patients waiting", "#c0392b")
    step(axs[0, 1], r.q_room, "Q(t) – room (holding) queue", "patients waiting", "#d35400")
    step(axs[1, 0], r.b_tri, "B(t) – triage nurse utilization (1 = busy)", "utilization / busy", "#1f77b4", avg_label="time-avg util")
    axs[1, 0].set_yticks([0, 0.5, 1.0]); axs[1, 0].set_ylim(-0.05, 1.12)
    step(axs[1, 1], r.b_room, f"B(t)/c – treatment rooms (of {r.p.n_rooms}, utilization)", "fraction busy (B(t)/c)", "#2e8b57",
         scale=r.p.n_rooms, avg_label="time-avg util")
    axs[1, 1].set_ylim(-0.05, 1.12); axs[1, 1].axhline(1.0, color="gray", ls=":", lw=1)
    step(axs[2, 0], r.n_sys, "N(t) – patients in system", "patients", "#6c3483")
    d = r.df.dropna(subset=["depart"]).copy(); d["tis"] = d["depart"] - d["arrive"]
    for s, c in zip(range(3), ("#2e8b57", "#e69f00", "#c0392b")):
        axs[2, 1].hist(d.loc[d.sev == s, "tis"], bins=15, alpha=.6, color=c, label=SEV_NAMES[s])
    axs[2, 1].set_title("Time in system of departed patients, by severity"); axs[2, 1].set_xlabel("minutes"); axs[2, 1].legend()
    fig.tight_layout(); fig.savefig(fname, dpi=130); plt.show()

plot_run(run1)
''')

md(r'''
**Okuma / Reading the plots:** Q(t) (triyaj) sürekli yukarı gider çünkü hemşire (ρ = 1.33) varışlara yetişemez. B(t) hemşire için neredeyse hep 1'dir (doyma). Odalar hemşirenin ürettiği ~0.25 hasta/dk ile beslendiğinden (≈ 6 erlang) 6 odanın kullanımı da yüksektir.
''')

# ---------------------------------------------------------------- 5. Validation
md(r'''
## 5. Doğrulama / Validation
İki bağımsız kontrol / Two independent checks:

1. **İç tutarlılık (Little / alan eşitliği):** N(t) eğrisinin altındaki alan, her hastanın sistemde geçirdiği sürenin toplamına eşit olmalıdır (aynı şey Qn ve Qr için de geçerli).
2. **Analitik karşılaştırma:** Varış ort. 6 dk iken triyaj kuyruğu bir **M/G/1** kuyruğudur. Pollaczek–Khinchine: Wq = λ·E[S²] / (2(1−ρ)). Triangular(2,4,6) için E[S] = 4, Var = 2/3, E[S²] = 16.667, λ = 1/6, ρ = 2/3 → **Wq ≈ 4.17 dk**. Uzun bir koşu (horizon = 200 000 dk) bu değere yaklaşmalıdır.
''')

code(r'''
# --- check 1: area under curves == sum of individual times (exact identity) ---
r, T = run1, run1.p.horizon
df = r.df
area_N = r.n_sys.time_average(T) * T
sum_tis = (np.where(df.depart.notna(), df.depart, T) - df.arrive).sum()
area_Qn = r.q_tri.time_average(T) * T
sum_wn = (np.where(df.tri_start.notna(), df.tri_start, T) - df.arrive).sum()
area_Qr = r.q_room.time_average(T) * T
sum_wr = (np.where(df.trt_start.notna(), df.trt_start, T) - df.tri_end)[df.tri_end.notna()].sum()
print(f"Area under N(t)  = {area_N:10.3f} | sum of times in system = {sum_tis:10.3f}")
print(f"Area under Qn(t) = {area_Qn:10.3f} | sum of triage waits    = {sum_wn:10.3f}")
print(f"Area under Qr(t) = {area_Qr:10.3f} | sum of room waits      = {sum_wr:10.3f}")
assert np.allclose([area_N, area_Qn, area_Qr], [sum_tis, sum_wn, sum_wr]), "monitor/ledger mismatch!"

# --- check 2: M/G/1 theory for the triage queue when interarrival mean = 6 and rooms are plentiful ---
lam, ES, ES2 = 1/6, 4.0, 4.0**2 + 2/3
Wq_theory = lam * ES2 / (2 * (1 - lam * ES))
long_p = replace(BASE, mean_iat=6.0, n_rooms=8, horizon=200_000.0)
sim = [summarize(run_er(long_p, 7000 + i))["avg_triage_delay"] for i in range(5)]
print(f"\nTriage delay, M/G/1 theory: {Wq_theory:.3f} min | simulation (5 long runs): {np.mean(sim):.3f} ± {np.std(sim, ddof=1)/np.sqrt(5):.3f} min")
''')

# ---------------------------------------------------------------- 6. Replications
md(r'''
## 6. Replikasyonlar, Güven Aralığı ve Replikasyon Sayısı

**Adımlar / Steps**

1. **Pilot:** n₀ = 10 bağımsız replikasyon → her kuyruğun ortalama gecikmesi için %95 CI:  x̄ ± t₍ₙ₋₁, 1−α/2₎ · s/√n
2. **Hedef hata payı β** (mutlak, dakika) belirle. Gereken replikasyon sayısı (Law & Kelton):
   n\* = min{ i ≥ n₀ : t₍ᵢ₋₁, 1−α/2₎ · √(S²(n₀)/i) ≤ β }
3. n\* kadar replikasyon çalıştır, gerçek yarı genişliği (half-width) kontrol et, sağlanmıyorsa n\*'yı güncelle (döngü).

İki kuyruk için de β sağlanmalı → n\* = max(n\*_triage, n\*_room).
''')

code(r'''
ALPHA = 0.05          # 95 % confidence
BETA = 2.0            # target half-width (min) for the average delay of each queue
N0 = 10               # pilot replications
QUEUES = {"avg_triage_delay": "Triage queue", "avg_room_delay": "Room (holding) queue"}

def required_reps(x, beta, alpha=ALPHA):
    x = np.asarray(x, float); n0 = len(x); s2 = x.var(ddof=1)
    i = n0
    while stats.t.ppf(1 - alpha / 2, i - 1) * math.sqrt(s2 / i) > beta:
        i += 1
    return i

def ci_table(df, alpha=ALPHA):
    rows = []
    for c, name in QUEUES.items():
        m, h = mean_ci(df[c], alpha)
        rows.append(dict(queue=name, n=len(df), mean=m, half_width=h, CI_low=m - h, CI_high=m + h))
    return pd.DataFrame(rows).round(3)

pilot = replicate(BASE, N0)
print(f"PILOT: n0 = {N0} replications, {100*(1-ALPHA):.0f}% CI")
display(ci_table(pilot))
print("Required replications for beta = %.1f min -> " % BETA,
      {name: required_reps(pilot[c], BETA) for c, name in QUEUES.items()})
''')

code(r'''
# iterate: run n*, re-estimate variance, extend if the target half-width is still not met
reps = pilot.copy()
while True:
    n_req = max(required_reps(reps[c], BETA) for c in QUEUES)
    if n_req <= len(reps):
        break
    extra = replicate(BASE, n_req - len(reps), start=len(reps))
    reps = pd.concat([reps, extra], ignore_index=True)

N_STAR = len(reps)
print(f"Final number of replications n* = {N_STAR}  (beta = {BETA} min, {100*(1-ALPHA):.0f}% confidence)")
print("\nAdjusted confidence intervals for the average delay in each queue:")
display(ci_table(reps))

print("\nBaseline (6 rooms, mean interarrival 3 min) – all outputs, mean ± 95% half-width over n* replications:")
out = []
for c in ["avg_triage_delay", "avg_room_delay", "avg_time_in_system", "pct_wait_gt30", "pct_tri_gt30", "pct_room_gt30", "Lq_triage", "Lq_room",
          "L_system", "util_nurse", "util_rooms", "n_arrived", "n_departed", "n_in_system_end"]:
    m, h = mean_ci(reps[c]); out.append((labels[c], round(m, 3), round(h, 3)))
display(pd.DataFrame(out, columns=["metric", "mean", "± half-width"]).set_index("metric"))

# how the half-width shrinks with n
ns = np.arange(N0, N_STAR + 1)
fig, ax = plt.subplots(1, 1, figsize=(7, 3.6))
for c, name in QUEUES.items():
    ax.plot(ns, [mean_ci(reps[c][:n])[1] for n in ns], label=name)
ax.axhline(BETA, color="k", ls="--", lw=1, label=f"β = {BETA}")
ax.set_xlabel("replications n"); ax.set_ylabel("CI half-width (min)"); ax.set_title("CI half-width vs. number of replications"); ax.legend()
fig.tight_layout(); plt.show()
''')

# ---------------------------------------------------------------- 7. Factors
md(r'''
## 7. Faktör Deneyleri / Factor Experiments

**Faktörler:** oda sayısı ∈ {4, 8} ve ortalama varış aralığı ∈ {6, 3} dk (2² faktöriyel tasarım); referans için **6 oda (baseline)** de eklendi.
Her senaryo **aynı n\* replikasyon ve aynı seed'lerle** (CRN) çalıştırılır → farklar eşleştirilmiş (paired) analiz edilir.
''')

code(r'''
ROOMS, IATS = (4, 6, 8), (6.0, 3.0)
scen = {(r_, a_): replicate(replace(BASE, n_rooms=r_, mean_iat=a_), N_STAR) for r_ in ROOMS for a_ in IATS}

METRICS = ["avg_triage_delay", "avg_room_delay", "avg_time_in_system", "pct_wait_gt30",
           "Lq_triage", "Lq_room", "L_system", "util_nurse", "util_rooms"]
rows = []
for (r_, a_), d in scen.items():
    row = {"rooms": r_, "mean interarrival (min)": a_}
    for c in METRICS:
        m, h = mean_ci(d[c]); row[c] = f"{m:.2f} ± {h:.2f}"
    rows.append(row)
table = pd.DataFrame(rows).sort_values(["mean interarrival (min)", "rooms"], ascending=[False, True]).set_index(["mean interarrival (min)", "rooms"])
print(f"Mean ± 95% half-width over {N_STAR} replications per scenario (horizon = {BASE.horizon:.0f} min)")
display(table)
''')

code(r'''
# bar charts with 95% CI error bars
fig, axs = plt.subplots(1, 4, figsize=(17, 4))
show = [("avg_triage_delay", "Avg triage delay (min)"), ("avg_room_delay", "Avg room-queue delay (min)"),
        ("avg_time_in_system", "Avg time in system (min)"), ("pct_wait_gt30", "% waiting > 30 min")]
w = 0.26
for ax, (c, ttl) in zip(axs, show):
    for j, r_ in enumerate(ROOMS):
        ms = [mean_ci(scen[(r_, a_)][c]) for a_ in IATS]
        ax.bar(np.arange(len(IATS)) + (j - 1) * w, [m for m, _ in ms], w, yerr=[h for _, h in ms], capsize=3, label=f"{r_} rooms")
    ax.set_xticks(range(len(IATS))); ax.set_xticklabels([f"interarrival {a:g} min" for a in IATS]); ax.set_title(ttl)
axs[0].legend(); fig.tight_layout(); plt.show()
''')

md(r'''
### 2² faktöriyel etkiler (CRN ile eşleştirilmiş)
* **Oda etkisi** = 8 oda − 4 oda (iki varış hızının ortalaması)
* **Varış etkisi** = (ort. varış aralığı 3 dk) − (6 dk)  → yük artışı
* **Etkileşim** = oda etkisinin varış hızıyla değişimi / 2

Her replikasyonda hesaplanıp %95 CI verilir; CI sıfırı içermiyorsa etki istatistiksel olarak anlamlıdır.
''')

code(r'''
def effects(c):
    y = lambda r_, a_: scen[(r_, a_)][c].to_numpy()
    e_rooms = ((y(8, 6.0) - y(4, 6.0)) + (y(8, 3.0) - y(4, 3.0))) / 2
    e_load  = ((y(4, 3.0) - y(4, 6.0)) + (y(8, 3.0) - y(8, 6.0))) / 2
    e_inter = ((y(8, 3.0) - y(4, 3.0)) - (y(8, 6.0) - y(4, 6.0))) / 2
    return {"rooms 4→8": e_rooms, "interarrival 6→3": e_load, "interaction": e_inter}

rows = []
for c in ["avg_triage_delay", "avg_room_delay", "avg_time_in_system", "pct_wait_gt30", "L_system"]:
    for name, e in effects(c).items():
        m, h = mean_ci(e)
        rows.append({"output": c, "effect": name, "estimate": round(m, 2), "95% CI": f"[{m-h:.2f}, {m+h:.2f}]",
                     "significant": "yes" if (m - h > 0 or m + h < 0) else "no"})
display(pd.DataFrame(rows).set_index(["output", "effect"]))
''')

# ---------------------------------------------------------------- 8. Animation
md(r'''
## 8. Animasyon (2D) – Bonus
Bir koşunun hasta kayıtlarından (varış, triyaj başlangıcı/bitişi, tedavi başlangıcı/bitişi) 2D animasyon üretilir.
**Renkler:** yeşil = Low, turuncu = Medium, kırmızı = High. Sol: triyaj kuyruğu → hemşire → oda bekleme kuyruğu → sağ: tedavi odaları (boş oda gri).
GIF dosyası `er_animation.gif` olarak da kaydedilir (ders sunumunda kullanılabilir). Senaryoyu `ANIM_PARAMS` ile değiştirebilirsiniz.
''')

code(r'''
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Rectangle
from IPython.display import Image, display

SEV_COL = ("#2e8b57", "#f39c12", "#c0392b")

def assign_rooms(df, n_rooms):
    """Offline room assignment (lowest free room index) so we can draw who sits where."""
    ev = []
    for i, r in df.iterrows():
        if not np.isnan(r.trt_start): ev.append((r.trt_start, 1, i))
        if not np.isnan(r.depart):    ev.append((r.depart, 0, i))
    ev.sort()                                      # departures (0) before starts (1) at equal time
    free, room = list(range(n_rooms)), {}
    for t, kind, i in ev:
        if kind == 0: free.append(room[i]); free.sort()
        else:         room[i] = free.pop(0)
    return room

def animate_er(run, t_end=240.0, step=2.0, fname=None, fps=10):
    if fname is None: fname = fig_path("er_animation.gif")
    df, p = run.df, run.p
    inf = np.inf
    A  = df.arrive.to_numpy(); TS = df.tri_start.fillna(inf).to_numpy(); TE = df.tri_end.fillna(inf).to_numpy()
    RS = df.trt_start.fillna(inf).to_numpy(); D = df.depart.fillna(inf).to_numpy(); S = df.sev.to_numpy()
    room_of = assign_rooms(df, p.n_rooms)
    fig, ax = plt.subplots(figsize=(12, 4.8)); fig.subplots_adjust(0.01, 0.01, 0.99, 0.93)

    def dot(x, y, s, size=140): ax.scatter([x], [y], s=size, c=SEV_COL[s], edgecolors="k", linewidths=.5, zorder=5)
    def queue(idx, x0, y0, per_row=10, rows=2, dx=-0.36, dy=-0.5):
        shown = idx[: per_row * rows]
        for k, i in enumerate(shown): dot(x0 + (k % per_row) * dx, y0 + (k // per_row) * dy, S[i], 100)
        if len(idx) > len(shown): ax.text(x0 + (per_row - 1) * dx, y0 + 0.75, f"+{len(idx) - len(shown)} more", ha="right", fontsize=9)

    def draw(t):
        ax.clear(); ax.set_xlim(0, 17); ax.set_ylim(0, 8.2); ax.axis("off")
        in_tq = np.where((A <= t) & (t < TS))[0]; in_tr = np.where((TS <= t) & (t < TE))[0]
        in_rq = np.where((TE <= t) & (t < RS))[0]; in_rm = np.where((RS <= t) & (t < D))[0]
        done = int(np.sum(D <= t))
        # zones
        ax.text(3.6, 7.6, "Triage queue (FCFS)", ha="center", weight="bold")
        ax.text(6.35, 7.0, "Triage nurse", ha="center", weight="bold", fontsize=9)
        ax.text(9.1, 7.6, "Holding queue", ha="center", weight="bold")
        ax.text(13.6, 7.6, f"Treatment rooms ({p.n_rooms})", ha="center", weight="bold")
        queue(in_tq[np.argsort(A[in_tq])], 5.4, 6.2, per_row=12, rows=3)  # triage queue rows (right-aligned to the nurse)
        ax.add_patch(Rectangle((5.8, 5.0), 1.1, 1.4, fc="#dbe9f6", ec="#1f4e79", lw=1.6, zorder=1))
        for i in in_tr: dot(6.35, 5.7, S[i], 220)
        queue(in_rq[np.argsort(TE[in_rq])], 10.3, 5.7, per_row=8, rows=3)
        ncols = math.ceil(p.n_rooms / 2)
        for k in range(p.n_rooms):
            cx, cy = 11.6 + (k % ncols) * 1.7, 4.4 - (k // ncols) * 2.4 + 1.2
            ax.add_patch(Rectangle((cx - 0.7, cy - 0.7), 1.4, 1.4, fc="#f2f2f2", ec="#555", lw=1.4, zorder=1))
            ax.text(cx, cy - 0.95, f"Room {k+1}", ha="center", fontsize=8)
        for i in in_rm:
            k = room_of[i]; cx, cy = 11.6 + (k % ncols) * 1.7, 4.4 - (k // ncols) * 2.4 + 1.2
            dot(cx, cy, S[i], 300)
        # legend + counters
        for s_, nm in enumerate(SEV_NAMES): dot(0.5 + s_ * 1.9, 1.2, s_, 90); ax.text(0.8 + s_ * 1.9, 1.1, nm, fontsize=9)
        ax.text(0.2, 0.2, f"t = {t:6.1f} min  ({int(t)//60:d} h {int(t)%60:02d} min)", fontsize=12, weight="bold")
        ax.text(16.8, 0.2, f"in triage queue: {len(in_tq)}   in holding queue: {len(in_rq)}   in rooms: {len(in_rm)}   treated: {done}",
                ha="right", fontsize=10)
        ax.set_title(f"Emergency Room simulation – {p.n_rooms} rooms, mean interarrival {p.mean_iat:g} min", fontsize=12)

    frames = np.arange(0, t_end + 1e-9, step)
    FuncAnimation(fig, lambda t: draw(t), frames=frames, interval=1000 / fps).save(fname, writer=PillowWriter(fps=fps), dpi=60)
    plt.close(fig)
    return fname

ANIM_PARAMS = replace(BASE)                 # e.g. replace(BASE, n_rooms=8, mean_iat=6.0)
gif = animate_er(run_er(ANIM_PARAMS, seed=42), t_end=240, step=2.0)
display(Image(data=open(gif, "rb").read(), format="gif"))
''')

# ---------------------------------------------------------------- 9. Conclusions
md(CONCL)

nb = nbf.v4.new_notebook(); nb["cells"] = cells
nb["metadata"] = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}
nbf.write(nb, OUT)
print("written", OUT, len(cells), "cells")
