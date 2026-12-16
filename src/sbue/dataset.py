"""Construcción de las tablas del dataset a partir de los episodios registrados.

Regla de alineación: la fila t une el estado obs_t, la acción t, la fila t del
tracker y el estado siguiente obs_{t+1}. Las unidades son °C y fracciones 0–1.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from sbue.jobs import NEW_TEST, NEW_TRAIN
from sbue.obsmap import DAMPER, OUTSIDE_FIELD, REHEAT, ObsMap

K0 = 273.15
HORIZON = 12  # una hora
TEST_BUILDING = "building_train_7"
TRAINVAL = ["building_train_1", "building_train_2", "building_train_4",
            "building_train_5", "building_train_8", *NEW_TRAIN]
TEST = [TEST_BUILDING, *NEW_TEST]
POLICIES = ["pid_water", "fixed_setpoint", "all_off", "explorer", "v1", "pid", "bang_bang",
            "explorer_v1"]
STATIONS = ["atlanta", "denver", "fairbanks", "phoenix", "singapore"]  # las del kit
NEW_STATION = "minneapolis"  # solo en los escenarios nuevos (M4) y siempre de test
SAMPLE_ROWS = 200_000
SEED = 42

# Las 9 magnitudes de reward_components (el décimo campo es el timestamp).
COMPONENTS = ["agent_reward", "productivity_reward", "electricity_energy_cost",
              "natural_gas_energy_cost", "carbon_emitted", "normalized_productivity_regret",
              "normalized_energy_cost", "normalized_carbon_emission", "total_occupancy"]

COLS_A = {
    "building": "category", "weather": "category", "station": "category", "policy": "category",
    "episode_id": "category", "step": "int32", "timestamp": "datetime64[ns]", "hour": "int8",
    "dow": "int8", "is_weekday": "bool", "comfort_now": "int8", "comfort_soon": "int8",
    "occupants": "float32", "outside_temp_c": "float32", "vav_id": "category",
    "ahu_id": "category", "ahu_zone_count": "int16", "zone_temp_c": "float32",
    "band_low_c": "float32", "band_high_c": "float32", "dist_to_band_c": "float32",
    "damper_obs_frac": "float32", "reheat_obs_frac": "float32", "damper_cmd_frac": "float32",
    "reheat_cmd_frac": "float32", "ahu_on_cmd": "int8", "ahu_sat_cmd_c": "float32",
    "ahu_pressure_cmd_frac": "float32", "ahu_recirc_cmd_frac": "float32", "hw_pump_cmd": "int8",
    "hw_temp_cmd_c": "float32", "ahu_supply_temp_c": "float32", "zone_temp_next_c": "float32",
    "dT_next": "float32", "out_of_band_next_1h": "Int8", "valid_cls": "bool",
    "split": "category", "cv_group": "Int8",
}
COLS_B = (
    ["building", "weather", "station", "policy", "episode_id", "step", "timestamp", "hour", "dow",
     "is_weekday", "comfort_now", "comfort_soon", "occupants", "outside_temp_c", "reward"]
    + COMPONENTS
    + ["n_ahu_on", "mean_zone_temp_c", "min_zone_temp_c", "max_zone_temp_c",
       "n_zones_out_of_band", "worst_dist_to_band_c", "hw_pump_cmd", "hw_temp_cmd_c", "split"]
)


def split_of(building: str, station: str = "") -> str:
    return "test" if building in TEST or station == NEW_STATION else "trainval"


def dist_to_band(temp, low, high):
    """>0 por encima de la banda, <0 por debajo, 0 dentro."""
    return np.where(temp > high, temp - high, np.where(temp < low, temp - low, 0.0))


class Episode:
    """Un episodio registrado, cargado en memoria y en unidades físicas."""

    def __init__(self, carpeta: Path):
        self.meta = json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))
        self.building, self.weather = self.meta["building"], self.meta["weather"]
        self.policy, self.steps = self.meta["policy"], int(self.meta["steps"])
        self.station = self.weather.split("_")[0]
        self.episode_id = f"{self.building}/{self.weather}/{self.policy}"
        self.om = om = ObsMap(self.meta)
        obs = np.load(carpeta / "obs.npy").astype(np.float64)
        cont, self.disc = np.load(carpeta / "act_cont.npy"), np.load(carpeta / "act_disc.npy")
        self.tracker = pd.read_parquet(carpeta / "tracker.parquet")
        if not (len(obs) - 1 == len(cont) == len(self.disc) == len(self.tracker) == self.steps):
            raise ValueError(f"Longitudes incoherentes en {carpeta}")

        # (pasos + 1, zonas): incluyen obs_{t+1} del último paso.
        self.temp = om.zone_temps_K(obs) - K0
        self.low = obs[:, om.zone_array("obs_heat_sp")] - K0
        self.high = obs[:, om.zone_array("obs_cool_sp")] - K0
        self.dist = dist_to_band(self.temp, self.low, self.high)

        o = obs[:-1]
        self.hour, self.dow = om.hour(o), om.dow(o)
        self.now = o[:, om.building["comfort_mode_now"]].round()
        self.soon = o[:, om.building["comfort_mode_soon"]].round()
        self.occupants = o[:, om.building["num_occupants"]]
        self.outside = o[:, om.building[OUTSIDE_FIELD]] - K0
        self.damper_obs = (o[:, om.zone_array("obs_damper")] + 1) / 2
        self.reheat_obs = (o[:, om.zone_array("obs_reheat")] + 1) / 2
        self.damper_cmd = om.to_native(DAMPER, cont[:, om.zone_array("act_damper")])
        self.reheat_cmd = om.to_native(REHEAT, cont[:, om.zone_array("act_reheat")])
        self.sat_cmd = np.column_stack([
            om.to_native(f"{a.ahu_id}_supply_air_temperature_setpoint", cont[:, a.act_temp]) - K0
            for a in om.ahus])
        # Presión como fracción del rango nativo.
        self.press_cmd = (cont[:, [a.act_pressure for a in om.ahus]] + 1) / 2
        self.recirc_cmd = np.column_stack([
            om.to_native(f"{a.ahu_id}_recirculation_percentage_command", cont[:, a.act_recirc])
            for a in om.ahus])
        self.water_cmd = om.to_native("supply_water_temperature_setpoint",
                                      cont[:, om.water_temp]) - K0
        self.supply = np.column_stack([
            self.tracker[f"ahu_supply_temp_{a.ahu_id.removeprefix('ahu_')}"] for a in om.ahus]) - K0
        ts = pd.to_datetime(self.tracker["timestamp"])
        self.timestamp = (ts.dt.tz_localize(None) if ts.dt.tz is not None else ts).to_numpy(
            dtype="datetime64[ns]")

    def out_of_band_next(self) -> tuple[np.ndarray, np.ndarray]:
        """1 si la zona sale de su banda en algún paso t+1…t+12, y su validez."""
        fuera = self.dist != 0
        y = np.zeros((self.steps, self.om.V), dtype=bool)
        valido = np.arange(self.steps) < self.steps - HORIZON
        for t in np.flatnonzero(valido):
            y[t] = fuera[t + 1:t + 1 + HORIZON].any(axis=0)
        return y, valido


def zone_step_table(ep: Episode) -> pd.DataFrame:
    """Tabla A de un episodio: una fila por paso y zona."""
    T, V, om = ep.steps, ep.om.V, ep.om
    pos = om.zone_array("ahu_pos")
    cuenta = np.array([len(a.vavs) for a in om.ahus])

    def paso(x):  # un valor por paso
        return np.repeat(np.asarray(x), V)

    def zona(x):  # un valor por zona
        return np.tile(np.asarray(x), T)

    def fijo(valor, categorias):
        return pd.Categorical.from_codes(np.full(T * V, categorias.index(valor)), categorias)

    y, valido = ep.out_of_band_next()
    y_cls = pd.array(y.ravel().astype("int8"), dtype="Int8")
    y_cls[~paso(valido)] = pd.NA
    parte = split_of(ep.building, ep.station)
    grupo = TRAINVAL.index(ep.building) if parte == "trainval" else None
    datos = {
        "building": fijo(ep.building, sorted([*TRAINVAL, *TEST])),
        "weather": pd.Categorical([ep.weather]).repeat(T * V),
        "station": fijo(ep.station, [*STATIONS, NEW_STATION]), "policy": fijo(ep.policy, POLICIES),
        "episode_id": pd.Categorical([ep.episode_id]).repeat(T * V),
        "step": paso(np.arange(T)), "timestamp": paso(ep.timestamp),
        "hour": paso(ep.hour), "dow": paso(ep.dow), "is_weekday": paso(ep.dow < 5),
        "comfort_now": paso(ep.now), "comfort_soon": paso(ep.soon),
        "occupants": paso(ep.occupants), "outside_temp_c": paso(ep.outside),
        "vav_id": pd.Categorical(zona(om.zone_ids)),
        "ahu_id": pd.Categorical(zona([z.ahu_id for z in om.zones])),
        "ahu_zone_count": zona(cuenta[pos]),
        "zone_temp_c": ep.temp[:-1].ravel(), "band_low_c": ep.low[:-1].ravel(),
        "band_high_c": ep.high[:-1].ravel(), "dist_to_band_c": ep.dist[:-1].ravel(),
        "damper_obs_frac": ep.damper_obs.ravel(), "reheat_obs_frac": ep.reheat_obs.ravel(),
        "damper_cmd_frac": ep.damper_cmd.ravel(), "reheat_cmd_frac": ep.reheat_cmd.ravel(),
        "ahu_on_cmd": ep.disc[:, pos].ravel(), "ahu_sat_cmd_c": ep.sat_cmd[:, pos].ravel(),
        "ahu_pressure_cmd_frac": ep.press_cmd[:, pos].ravel(),
        "ahu_recirc_cmd_frac": ep.recirc_cmd[:, pos].ravel(),
        "hw_pump_cmd": paso(ep.disc[:, om.water_run]), "hw_temp_cmd_c": paso(ep.water_cmd),
        "ahu_supply_temp_c": ep.supply[:, pos].ravel(),
        "zone_temp_next_c": ep.temp[1:].ravel(),
        "dT_next": (ep.temp[1:] - ep.temp[:-1]).ravel(),
        "out_of_band_next_1h": y_cls, "valid_cls": paso(valido),
        "split": fijo(parte, ["trainval", "test"]),
        "cv_group": pd.array([grupo], dtype="Int8").repeat(T * V),
    }
    return pd.DataFrame(datos).astype(COLS_A)[list(COLS_A)]


def building_step_table(ep: Episode) -> pd.DataFrame:
    """Tabla B de un episodio: una fila por paso."""
    T, dist, temp = ep.steps, ep.dist[:-1], ep.temp[:-1]
    peor = dist[np.arange(T), np.abs(dist).argmax(axis=1)]
    df = pd.DataFrame({
        "building": ep.building, "weather": ep.weather, "station": ep.station, "policy": ep.policy,
        "episode_id": ep.episode_id, "step": np.arange(T, dtype="int32"),
        "timestamp": ep.timestamp, "hour": ep.hour.astype("int8"), "dow": ep.dow.astype("int8"),
        "is_weekday": ep.dow < 5, "comfort_now": ep.now.astype("int8"),
        "comfort_soon": ep.soon.astype("int8"), "occupants": ep.occupants.astype("float32"),
        "outside_temp_c": ep.outside.astype("float32"),
        "reward": ep.tracker["reward"].to_numpy(),
        **{c: ep.tracker[c].to_numpy() for c in COMPONENTS},
        "n_ahu_on": ep.disc[:, :ep.om.K].sum(axis=1).astype("int16"),
        "mean_zone_temp_c": temp.mean(axis=1).astype("float32"),
        "min_zone_temp_c": temp.min(axis=1).astype("float32"),
        "max_zone_temp_c": temp.max(axis=1).astype("float32"),
        "n_zones_out_of_band": (dist != 0).sum(axis=1).astype("int16"),
        "worst_dist_to_band_c": peor.astype("float32"),
        "hw_pump_cmd": ep.disc[:, ep.om.water_run].astype("int8"),
        "hw_temp_cmd_c": ep.water_cmd.astype("float32"),
        "split": split_of(ep.building, ep.station),
    })
    return df[COLS_B]


def static_rows(ep: Episode) -> pd.DataFrame:
    """Parte fija de la tabla C: una fila por zona del edificio."""
    om = ep.om
    cuenta = {a.ahu_id: len(a.vavs) for a in om.ahus}
    return pd.DataFrame([{
        "building": ep.building, "vav_id": z.vav_id, "room_id": z.room_id, "ahu_id": z.ahu_id,
        "ahu_zone_count": cuenta[z.ahu_id], "K": om.K, "V": om.V,
        "num_floors": ep.meta["num_floors"], "split": split_of(ep.building)} for z in om.zones])


def passive_parts(ep: Episode) -> dict:
    """Lo que aporta un episodio `all_off` a la firma térmica de cada zona."""
    return {"building": ep.building, "vavs": ep.om.zone_ids, "dT": ep.temp[1:] - ep.temp[:-1],
            "delta": ep.outside[:, None] - ep.temp[:-1], "vacio": ep.occupants < 0.5}


def thermal_signature(partes: list[dict]) -> pd.DataFrame:
    """Firma térmica por zona, uniendo los episodios `all_off` de cada edificio."""
    filas = []
    for b in sorted({p["building"] for p in partes}):
        suyas = [p for p in partes if p["building"] == b]
        dT = np.concatenate([p["dT"] for p in suyas])
        x = np.concatenate([p["delta"] for p in suyas])
        vacio = np.concatenate([p["vacio"] for p in suyas])
        xc, yc = x - x.mean(axis=0), dT - dT.mean(axis=0)
        var = (xc**2).sum(axis=0)
        acople = np.divide((xc * yc).sum(axis=0), var, out=np.full_like(var, np.nan), where=var > 0)
        deriva = dT[vacio].mean(axis=0) * HORIZON  # °C por paso → °C por hora
        for i, vav in enumerate(suyas[0]["vavs"]):
            filas.append({"building": b, "vav_id": vav, "passive_drift_c_per_h": deriva[i],
                          "passive_coupling": acople[i], "drift_std": dT[:, i].std()})
    return pd.DataFrame(filas, columns=["building", "vav_id", "passive_drift_c_per_h",
                                        "passive_coupling", "drift_std"])


def _schema_a() -> pa.Schema:
    """Esquema fijo, para escribir episodio a episodio sin cargar todo en memoria."""
    tipos = {"category": pa.dictionary(pa.int32(), pa.string()), "bool": pa.bool_(),
             "datetime64[ns]": pa.timestamp("ns"), "Int8": pa.int8()}
    return pa.schema([(c, tipos.get(t) or pa.from_numpy_dtype(np.dtype(t)))
                      for c, t in COLS_A.items()])


def build_tables(raw: Path, out: Path, log=print) -> dict:
    """Construye las tablas A, B y C. Devuelve los tamaños."""
    carpetas = sorted(p.parent for p in raw.glob("*/*/*/meta.json"))
    if not carpetas:
        raise FileNotFoundError(f"No hay episodios en {raw}")
    out.mkdir(parents=True, exist_ok=True)
    tablas_b, fijas, pasivas, n_a = [], {}, [], 0
    tmp = out / "zona_paso.parquet.tmp"
    esquema = _schema_a()
    with pq.ParquetWriter(tmp, esquema, compression="zstd") as w:
        for i, c in enumerate(carpetas, 1):
            ep = Episode(c)
            a = zone_step_table(ep)
            w.write_table(pa.Table.from_pandas(a, schema=esquema, preserve_index=False))
            n_a += len(a)
            tablas_b.append(building_step_table(ep))
            fijas.setdefault(ep.building, static_rows(ep))
            if ep.policy == "all_off":
                pasivas.append(passive_parts(ep))
            log(f"[{i}/{len(carpetas)}] {ep.episode_id}: {len(a):,} filas")

    b = pd.concat(tablas_b, ignore_index=True)
    for col in ("building", "weather", "station", "policy", "episode_id", "split"):
        b[col] = b[col].astype("category")
    b.to_parquet(out / "edificio_paso.parquet", compression="zstd", index=False)
    c = pd.concat(fijas.values(), ignore_index=True).merge(
        thermal_signature(pasivas), on=["building", "vav_id"], how="left")
    c.to_parquet(out / "zona_estatica.parquet", compression="zstd", index=False)
    # La tabla A se publica la última: es la señal de trabajo hecho.
    tmp.replace(out / "zona_paso.parquet")
    return {"episodios": len(carpetas), "zona_paso": n_a, "edificio_paso": len(b),
            "zona_estatica": len(c)}


def iter_episodios(tabla: Path, columnas: list[str] | None = None):
    """Recorre la tabla A episodio a episodio (un grupo de filas cada uno)."""
    f = pq.ParquetFile(tabla)
    for g in range(f.num_row_groups):
        yield f.read_row_group(g, columns=columnas).to_pandas()


def _elegir_filas(f: pq.ParquetFile, n: int, seed: int, filtro: str | None,
                  paso_min: int) -> list[np.ndarray]:
    """Filas de cada grupo para una muestra de n, proporcional por episodio."""
    validas = []
    for g in range(f.num_row_groups):
        t = f.read_row_group(g, columns=["split", "step"]).to_pandas()
        validas.append(np.flatnonzero((t["step"] >= paso_min)
                                      & ((t["split"] == filtro) if filtro else True)))
    tam = np.array([len(v) for v in validas])
    if tam.sum() <= n:
        return validas
    # Reparto exacto: parte entera y, lo que falte, a los restos mayores.
    ideal = n * tam / tam.sum()
    cupo = np.floor(ideal).astype(int)
    cupo[np.argsort(cupo - ideal, kind="stable")[:n - cupo.sum()]] += 1
    rng = np.random.default_rng(seed)
    return [np.sort(rng.choice(v, c, replace=False)) if c else v[:0]
            for v, c in zip(validas, cupo)]


def sample_rows(tabla: Path, n: int, columnas: list[str] | None = None, seed: int = SEED,
                filtro: str | None = None, con_retardos: bool = False) -> pa.Table:
    """Muestra de una tabla A que no cabe en memoria, proporcional por episodio.

    Al conservar la proporción de cada episodio conserva también la de cada edificio,
    clima y política. Si la tabla tiene menos de n filas válidas, las devuelve todas.
    Con `con_retardos` añade antes los retardos de `features.py`, que en una muestra
    de filas sueltas ya no se podrían calcular, y solo elige filas que los tengan.
    """
    from sbue.features import LAGS, anadir_retardos

    f, partes = pq.ParquetFile(tabla), []
    for g, filas in enumerate(_elegir_filas(f, n, seed, filtro, max(LAGS) if con_retardos else 0)):
        if not len(filas):
            continue
        grupo = f.read_row_group(g, columns=columnas)
        if con_retardos:
            df = anadir_retardos(grupo.to_pandas()).sort_index()
            for k in LAGS:
                grupo = grupo.append_column(
                    f"zone_temp_lag{k}_c",
                    pa.array(df[f"zone_temp_lag{k}_c"], pa.float32(), from_pandas=True))
        partes.append(grupo.take(pa.array(filas)))
    return pa.concat_tables(partes).unify_dictionaries()


def write_row_sample(tabla: Path, destino: Path, n: int, **kw) -> int:
    """Guarda en `destino` una muestra de `sample_rows`. Devuelve sus filas."""
    muestra = sample_rows(tabla, n, **kw)
    pq.write_table(muestra, destino, compression="zstd")
    return len(muestra)
