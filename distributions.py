from rng import LCG
import math
def uniform(rand:LCG, a:float, b:float) -> float:
    u = rand.random()
    return a + (b - a) * u

def exponential(rng: LCG, lambd: float) -> float:
    u = rng.random()
    while u == 1:
        u = rng.random()
    return -math.log(1 - u) / lambd

def normal(rng, mu, sigma):
    u1 = rng.random()
    u2 = rng.random()

    while u1 == 0:
        u1 = rng.random()

    z = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)

    return mu + sigma * z


def positive_normal(rng, mu, sigma):
    while True:
        x = normal(rng, mu, sigma)

        if x > 0:
            return x