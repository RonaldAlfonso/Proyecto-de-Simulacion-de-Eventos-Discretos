import math
from rng import LCG
from distributions import uniform, exponential, positive_normal

N = 100_000


def check(label, media, esperada, desv, tol_media=0.05, tol_desv=0.1):
    ok_media = abs(media - esperada) / esperada < tol_media
    ok_desv = abs(desv - tol_desv) / tol_desv < tol_media if tol_desv > 0 else True
    marca = "OK" if ok_media else "FALLO"
    print(f"  [{marca}] Media={media:.4f} (esperada {esperada:.4f})")


def stats(valores):
    n = len(valores)
    media = sum(valores) / n
    varianza = sum((x - media) ** 2 for x in valores) / n
    return media, math.sqrt(varianza)


# ============================================================
# LCG — verificar uniformidad en [0, 1]
# ============================================================

print("=" * 55)
print("LCG — Generador de números pseudoaleatorios")
print("=" * 55)

rng = LCG(seed=42)
rng.audit(N)

# Prueba de rango: ningún valor fuera de [0, 1]
rng2 = LCG(seed=99)
fuera_rango = sum(1 for _ in range(N) if not (0 <= rng2.random() <= 1))
print(f"  Valores fuera de [0,1] en {N} muestras: {fuera_rango}  "
      f"({'OK' if fuera_rango == 0 else 'FALLO'})")


# ============================================================
# UNIFORME U(a, b)
# ============================================================

print()
print("=" * 55)
print("UNIFORME  U(3, 7)  —  esperado: media=5.0, desv=1.155")
print("=" * 55)

rng = LCG(seed=42)
vals = [uniform(rng, 3, 7) for _ in range(N)]
media, desv = stats(vals)
print(f"  Media  : {media:.4f}  (esperada 5.0000)")
print(f"  Desv   : {desv:.4f}  (esperada 1.1547)")
fuera = sum(1 for v in vals if v < 3 or v > 7)
print(f"  Fuera de [3,7]: {fuera}  ({'OK' if fuera == 0 else 'FALLO'})")


# ============================================================
# EXPONENCIAL — media 20 min (técnicos)
# ============================================================

print()
print("=" * 55)
print("EXPONENCIAL  λ=1/20  —  esperado: media=20.0, desv=20.0")
print("=" * 55)

rng = LCG(seed=42)
vals = [exponential(rng, 1 / 20) for _ in range(N)]
media, desv = stats(vals)
print(f"  Media  : {media:.4f}  (esperada 20.0000)")
print(f"  Desv   : {desv:.4f}  (esperada 20.0000)")
negativos = sum(1 for v in vals if v < 0)
print(f"  Negativos: {negativos}  ({'OK' if negativos == 0 else 'FALLO'})")


# ============================================================
# EXPONENCIAL — media 15 min (especialista)
# ============================================================

print()
print("=" * 55)
print("EXPONENCIAL  λ=1/15  —  esperado: media=15.0, desv=15.0")
print("=" * 55)

rng = LCG(seed=42)
vals = [exponential(rng, 1 / 15) for _ in range(N)]
media, desv = stats(vals)
print(f"  Media  : {media:.4f}  (esperada 15.0000)")
print(f"  Desv   : {desv:.4f}  (esperada 15.0000)")
negativos = sum(1 for v in vals if v < 0)
print(f"  Negativos: {negativos}  ({'OK' if negativos == 0 else 'FALLO'})")


# ============================================================
# NORMAL POSITIVA — N(5, 2) (vendedores)
# ============================================================

print()
print("=" * 55)
print("NORMAL POSITIVA  N(5, 2)  —  esperado: media≈5.0, desv≈2.0")
print("=" * 55)

rng = LCG(seed=42)
vals = [positive_normal(rng, 5, 2) for _ in range(N)]
media, desv = stats(vals)
print(f"  Media  : {media:.4f}  (esperada ~5.0000)")
print(f"  Desv   : {desv:.4f}  (esperada ~2.0000)")
negativos = sum(1 for v in vals if v <= 0)
print(f"  Valores <= 0: {negativos}  ({'OK' if negativos == 0 else 'FALLO'})")


# ============================================================
# PROBABILIDADES DE TIPO DE SERVICIO
# ============================================================

print()
print("=" * 55)
print("TIPOS DE SERVICIO — probabilidades esperadas:")
print("  Tipo 1: 45%  Tipo 2: 25%  Tipo 3: 10%  Tipo 4: 20%")
print("=" * 55)

rng = LCG(seed=42)
conteos = {1: 0, 2: 0, 3: 0, 4: 0}
for _ in range(N):
    u = rng.random()
    if u < 0.45:
        conteos[1] += 1
    elif u < 0.70:
        conteos[2] += 1
    elif u < 0.80:
        conteos[3] += 1
    else:
        conteos[4] += 1

esperadas = {1: 0.45, 2: 0.25, 3: 0.10, 4: 0.20}
for tipo, cnt in conteos.items():
    prop = cnt / N
    esperada = esperadas[tipo]
    diff = abs(prop - esperada)
    marca = "OK" if diff < 0.01 else "FALLO"
    print(f"  [{marca}] Tipo {tipo}: {prop:.4f}  (esperada {esperada:.4f})")

print()
print("Pruebas completadas.")
