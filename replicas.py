import math
from rng import LCG
from simulation import Simulation

N_REPLICAS = 30
WORKDAY = 480

# Tabla de valores críticos t (IC 95%, dos colas, alpha=0.025) por grados de libertad
_T_TABLE = {
    1: 12.706, 2: 4.303,  3: 3.182,  4: 2.776,  5: 2.571,
    6: 2.447,  7: 2.365,  8: 2.306,  9: 2.262, 10: 2.228,
   15: 2.131, 20: 2.086, 25: 2.060, 29: 2.045, 30: 2.042,
   40: 2.021, 60: 2.000, 120: 1.980,
}


def t_critical(df):
    if df in _T_TABLE:
        return _T_TABLE[df]
    keys = sorted(_T_TABLE.keys())
    for i, k in enumerate(keys):
        if df < k:
            if i == 0:
                return _T_TABLE[k]
            lo, hi = keys[i - 1], k
            ratio = (df - lo) / (hi - lo)
            return _T_TABLE[lo] + ratio * (_T_TABLE[hi] - _T_TABLE[lo])
    return 1.96


def mean(data):
    return sum(data) / len(data)


def std(data):
    m = mean(data)
    return math.sqrt(sum((x - m) ** 2 for x in data) / (len(data) - 1))


def confidence_interval(data):
    n = len(data)
    m = mean(data)
    s = std(data)
    t = t_critical(n - 1)
    margin = t * s / math.sqrt(n)
    return m, margin, m - margin, m + margin


def print_ci(label, data, fmt=".2f"):
    m, margin, lo, hi = confidence_interval(data)
    print(f"  {label}: {m:{fmt}}  ±  {margin:{fmt}}   [{lo:{fmt}}, {hi:{fmt}}]")


# ==========================================================
# CORRER REPLICAS
# ==========================================================

print(f"Corriendo {N_REPLICAS} réplicas (jornada {WORKDAY} min)...")
print()

profits        = []
completed      = []
avg_systems    = []
avg_waits      = []
seller_q_avgs  = []
tech_q_avgs    = []
spec_q_avgs    = []
seller_q_maxs  = []
tech_q_maxs    = []
type_counts    = {1: [], 2: [], 3: [], 4: []}

for seed in range(N_REPLICAS):
    rng = LCG(seed=seed)
    sim = Simulation(rng, verbose=False)
    sim.schedule_next_arrival()
    sim.run(until=WORKDAY)

    profits.append(sim.total_profit)
    completed.append(sim.clients_completed)

    if sim.clients_completed > 0:
        avg_systems.append(sim.total_time_in_system / sim.clients_completed)
        avg_waits.append(sim.total_waiting_time / sim.clients_completed)

    seller_q_avgs.append(sim.seller_tracker.average_length(sim.clock))
    tech_q_avgs.append(sim.tech_tracker.average_length(sim.clock))
    spec_q_avgs.append(sim.spec_tracker.average_length(sim.clock))
    seller_q_maxs.append(sim.seller_tracker.max_length)
    tech_q_maxs.append(sim.tech_tracker.max_length)

    for tipo in range(1, 5):
        type_counts[tipo].append(sim.service_type_counts[tipo])

# ==========================================================
# RESULTADOS
# ==========================================================

print("=" * 62)
print(f"RESULTADOS — {N_REPLICAS} RÉPLICAS   (Intervalo de confianza 95%)")
print("=" * 62)
print()

print("MÉTRICAS GENERALES")
print_ci("Ganancia total ($)           ", profits)
print_ci("Clientes completados         ", completed)
print_ci("Tiempo prom. en sistema (min)", avg_systems)
print_ci("Tiempo prom. de espera  (min)", avg_waits)

print()
print("CLIENTES POR TIPO DE SERVICIO")
labels = {1: "Tipo 1 — Garantía     ", 2: "Tipo 2 — Sin garantía ",
          3: "Tipo 3 — Cambio equipo", 4: "Tipo 4 — Venta equipo "}
for tipo, label in labels.items():
    print_ci(label, type_counts[tipo])

print()
print("COLAS — LONGITUD PROMEDIO (ponderada en el tiempo)")
print_ci("Cola vendedor    ", seller_q_avgs, fmt=".4f")
print_ci("Cola técnico     ", tech_q_avgs,   fmt=".4f")
print_ci("Cola especialista", spec_q_avgs,   fmt=".4f")

print()
print("DISTRIBUCIÓN DE GANANCIAS")
profits_sorted = sorted(profits)
print(f"  Mínima : ${profits_sorted[0]:.2f}")
print(f"  Máxima : ${profits_sorted[-1]:.2f}")
print(f"  Mediana: ${profits_sorted[N_REPLICAS // 2]:.2f}")
print(f"  Desv.  : ${std(profits):.2f}")
