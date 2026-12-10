# SENG 331 – Emergency Room with Triage and Limited Beds

Term project (Project 1): discrete-event simulation with SimPy.

**Group:** Yusuf Buğra Yaman (260201312), Zeynep Sude Develi (230204049), Ahmet Talha Akyol (230201006)

## Contents
| Path | What it is |
|---|---|
| `notebooks/ER_Triage_Simulation.ipynb` | Main submission: event graph, SimPy model, Q(t)/B(t) plots, confidence intervals, number of replications, factor experiments, animation |
| `notebooks/ER_Triage_Simulation_v2_interactive.ipynb` | Extension: beds and doctors as separate resources, button/slider control panel, heat map |
| `slides/ER_Simulation_Presentation.pptx` | Class presentation (10 slides) |
| `figures/` | Event graphs, plots, heat map, animations (GIF) |
| `src/` | Scripts that generate the notebooks and the slides |

## Run
```
pip install simpy numpy pandas scipy matplotlib pillow ipywidgets
jupyter lab
```
Open a notebook and run all cells. The button panel in the v2 notebook needs a live Jupyter kernel.

## Model summary
- Arrivals: Exp(mean 3 min). Severity Low/Medium/High: 0.5/0.3/0.2.
- One triage nurse (Tri(2,4,6)), then 6 treatment rooms. Treatment: N(15,3), N(25,5), N(45,8).
- Terminating simulation, 480 min (8-hour shift). FCFS queues. Common random numbers across scenarios.
