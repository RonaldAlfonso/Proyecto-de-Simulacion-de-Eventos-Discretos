class LCG:
    def __init__(self, seed):
        self.seed = seed
        self.a = 1664525
        self.c = 1013904223
        self.m = 2**32

    def random(self):
        self.seed = (self.a * self.seed + self.c) % self.m
        return self.seed / self.m

    def audit(self, n: int):
        suma = 0
        for _ in range(n):
            rnd = self.random()
            if rnd < 0 or rnd > 1:
                print(f"Error: {rnd} fuera de [0, 1]")
            suma += rnd
        media = suma / n
        error_abs = abs(0.5 - media)
        error_rel = error_abs / 0.5
        print(f"Media: {media:.6f} (esperada 0.5) | "
              f"Error abs: {error_abs:.6f} | "
              f"Error rel: {error_rel * 100:.4f}%")