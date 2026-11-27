"""One row per process, commodity and user constraint of a case, with its description and the groups the
dashboard uses (Sankey nodes, filters, legends).

    python scripts/build_names.py <case data folder>      (reads inputs_sets.parquet, writes names.parquet)

Descriptions come from the model itself (PRC_DESC, COM_DESC, UC_N texts of the DD files; the most common text
across regions). The groups are rules on the JRC-EU-TIMES naming conventions, documented in the README:
  commodity  carrier (coarse), carrier_detail, csector (sector prefix of sector-specific fuels: RSDELC -> RSD)
  process    sector (coarse), subsector; prc_map (TIMES nature: ELE, CHP, DMD, PRE, IRE, STG...)
"""
import re
import sys
from pathlib import Path

import pandas as pd

# ---- commodities --------------------------------------------------------------------------------------------
# (regex on the code, carrier, carrier_detail); first match wins. Sector prefixes are stripped before matching.
SECTOR_PREFIX = re.compile(r"^(AGR|COM|RSD|TRA|IND|ELC|SUP|BRF|REF|PUMP|SE_TRA)(?=[A-Z0-9])")
CARRIER_RULES = [
    (r"^(HIG|HIGG|MED|LOW|INT|ELC|ELC_EV|ELC_V2G|ForPeak|G2BIO)$", "Electricity", "Electricity"),
    (r"^ELC", "Electricity", "Electricity"),
    (r"^(GASNAT|GASPIP|GAS2ST|GASRSV|GAS|NAT|FINGAS)$", "Natural gas", "Natural gas"),
    (r"^(GASLNG|LNG)$", "Natural gas", "LNG"),
    (r"P2G$", "Synthetic fuels", "Synthetic methane (P2G)"),
    (r"^(GAS)?(BFG|BFT|COG|COP|IIS|GWG)$", "Coal", "Derived gases (steel, coke)"),
    (r"^(COAHAR|COHRSV|COA|COH|HAR)$", "Coal", "Hard coal"),
    (r"^(COALIG|COLRSV|COL|LIG|COB|COABRO|BRO)$", "Coal", "Lignite / brown coal"),
    (r"^(COACOK|COK)$", "Coal", "Coke"),
    (r"^FINSOLID$", "Coal", "Solid fuels"),
    (r"^(OILCRD|OILPIP|OILRSV|CRD)$", "Crude oil", "Crude oil"),
    (r"^(OIL)?(DST|DSTkt)$", "Oil products", "Diesel / gasoil"),
    (r"^(OIL)?(GSL|GSLkt|GSLE85.*|GSLSP95.*)$", "Oil products", "Gasoline"),
    (r"^FTS$", "Synthetic fuels", "Synthetic fuels (FT, methanol, DME)"),
    (r"^(OIL)?(KER|KERkt|JET.*|JTK)$", "Oil products", "Kerosene / jet fuel"),
    (r"^(OIL)?(HFO)$", "Oil products", "Heavy fuel oil"),
    (r"^(OIL)?(LFO)$", "Oil products", "Light fuel oil"),
    (r"^(OIL)?(LPG|RPG)$", "Oil products", "LPG"),
    (r"^(OIL)?(NAP|NEU|FDS)$", "Oil products", "Naphtha / non-energy"),
    (r"^(OIL)?(OIL|FINOIL|OTH|RFG|RPP)$", "Oil products", "Other oil products"),
    (r"^(SYNH2|H2|HH2|GH2|LH2|BRFH2|NUCH2)", "Hydrogen", "Hydrogen"),
    (r"H2", "Hydrogen", "Hydrogen"),
    (r"^SYN", "Synthetic fuels", "Synthetic fuels (FT, methanol, DME)"),
    (r"^(BIO)?(GAS|BGS)$", "Bioenergy", "Biogas"),
    (r"^(BIO)?(ETH|ETHA|ETBE)$|ETH$", "Bioenergy", "Bioethanol"),
    (r"^(BIO)?(DST|BDL|EMHV|HVO|RME|FTB|BTLFTDSL|LIQ|DME|MtaH|GLY)$|BDL$|FTB$", "Bioenergy", "Liquid biofuels"),
    (r"^(BIO)?(MUN|SLU)$|MUN$|SLU$", "Bioenergy", "Waste"),
    (r"^BIO|WOO$|BLQ$|^RAGOILFS$", "Bioenergy", "Solid biomass"),
    (r"^I[A-Z]{2}(HTH|PRC|ELE|MCH|STM|OTH)$|^(HTH|LTH|COO)$|^AGR_", "Process heat & services", "Process heat, steam, drives, cooling (useful energy)"),
    (r"^(HET|HETHTH|DH)$", "Heat", "District / derived heat"),
    (r"^(REN)?SOL$", "Solar", "Solar"),
    (r"^(REN)?WIN$", "Wind", "Wind"),
    (r"^(REN)?HYD$", "Hydro", "Hydro"),
    (r"^(REN)?GEO$", "Geothermal", "Geothermal"),
    (r"^(REN)?(AHT|GHT)$|^COOFRE$", "Ambient heat", "Ambient heat"),
    (r"^(TID|WAV)$", "Ocean", "Ocean energy"),
    (r"^NUC|^URN|^U235", "Nuclear", "Nuclear fuel"),
]
# PJ per unit of the energy commodities not counted in PJ (lower heating values), so that the Sankey can follow the
# fuel blending chain: OILDST (PJ) -> BRF_PJ2Kt-DST -> OILDSTkt (kt) -> BLDDSL (+ FAME, kt) -> TRADST (PJ).
# The fossil factors are those of the model's own PJ-to-kt processes; the biofuel ones are standard LHVs, with which
# the blending processes balance within 0.3 %. Biomass feedstocks in kt: the factor of the model's own preparation
# process (PTBIOLGC: 1790 PJ of BIOWOO -> 99461 kt of BIOLGCFS = 0.0180 PJ/kt; PTBIOSTA, PTBIOSUG, PTRAGOIL alike);
# vegetable oil and isobutylene (the fossil half of ETBE, imported as a material): standard LHVs.
PJ_PER_KT = {"OILDSTkt": 0.0431, "OILGSLkt": 0.0432, "OILKERkt": 0.0432, "SYNDSTkt": 0.0440, "BIOEMHV": 0.0372,
             "BIOHVO": 0.0440, "BIOETHA": 0.0268, "BIOETBE": 0.0360, "BIOBTLFTDSL": 0.0440, "BIONAPHTA": 0.0440,
             "BIOPROP": 0.0464, "BIOLGCFS": 0.0180, "BIOSTAFS": 0.0170, "BIOSUGFS": 0.0163, "RAGOILFS": 0.0263,
             "BIOOILFS": 0.0370, "ISOBUTYL": 0.0451}
# materials (MAT) that carry energy into an energy chain: counted as that carrier
ENERGY_MATERIALS = {"ISOBUTYL": ("Oil products", "Other oil products")}
SECTOR_NAMES = {"AGR": "Agriculture", "COM": "Commercial", "RSD": "Residential", "TRA": "Transport", "IND": "Industry",
                "ELC": "Power sector", "SUP": "Supply sector", "BRF": "Biorefineries", "REF": "Refineries"}
DUMMY = re.compile(r"dummy var|^Dmy |^Dum |Dummy", re.I)
UC_LIKE = re.compile(r"^(UC|AU_|RCUC|TUC|UCR|EU-|SUBS-|LowAF_|AUX_|OUT_|GN\d|Bldg_|R_ES|NR_ES|SNK)")


def carrier_of(code: str, ctype: str, desc: str):
    if ctype == "ENV":
        return ("Emissions", "Emissions")
    if ctype == "DEM":
        return ("Energy services", "Energy services")
    if re.match(r"^(ELC)?NUC(?!H2)", code):          # nuclear fuel (MAT, in tU): drawn as primary nuclear heat
        return ("Nuclear", "Nuclear fuel")
    if code in ENERGY_MATERIALS:
        return ENERGY_MATERIALS[code]
    if ctype == "MAT":
        return ("Materials", "Materials")
    if DUMMY.search(desc or "") or UC_LIKE.match(code):
        return ("Accounting", "Accounting / dummy")
    m = SECTOR_PREFIX.match(code)
    rest = code[m.end():] if m else code
    # the part after the sector prefix first (ELCNUC is nuclear fuel for the power sector), then the whole code
    for s in ((rest, code) if m else (code,)):
        for pat, car, det in CARRIER_RULES:
            if re.search(pat, s):
                return (car, det)
    return ("Other energy", "Other energy")


def csector_of(code: str):
    m = SECTOR_PREFIX.match(code)
    if m and m.group(1) in ("AGR", "COM", "RSD", "TRA", "IND"):
        return SECTOR_NAMES[m.group(1)]
    if re.match(r"^I[A-Z]{2}(HTH|PRC|ELE|MCH|STM|OTH)$", code):
        return "Industry"
    return ""


# ---- processes ----------------------------------------------------------------------------------------------
# sector from the TIMES nature (PRC_MAP) and the code; end-use sectors from the fuels the process takes in.
INDUSTRY_SUB = {"IIS": "Iron and steel", "IAL": "Aluminium", "ICU": "Copper", "IZN": "Zinc", "INF": "Other non-ferrous",
                "IAM": "Ammonia", "ICL": "Chlorine", "ICH": "Other chemicals", "ICM": "Cement", "ILM": "Lime",
                "IGF": "Glass", "IGH": "Glass", "INM": "Other non-metallic minerals", "IPP": "Pulp and paper",
                "IPH": "Pulp and paper", "IPL": "Pulp and paper", "IOI": "Other industries", "IND": "Industry (general)"}


def process_sector(code: str, desc: str, prc_map: str, in_sectors: set, out_types: set):
    d = (desc or "").lower()
    if code.startswith("MIN") or "mining" in d or "extraction" in d or "potential" in d or "production" in d and prc_map == "IRE":
        return ("Primary production", "Primary production")
    if code.startswith("IMP"):
        return ("Imports", "Imports from outside the model")
    if code.startswith("EXP"):
        return ("Exports", "Exports to outside the model")
    if code.startswith(("TB_", "TU_")):
        return ("Trade", "Trade between model regions")
    if prc_map == "IRE":
        return ("Trade", "Other exchange processes")
    if prc_map in ("STG", "STS") or "storage" in d:
        return ("Storage", "Storage")
    if prc_map in ("ELE", "CHP", "HPL") or code.startswith(("ECHP", "EUC", "EUS", "EUP", "EUH", "EUI", "EEP", "ENU", "ENF",
                                                         "ENS", "ENB", "ENC", "ENE", "END", "ELC")):
        if prc_map == "CHP" or "chp" in d or "cogeneration" in d:
            return ("Power and heat", "CHP plants")
        if prc_map == "HPL" or "heat plant" in d or "boiler" in d and "district" in d:
            return ("Power and heat", "Heat plants")
        return ("Power and heat", "Power plants")
    if code.startswith("PTBIO") or code.startswith("PTRAG"):     # biomass (PJ) -> biorefinery feedstock (kt)
        return ("Biofuels and biomass conversion", "Biofuel feedstock preparation")
    if code.startswith("BLD") or "blending" in d:
        return ("Fuel blending", "Fuel blending")
    if code.startswith("NEUDEMAND") or "non energy use" in d:
        return ("Non-energy use", "Non-energy use")
    if code.startswith("BRF") or "biofuel" in d or "biorefin" in d:
        return ("Biofuels and biomass conversion", "Biofuel production")
    if "refiner" in d or code.startswith(("SUPREF", "REF")):
        return ("Refineries", "Refineries")
    if "hydrogen" in d or "electrolys" in d or code.startswith(("SH2", "H2", "SYNH2")) or "H2" in code[:6]:
        return ("Hydrogen and synfuels", "Hydrogen production")
    if code.startswith("SYN") or "fischer" in d or "methanol" in d or "power-to" in d or "p2g" in d:
        return ("Hydrogen and synfuels", "Synthetic fuel production")
    if "ccs" in d or "co2 storage" in d or "direct air" in d or code.startswith(("CCS", "DAC")):
        return ("CO2 capture and storage", "CO2 capture and storage")
    # end-use: by the sector of what it takes in (RSDELC -> Residential), else by code prefix
    pre = code[:3]
    sec = None
    if len(in_sectors) == 1:
        sec = next(iter(in_sectors))
    elif code.startswith(("R_", "RSD", "DET", "FLT", "SDE", "Rdw", "R")) and "Residential" in in_sectors | {"Residential"}:
        sec = "Residential" if code.startswith(("R_", "RSD", "DET", "FLT", "SDE", "Rdw")) else None
    if not sec:
        if code.startswith(("C_", "COM", "NR")):
            sec = "Commercial"
        elif code.startswith(("T", "TRA")) and not code.startswith(("TB_", "TU_")):
            sec = "Transport"
        elif code.startswith(("I",)):
            sec = "Industry"
        elif code.startswith("AGR"):
            sec = "Agriculture"
        elif code.startswith(("R_", "RSD", "DET", "FLT", "SDE")):
            sec = "Residential"
    if sec in ("Residential", "Commercial", "Transport", "Industry", "Agriculture"):
        sub = sec
        if sec == "Industry":
            sub = "Industry: " + INDUSTRY_SUB.get(pre, "other")
        elif sec == "Transport":
            sub = "Transport: " + transport_sub(code, d)
        return (sec, sub)
    if code.startswith(("S", "SUP")) or prc_map == "PRE":
        return ("Other conversion", "Other conversion and distribution")
    return ("Other", "Other")


def transport_sub(code: str, d: str) -> str:
    for key, name in (("avi", "Aviation"), ("air", "Aviation"), ("nav", "Navigation"), ("ship", "Navigation"),
                      ("rai", "Rail"), ("bus", "Buses"), ("car", "Cars"), ("hdt", "Heavy trucks"), ("heavy", "Heavy trucks"),
                      ("lcv", "Light trucks"), ("light", "Light trucks"), ("mot", "Two-wheelers"), ("mop", "Two-wheelers")):
        if key in code.lower() or key in d:
            return name
    return "other"


def mode(s: pd.Series):
    m = s.mode()
    return m.iloc[0] if len(m) else ""


def main(folder: str):
    f = Path(folder)
    s = pd.read_parquet(f / "inputs_sets.parquet")
    for c in s.columns:
        if str(s[c].dtype) == "category":
            s[c] = s[c].astype(str).replace("nan", None)

    # commodities
    cd = s[s.set == "COM_DESC"].groupby("d2")["text"].agg(mode)
    ct = s[s.set == "COM_TMAP"].groupby("d3")["d2"].agg(mode)
    cu = s[s.set == "COM_UNIT"].groupby("d2")["d3"].agg(mode)
    coms = sorted(set(cd.index) | set(ct.index))
    crow = []
    for c in coms:
        typ, desc = ct.get(c, ""), cd.get(c, "")
        car, det = carrier_of(c, typ, desc)
        unit = cu.get(c, "")
        pj = 1.0 if unit == "PJ" else PJ_PER_KT.get(c)
        crow.append(("commodity", c, desc, typ, unit, car, det, csector_of(c), "", "", "", pj))

    # processes: topology tells what each takes in
    pdsc = s[s.set == "PRC_DESC"].groupby("d2")["text"].agg(mode)
    pmap = s[s.set == "PRC_MAP"].groupby("d3")["d2"].agg(mode)
    punit = s[s.set == "PRC_ACTUNT"].groupby("d2")["d4"].agg(mode)
    top = s[s.set == "TOP"][["d2", "d3", "d4"]].drop_duplicates()
    csec = {r[1]: r[7] for r in crow}
    ctyp = {r[1]: r[3] for r in crow}
    ins = top[top.d4 == "IN"].groupby("d2")["d3"].agg(lambda x: {csec.get(c, "") for c in x} - {""})
    outs = top[top.d4 == "OUT"].groupby("d2")["d3"].agg(lambda x: {ctyp.get(c, "") for c in x})
    prow = []
    for p in sorted(set(pdsc.index) | set(pmap.index)):
        desc, pm = pdsc.get(p, ""), pmap.get(p, "")
        sec, sub = process_sector(p, desc, pm, ins.get(p, set()), outs.get(p, set()))
        prow.append(("process", p, desc, pm, punit.get(p, ""), "", "", "", sec, sub, "", None))

    ucs = s[s.set == "UC_N"].groupby("d1")["text"].agg(mode)
    urow = [("uc", u, t, "", "", "", "", "", "", "", "", None) for u, t in ucs.items()]
    df = pd.DataFrame(crow + prow + urow, columns=["kind", "code", "desc", "type", "unit", "carrier", "carrier_detail",
                                                   "csector", "sector", "subsector", "note", "pj_per_unit"])
    df.to_parquet(f / "names.parquet", index=False)
    print(df.groupby("kind").size().to_dict())
    print(df[df.kind == "commodity"].carrier.value_counts().to_dict())
    print(df[df.kind == "process"].sector.value_counts().to_dict())


if __name__ == "__main__":
    main(sys.argv[1])
