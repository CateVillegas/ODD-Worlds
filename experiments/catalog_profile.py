"""Perfil del snapshot del catálogo: de dónde salen los números que cita
la documentación sobre los datos.

    python -m experiments.catalog_profile
"""

from __future__ import annotations

from experiments._io import write
from odd_worlds.agent.graph import JWST_COLS
from odd_worlds.catalog.anomaly import FEATURES, analyze, provenance
from odd_worlds.catalog.fetch import complete_catalog, load_catalog


def main():
    cat = load_catalog()
    full = complete_catalog()
    prov = provenance(full)
    jwst = full[JWST_COLS].fillna(0).sum(axis=1) > 0
    ecc = full["pl_orbeccen"]
    ecc_zero = ecc == 0
    ecc_zero_no_err = ecc_zero & full["pl_orbeccenerr1"].isna() & full["pl_orbeccenerr2"].isna()
    status = analyze(full)["quality_status"].value_counts().to_dict()

    data = {
        "catalog_planets": len(cat),
        "complete_planets": len(full),
        "features": FEATURES,
        "mass_source": prov["mass_source"].value_counts().to_dict(),
        "radius_calculated": int(prov["radius_calculated"].sum()),
        "mass_or_radius_calculated": int(((prov["mass_source"] == "calculada") | prov["radius_calculated"]).sum()),
        "ecc_missing": int(ecc.isna().sum()),
        "ecc_zero": int(ecc_zero.sum()),
        "ecc_zero_without_error": int(ecc_zero_no_err.sum()),
        "with_tsm": int(full["pl_tsm"].notna().sum()),
        "with_jwst_observations": int(jwst.sum()),
        "quality_status_full_catalog": status,
    }
    for k, v in data.items():
        print(f"{k}: {v}")

    md = ["# Perfil del catálogo\n",
          f"- Planetas en el snapshot: {data['catalog_planets']}",
          f"- Con las variables del modelo completas ({', '.join(FEATURES)}): {data['complete_planets']}",
          "- Origen de la masa (entre los completos): " + ", ".join(f"{k} {v}" for k, v in data["mass_source"].items()),
          f"- Radio calculado por el archivo: {data['radius_calculated']}",
          f"- Masa o radio calculados: {data['mass_or_radius_calculated']}",
          f"- Excentricidad vacía: {data['ecc_missing']} · exactamente 0: {data['ecc_zero']} "
          f"(sin error reportado: {data['ecc_zero_without_error']})",
          f"- Con TSM: {data['with_tsm']} · con observaciones JWST aprobadas: {data['with_jwst_observations']}",
          "- Estado de calidad (modelo sobre el catálogo completo): "
          + ", ".join(f"{k} {v}" for k, v in data["quality_status_full_catalog"].items())]
    write("catalog_profile", data, "\n".join(md) + "\n")


if __name__ == "__main__":
    main()
