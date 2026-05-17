import sys
from rng import LCG
from simulation import Simulation

WORKDAY_MINUTES = 480

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 42

print(f"Semilla: {seed}")

rng = LCG(seed=seed)
sim = Simulation(rng)
sim.schedule_next_arrival()
sim.run(until=WORKDAY_MINUTES)
sim.print_statistics()
