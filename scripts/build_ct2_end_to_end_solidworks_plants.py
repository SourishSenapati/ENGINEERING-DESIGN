"""Master CLI Builder for 5 True 1:1 Industrial-Scale End-to-End CT-II Plants in SolidWorks 2025.

Every plant uses true 1:1 real-world meter geometry (1.0 CAD unit = 1.0 meter),
verified strictly orthogonal process piping connecting every unit nozzle end-to-end,
Complete + 180-deg +Z Front-Open Half-Cut assemblies, and full 3D callout labels.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(r"d:\CompeteEnginner\scripts")
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from ct2_solidworks_plants_engine import (  # type: ignore
    CT2PlantContext,
    audit_plant_connectivity,
    connect_solidworks_headless,
    export_plant_assembly,
    repack_plant_meshes_from_step,
)

PLANTS_ROOT = Path(r"d:\CompeteEnginner\models_3d\ct2_end_to_end_plants")
SCALE_META_DEFAULT = {"scale": "1:1 meters", "operator_height_m": 1.75, "grid_step_m": 5.0}


def _ortho_path(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    mid_y: float | None = None,
    mid_z: float | None = None,
    mid_x: float | None = None,
) -> list[tuple[float, float, float]]:
    """Generate a guaranteed axis-aligned orthogonal polyline between two 3D points."""
    raw: list[tuple[float, float, float]] = [p0]
    cx, cy, cz = p0

    def _move(nx: float, ny: float, nz: float):
        nonlocal cx, cy, cz
        if abs(ny - cy) > 1e-4:
            cy = ny
            raw.append((cx, cy, cz))
        if abs(nz - cz) > 1e-4:
            cz = nz
            raw.append((cx, cy, cz))
        if abs(nx - cx) > 1e-4:
            cx = nx
            raw.append((cx, cy, cz))

    if mid_y is not None:
        _move(cx, mid_y, cz)
    if mid_z is not None:
        _move(cx, cy, mid_z)
    if mid_x is not None:
        _move(mid_x, cy, cz)
    _move(p1[0], cy, cz)
    _move(cx, cy, p1[2])
    _move(cx, p1[1], cz)

    dedup: list[tuple[float, float, float]] = []
    for pt in raw:
        if not dedup or sum(abs(a - b) for a, b in zip(pt, dedup[-1])) > 1e-4:
            dedup.append(pt)
    return dedup


def _build_common_u100(ctx: CT2PlantContext):
    """True 1:1 structural steel rack behind process row + DCS building + 1.75 m operator & 10 m pole."""
    ctx.build_steel_mezzanine_rack(
        col_xs=(-45.0, -15.0, 15.0, 45.0),
        col_zs=(-19.0, -11.0),
        deck_y=14.0,
        rack_y=24.0,
    )
    ctx.build_control_console(46.0, 13.5, tag="DCS_Control_Room")
    ctx.build_scale_operator(-48.0, 14.5)


def _lbl_eq(unit_id: str, tag: str, title: str, dims: str, cond: str, x: float, y: float, z: float) -> dict[str, Any]:
    return {"kind": "equipment", "unit_id": unit_id, "tag": tag, "title": title, "dims": dims, "cond": cond, "pos": [x, y, z]}


def _lbl_int(unit_id: str, tag: str, title: str, x: float, y: float, z: float) -> dict[str, Any]:
    return {"kind": "internal", "unit_id": unit_id, "tag": tag, "title": title, "dims": "", "cond": "Exposed in Half-Cut", "pos": [x, y, z]}


def _lbl_stm(unit_id: str, title: str, x: float, y: float, z: float) -> dict[str, Any]:
    return {"kind": "stream", "unit_id": unit_id, "tag": "STREAM", "title": title, "dims": "", "cond": "", "pos": [x, y, z]}


# =============================================================================
# PLANT 01: CRUDE OIL PRIMARY REFINING COMPLEX (1:1 METERS)
# =============================================================================
def plant01_spec() -> dict[str, Any]:
    def u100(ctx: CT2PlantContext):
        _build_common_u100(ctx)

    def u200(ctx: CT2PlantContext, half_cut: bool):
        # V-101 Electric Desalter (OD 3.6 m x 12.0 m) + P-101 Wash-Water Pump
        cx, cy, cz = -37.0, 4.2, -3.0
        ctx.build_horiz_vessel(cx, cy, cz, r_out=1.80, length=12.0, mat_shell="SS316L_POLISHED", tag="V-101_Desalter", half_cut=half_cut, dual_liquid=True)
        ctx.box(cx - 4.6, cy + 0.35, cz - 1.0, cx + 4.6, cy + 0.50, cz + 0.4, "GOLD_COATED_CONTACT", "HV_Electrode_25kV_Grid")
        ctx.box(cx - 4.6, cy - 0.30, cz - 1.0, cx + 4.6, cy - 0.15, cz + 0.4, "TITANIUM_GRADE2", "Lower_Ground_Grid")
        ctx.cyl_y(cx - 1.8, cz - 0.5, 0.22, cy + 1.80, cy + 3.20, "CERAMIC_BUSHING_BROWN", "HV_Bushing")
        ctx.box(cx - 2.6, cy + 3.20, cz - 1.2, cx - 1.0, cy + 4.40, cz + 0.2, "TRANSFORMER_STEEL", "AC_Transformer_30kV")
        p_ww = ctx.build_refinery_pump(-40.0, 8.5, y_base=0.0, tag="P-101_WashPump")
        ctx.ortho_pipe(_ortho_path(p_ww["discharge"], (cx, cy + 2.60, cz - 0.2), mid_y=6.8), 0.14, "BRINE_WATER_BLUE", "WashWater_To_V101", from_tag="P-101_WashPump", to_tag="V-101_Desalter")

    def u300(ctx: CT2PlantContext, half_cut: bool):
        # F-101 Lobo-Evans Box Furnace (11.3 m W x 6.4 m D x 8.5 m H + 28 m Flue Stack)
        fx, fz = -19.0, -3.0
        ctx.box(fx - 5.9, 0.0, fz - 3.4, fx + 5.9, 0.80, fz + 3.4, "SIEMENS_PLINTH_RAL7022", "Furnace_Plinth")
        ctx.build_box_unit(fx - 5.65, 0.80, fz - 3.20, fx + 5.65, 9.30, fz + 3.20, wall=0.35, mat="REFRACTORY_BRICK", tag="F-101_LoboEvans", half_cut=half_cut)
        ctx.box(fx - 2.1, 0.80, fz - 2.6, fx - 1.5, 5.40, fz + 1.2, "CERAMIC_BUSHING_BROWN", "BridgeWall_Left")
        ctx.box(fx + 1.5, 0.80, fz - 2.6, fx + 2.1, 5.40, fz + 1.2, "CERAMIC_BUSHING_BROWN", "BridgeWall_Right")
        for dx in (-4.4, -3.5, -2.6, 2.6, 3.5, 4.4):
            ctx.cyl_z(fx + dx, 8.05, 0.16, fz - 2.7, fz + 1.2, "SS304_SATIN", f"Radiant_Tube_{dx:+.1f}")
        for ry in (2.5, 3.7, 4.9):
            for dx in (-0.8, 0.0, 0.8):
                ctx.cyl_z(fx + dx, ry, 0.14, fz - 2.7, fz + 1.2, "TITANIUM_GRADE2", f"Conv_Tube_{dx:+.1f}_{ry:.1f}")
        for bx in (fx - 3.5, fx + 3.5):
            ctx.cyl_y(bx, fz - 0.8, 0.48, 0.90, 1.85, "SAFETY_RED_VALVE", f"Floor_Burner_{bx:+.1f}")
        ctx.cyl_y(fx, fz - 1.1, 1.05, 9.30, 35.0, "STRUCTURAL_SLATE_IS800", "F101_FlueStack", r_in=0.85)

    def u400(ctx: CT2PlantContext, half_cut: bool):
        # T-101 CDU Atmospheric Tower (OD 4.0 m x 42 m) + T-101A/B Side Strippers + V-102 + P-102
        cx, cz = -2.0, -3.0
        cdu = ctx.build_tray_column(cx, cz, r_out=2.00, y_bot=4.0, y_top=40.0, n_trays=10, mat_shell="SS316L_POLISHED", tag="T-101_CDU", half_cut=half_cut)
        ctx.cyl_y(cx, cz, 1.40, 4.8, 5.1, "PIPING_DI_CYAN", "CDU_Steam_Sparger")
        for idx, (tag_s, yb, yt, sy) in enumerate([("T-101A_KeroStrip", 19.0, 28.5, 27.0), ("T-101B_DieselStrip", 7.5, 17.0, 15.5)]):
            st = ctx.build_tray_column(4.8, cz, r_out=0.80, y_bot=yb, y_top=yt, n_trays=3, mat_shell="SS304_SATIN", tag=tag_s, half_cut=half_cut, liquid_pool=False, with_skirt=False)
            ctx.ortho_pipe([cdu["y_east"](sy - 1.0), st["y_west"](sy - 1.0)], 0.16, "PIPING_N2_AMBER", f"Draw_{tag_s}", from_tag="T-101_CDU", to_tag=tag_s)
            ctx.ortho_pipe([st["y_west"](yt - 0.8), cdu["y_east"](yt - 0.8)], 0.14, "PIPING_H2_ROSE", f"StripVap_{tag_s}", from_tag=tag_s, to_tag="T-101_CDU")
        rd = ctx.build_horiz_vessel(-2.0, 14.0, 7.5, r_out=1.10, length=6.5, mat_shell="SS304_SATIN", tag="V-102_RefluxDrum", half_cut=half_cut)
        pr = ctx.build_refinery_pump(-2.0, 12.0, y_base=0.0, tag="P-102_RefluxPump")
        ctx.ortho_pipe(_ortho_path(cdu["top"], rd["top"], mid_y=43.8, mid_z=7.4), 0.24, "PRODUCT_GREEN", "CDU_Overhead_To_V102", from_tag="T-101_CDU", to_tag="V-102_RefluxDrum")
        ctx.ortho_pipe(_ortho_path(rd["bot"], pr["suction"], mid_z=10.9), 0.16, "PRODUCT_GREEN", "V102_To_P102", from_tag="V-102_RefluxDrum", to_tag="P-102_RefluxPump")
        ctx.ortho_pipe(_ortho_path(pr["discharge"], cdu["y_front"](37.0), mid_y=37.0), 0.15, "PRODUCT_GREEN", "Reflux_Return_CDU", from_tag="P-102_RefluxPump", to_tag="T-101_CDU")

    def u500(ctx: CT2PlantContext, half_cut: bool):
        # T-102 VDU ('To Jets') — OD 8.46 m (= 2.115 x 4.0 m D_ADU) x 26 m + Narrow Boot + E-101/E-102 + J-101 + V-103
        vx, vz = 16.5, -3.0
        vdu = ctx.build_tray_column(vx, vz, r_out=4.23, y_bot=7.5, y_top=23.5, n_trays=0, mat_shell="SS316L_POLISHED", tag="T-102_VDU", half_cut=half_cut, packing_zones=[(10.0, 14.5), (17.0, 21.5)], with_skirt=False)
        ctx.shell_cyl_y(vx, vz, 1.50, 1.35, 1.8, 7.6, "SS316L_POLISHED", "T-102_NarrowBoot", half_cut=half_cut)
        ctx.shell_cyl_y(vx, vz, 4.15, 3.85, 0.0, 7.5, "STRUCTURAL_SLATE_IS800", "T-102_MainSkirt", half_cut=half_cut)
        ctx.register_equipment("T-102_VDU", [vx - 4.23, 0.0, vz - 4.23, vx + 4.23, 27.5, vz + 4.23])
        e1 = ctx.build_cyl_exchanger_x(19.0, 4.0, 0.58, vx + 4.5, vx + 8.5, "COPPER_COIL", "E-101_UpperPACooler", half_cut=half_cut)
        e2 = ctx.build_cyl_exchanger_x(12.0, 4.0, 0.58, vx + 4.5, vx + 8.5, "COPPER_COIL", "E-102_LowerPACooler", half_cut=half_cut)
        ctx.ortho_pipe(_ortho_path(vdu["y_east"](20.5), e1["west"], mid_y=19.0), 0.16, "PIPING_N2_AMBER", "VDU_UPA_Out", from_tag="T-102_VDU", to_tag="E-101_UpperPACooler")
        ctx.ortho_pipe(_ortho_path(e1["east"], vdu["y_front"](21.5), mid_z=6.2), 0.16, "PIPING_DI_CYAN", "VDU_UPA_Ret", from_tag="E-101_UpperPACooler", to_tag="T-102_VDU")
        ctx.ortho_pipe(_ortho_path(vdu["y_east"](13.5), e2["west"], mid_y=12.0), 0.16, "PIPING_N2_AMBER", "VDU_LPA_Out", from_tag="T-102_VDU", to_tag="E-102_LowerPACooler")
        ctx.ortho_pipe(_ortho_path(e2["east"], vdu["y_front"](14.5), mid_z=6.2), 0.16, "PIPING_DI_CYAN", "VDU_LPA_Ret", from_tag="E-102_LowerPACooler", to_tag="T-102_VDU")
        ej = ctx.build_cyl_exchanger_x(27.5, vz, 0.65, vx + 1.5, vx + 6.5, "PIPING_N2_AMBER", "J-101_SteamEjector", half_cut=half_cut)
        bc = ctx.build_horiz_vessel(vx + 7.5, 19.0, 7.5, r_out=1.25, length=4.5, mat_shell="SS304_SATIN", tag="V-103_BarometricDrum", half_cut=half_cut)
        ctx.ortho_pipe(_ortho_path(vdu["top"], ej["west"], mid_y=27.5), 0.24, "PIPING_H2_ROSE", "VDU_To_Jets", from_tag="T-102_VDU", to_tag="J-101_SteamEjector")
        ctx.ortho_pipe(_ortho_path(ej["east"], bc["top"], mid_z=7.5), 0.20, "PIPING_DI_CYAN", "Jets_To_Barometric", from_tag="J-101_SteamEjector", to_tag="V-103_BarometricDrum")

    def u600(ctx: CT2PlantContext, half_cut: bool):
        # Stabilizer Train: V-104 GP Sep -> T-103 Primary Abs -> T-104 Stripper -> T-105 Debutaniser -> T-106 Depropaniser
        gp = ctx.build_horiz_vessel(31.0, 4.5, 8.0, r_out=1.10, length=6.0, mat_shell="SS316L_POLISHED", tag="V-104_GPSep", half_cut=half_cut)
        t3 = ctx.build_tray_column(30.5, -3.5, r_out=1.00, y_bot=2.5, y_top=21.5, n_trays=5, mat_shell="SS304_SATIN", tag="T-103_PrimAbs", half_cut=half_cut, liquid_pool=False)
        t4 = ctx.build_tray_column(35.0, -3.5, r_out=1.10, y_bot=2.5, y_top=25.5, n_trays=6, mat_shell="SS304_SATIN", tag="T-104_Stripper", half_cut=half_cut, liquid_pool=False)
        t5 = ctx.build_tray_column(39.8, -3.5, r_out=1.20, y_bot=2.5, y_top=29.5, n_trays=7, mat_shell="SS316L_POLISHED", tag="T-105_Debutaniser", half_cut=half_cut, liquid_pool=False)
        t6 = ctx.build_tray_column(37.0, 7.5, r_out=1.00, y_bot=2.5, y_top=27.5, n_trays=6, mat_shell="SS304_SATIN", tag="T-106_Depropaniser", half_cut=half_cut, liquid_pool=False)
        ctx.ortho_pipe(_ortho_path(gp["top"], t3["y_front"](12.0), mid_y=12.0), 0.16, "PRODUCT_GREEN", "GP_To_PA", from_tag="V-104_GPSep", to_tag="T-103_PrimAbs")
        ctx.ortho_pipe(_ortho_path(t3["top"], t4["y_west"](15.0), mid_y=23.2), 0.16, "PRODUCT_GREEN", "PA_To_Stripper", from_tag="T-103_PrimAbs", to_tag="T-104_Stripper")
        ctx.ortho_pipe(_ortho_path(t4["top"], t5["y_west"](17.5), mid_y=27.2), 0.16, "PRODUCT_GREEN", "Stripper_To_Debutaniser", from_tag="T-104_Stripper", to_tag="T-105_Debutaniser")
        ctx.ortho_pipe(_ortho_path(t5["top"], t6["y_back"](18.0), mid_y=31.2, mid_z=6.5), 0.16, "PRODUCT_GREEN", "Debutaniser_To_Deprop", from_tag="T-105_Debutaniser", to_tag="T-106_Depropaniser")
        ctx.ortho_pipe(_ortho_path(t6["top"], (42.5, 29.0, 7.5), mid_y=29.0), 0.15, "PIPING_N2_AMBER", "BL_OUT_LPG_Gas", from_tag="T-106_Depropaniser", to_tag="BL_OUT")

    def u700(ctx: CT2PlantContext):
        # Cross-plant interconnecting headers linking U200..U600 end-to-end
        ctx.ortho_pipe([(-49.0, 4.2, -3.0), (-44.5, 4.2, -3.0)], 0.28, "CRUDE_OIL_DARK", "Raw_Crude_In", from_tag="BL_IN", to_tag="V-101_Desalter")
        ctx.ortho_pipe([(-42.5, 0.85, 7.45), (-40.0, 0.85, 7.45)], 0.16, "BRINE_WATER_BLUE", "WashWater_Supply_In", from_tag="BL_IN", to_tag="P-101_WashPump")
        ctx.ortho_pipe([(-29.5, 4.2, -3.0), (-24.65, 4.2, -3.0)], 0.28, "PIPING_N2_AMBER", "Desalted_To_F101", from_tag="V-101_Desalter", to_tag="F-101_LoboEvans")
        ctx.industrial_valve_x(-27.0, 4.2, -3.0, r_pipe=0.26, subtag="XV101_DesaltedCrude")
        ctx.ortho_pipe([(-13.35, 5.2, -3.0), (-4.0, 5.2, -3.0)], 0.32, "PIPING_H2_ROSE", "TransferLine_F101_To_CDU", from_tag="F-101_LoboEvans", to_tag="T-101_CDU")
        ctx.ortho_pipe([(-5.5, 4.8, -3.0), (-4.0, 4.8, -3.0)], 0.14, "PIPING_DI_CYAN", "Live_Steam_To_CDU", from_tag="BL_IN", to_tag="T-101_CDU")
        ctx.ortho_pipe(_ortho_path((-2.0, 2.2, -3.0), (12.27, 11.5, -3.0), mid_y=2.2, mid_x=8.5), 0.30, "CRUDE_OIL_DARK", "CDU_RCO_To_VDU", from_tag="T-101_CDU", to_tag="T-102_VDU")
        ctx.industrial_valve_x(7.5, 2.2, -3.0, r_pipe=0.28, subtag="XV401_RCO_Control")
        # CDU Pump P-102 Discharge also feeds overhead Naphtha to V-104 GP Separator via overhead rack (y=24 m)
        ctx.ortho_pipe(_ortho_path((-2.0, 1.9, 12.0), (26.5, 4.5, 8.0), mid_y=45.0, mid_z=-11.0), 0.20, "PRODUCT_GREEN", "UnstabNaphtha_To_Stab", from_tag="P-102_RefluxPump", to_tag="V-104_GPSep")

    labels = [
        _lbl_eq("U100_Structural_PipeRack", "1:1 REF", "Operator 1.75m + 10m Scale Rod", "True 1:1 Meter Scale", "Reference Height", -47.2, 10.5, 14.5),
        _lbl_eq("U200_Electric_Desalter", "V-101", "Electric Desalter", "OD 3.6 x 12 m", "25 kV AC | 90 C", -37.0, 9.0, -3.0),
        _lbl_eq("U200_Electric_Desalter", "P-101", "Wash-Water Pump", "4-8% Wash H2O", "-> V-101", -40.0, 2.2, 8.5),
        _lbl_eq("U300_LoboEvans_Furnace", "F-101", "Lobo-Evans Box Furnace", "11.3 x 6.4 x 8.5 m + 35m Stack", "369 C | Rad/Conv", -19.0, 12.5, -3.0),
        _lbl_eq("U400_CDU_Column_Strippers", "T-101", "CDU Atmospheric Tower", "OD 4.0 x 42.0 m", "1.2 atm | 5 Cuts", -2.0, 43.0, -3.0),
        _lbl_eq("U400_CDU_Column_Strippers", "T-101A/B", "Kero & Diesel Strippers", "OD 1.6 x 9.5 m", "Side Steam Strip", 4.8, 29.0, -3.0),
        _lbl_eq("U400_CDU_Column_Strippers", "V-102 / P-102", "CDU Reflux Drum & Pump", "OD 2.2 x 6.5 m", "Overhead Loop", -2.0, 16.5, 9.5),
        _lbl_eq("U500_VDU_Vacuum_ToJets", "T-102", "VDU ('To Jets' 2.115x D_ADU)", "OD 8.46 x 26 m", "35 mmHg | 395 C", 16.5, 28.5, -3.0),
        _lbl_eq("U500_VDU_Vacuum_ToJets", "J-101 / V-103", "2-Stg Ejector & Barometric Drum", "OD 1.3->2.5 m", "Vacuum System", 22.5, 25.0, 4.0),
        _lbl_eq("U500_VDU_Vacuum_ToJets", "E-101 / E-102", "Upper/Lower PA Coolers", "Pump-Around HX", "Heat Recovery", 22.5, 13.5, 4.0),
        _lbl_eq("U600_Naphtha_Stabilizer", "V-104", "Gas Plant Separator", "OD 2.2 x 6.0 m", "Dry/Wet Feed", 31.0, 7.0, 8.0),
        _lbl_eq("U600_Naphtha_Stabilizer", "T-103..106", "PA -> Strip -> DeC4 -> DeC3", "OD 2.0-2.4 x 22-30 m", "LPG/RVP Split", 36.5, 31.0, -3.5),
        _lbl_int("U200_Electric_Desalter", "HV GRIDS", "25 kV Electrode & Brine Layer", -37.0, 4.8, -2.5),
        _lbl_int("U300_LoboEvans_Furnace", "BRIDGE WALL", "Radiant Tubes & 3x3 Conv Bank", -19.0, 5.2, -2.0),
        _lbl_int("U400_CDU_Column_Strippers", "TRAYS + SPARG", "10 Trays & Bottom Steam (No Reboiler)", -2.0, 18.0, -2.0),
        _lbl_int("U500_VDU_Vacuum_ToJets", "PACKING + BOOT", "Structured Packing & OD 3.0m Boot", 16.5, 12.5, -2.0),
        _lbl_stm("U300_LoboEvans_Furnace", "369 C Transfer Line ->", -8.5, 6.2, -3.0),
        _lbl_stm("U500_VDU_Vacuum_ToJets", "RCO (>350 C) -> VDU", 7.5, 3.5, -3.0),
    ]

    return {
        "slug": "CT2_Plant01_Crude_Refining_Complex",
        "title": "Plant 01 (1:1 m): Crude Oil Primary Refining Complex",
        "exam_part": "Part I (SR-C01..C04, SR-C13) & Part II (SB-C01..C07)",
        "scale_meta": SCALE_META_DEFAULT,
        "shared_units": [("U100_Structural_PipeRack", u100), ("U700_Interconnecting_Piping", u700)],
        "sectioned_units": [
            ("U200_Electric_Desalter", u200),
            ("U300_LoboEvans_Furnace", u300),
            ("U400_CDU_Column_Strippers", u400),
            ("U500_VDU_Vacuum_ToJets", u500),
            ("U600_Naphtha_Stabilizer", u600),
        ],
        "units_meta": [
            {"id": "U200_Electric_Desalter", "name": "V-101 Electric Desalter & P-101 Pump", "pfd": "SR-PFD-05 / DWG-01", "conditions": "OD 3.6 x 12 m | 20-30 kV AC | 90 C | 4-8% wash water", "halfcut_inside": "Upper HV Gold Grid, Lower Ground Grid, Brine/Crude interface & P-101 Wash Pump", "keywords": "Dipole coalescence (v prop d^2), MgCl2/CaCl2 HCl prevention, <0.5 hr, 0.01 kWh/bbl"},
            {"id": "U300_LoboEvans_Furnace", "name": "F-101 Lobo-Evans Box Pipe Still Furnace", "pfd": "SR-PFD-06 / DWG-02", "conditions": "11.3 x 6.4 x 8.5 m firebox + 35 m stack | V1 Tout = 369.37 C", "halfcut_inside": "Twin-radiant chambers, twin bridge walls, 6 roof radiant tubes & 3x3 convection bank", "keywords": "Row 1 absorbs 65-70% Q_rad, bridge wall, R = 100 / (1 + G*sqrt(Q/(alpha*Ac))/14200)"},
            {"id": "U400_CDU_Column_Strippers", "name": "T-101 CDU (42 m) & Side Strippers", "pfd": "SR-PFD-03 / DWG-03", "conditions": "OD 4.0 x 42 m | 1.2 atm | Flash 350 C | V-102 + P-102 loop", "halfcut_inside": "10 sieve trays + downcomers, live bottom steam sparger (NO bottom reboiler), Kero/Diesel strippers", "keywords": "C1-C4 (<35 C), Naphtha (35-180 C), Kero (170-250 C), Diesel (240-350 C), RCO (>350 C)"},
            {"id": "U500_VDU_Vacuum_ToJets", "name": "T-102 VDU ('To Jets', OD 8.46 m = 2.115x CDU)", "pfd": "SR-PFD-07 / DWG-04", "conditions": "OD 8.46 x 26 m | 30-40 mmHg | E-101/102 PA Coolers | J-101 Jets", "halfcut_inside": "Structured packing beds, OD 3.0 m narrow boot, Upper/Lower PA coolers & 2-stage steam ejector", "keywords": "Structured packing lower dP, narrow boot curbs coking, Top 'To Jets' ejectors + barometric V-103"},
            {"id": "U600_Naphtha_Stabilizer", "name": "V-104 & T-103..T-106 Stabilizer Train", "pfd": "SB-PFD-02 Panel A", "conditions": "GP -> PS -> PA -> SA -> Stripper -> Debutaniser -> Depropaniser", "halfcut_inside": "Multi-stage tray absorption, lean/rich oil C3/C4 recovery & C5+ RVP stabilization", "keywords": "GP -> PS -> PA -> SA -> Stripper -> Debutaniser -> Depropaniser exact sequence"},
        ],
        "flow_paths": [
            {"name": "Raw Crude -> V-101 -> F-101 -> T-101 CDU", "color": "#d97706", "pts": [[-49.0, 4.2, -3.0], [-37.0, 4.2, -3.0], [-24.65, 4.2, -3.0], [-13.35, 5.2, -3.0], [-2.0, 5.2, -3.0]]},
            {"name": "RCO Bottoms -> T-102 VDU -> J-101 Jets -> V-103", "color": "#475569", "pts": [[-2.0, 2.2, -3.0], [8.5, 2.2, -3.0], [16.5, 11.5, -3.0], [16.5, 27.5, -3.0], [23.0, 27.5, -3.0], [24.0, 21.0, 7.5]]},
            {"name": "CDU Ovhd -> V-102 -> P-102 -> V-104 -> Depropaniser", "color": "#10b981", "pts": [[-2.0, 41.0, -3.0], [-2.0, 43.8, 7.4], [-2.0, 14.0, 7.5], [-2.0, 1.9, 12.0], [31.0, 4.5, 8.0], [30.5, 22.5, -3.5], [35.0, 26.5, -3.5], [39.8, 30.5, -3.5], [37.0, 28.5, 7.5]]},
        ],
        "labels_3d": labels,
    }


# =============================================================================
# PLANT 02: HEAVY OIL CONVERSION (FCC, VISBREAKER, COKER) & SWEETENING (1:1 METERS)
# =============================================================================
def plant02_spec() -> dict[str, Any]:
    def u100(ctx: CT2PlantContext):
        _build_common_u100(ctx)

    def u200(ctx: CT2PlantContext, half_cut: bool):
        # FCC Riser (OD 1.4x34 m) + Disengager (OD 7.5x14 m) <-> Regenerator (OD 10.5x24 m) -> T-201 Main Frac (OD 4.2x36 m)
        rx, rz = -40.5, -3.0
        ctx.shell_cyl_y(rx, rz, 0.72, 0.58, 1.5, 34.0, "SS304_SATIN", "R-201_Riser", half_cut=half_cut)
        ctx.shell_cyl_y(rx, rz, 3.75, 3.55, 24.0, 35.5, "SS316L_POLISHED", "R-201_Disengager", half_cut=half_cut)
        ctx.shell_head_y(rx, rz, 35.5, 3.75, 0.20, 1, "SS316L_POLISHED", "R-201_TopHead", half_cut=half_cut)
        ctx.shell_head_y(rx, rz, 24.0, 3.75, 0.20, -1, "SS316L_POLISHED", "R-201_BotHead", half_cut=half_cut)
        ctx.cyl_y(rx - 1.2, rz - 0.6, 0.85, 27.0, 34.5, "GOLD_COATED_CONTACT", "FCC_Cyclone_1")
        ctx.cyl_y(rx + 1.2, rz - 0.6, 0.85, 27.0, 34.5, "GOLD_COATED_CONTACT", "FCC_Cyclone_2")
        ctx.cyl_y(rx, rz, 0.40, 37.3, 38.6, "FLANGE_FORGED_SS", "R-201_OvhdNozzle")
        ctx.register_equipment("R-201_FCC", [rx - 3.75, 1.5, rz - 3.75, rx + 3.75, 38.6, rz + 3.75])

        gx, gz = -29.0, -3.0
        reg = ctx.build_tray_column(gx, gz, r_out=5.25, y_bot=4.5, y_top=22.5, n_trays=0, mat_shell="REFRACTORY_BRICK", tag="R-202_Regenerator", half_cut=half_cut, liquid_pool=False)
        ctx.half_cyl_y(gx, gz, 4.75, 0.0, 5.5, 14.5, "CATALYST_ZEOLITE_TAN", "Fluid_Zeolite_Bed", n_seg=14)
        frac = ctx.build_tray_column(-18.5, -3.0, r_out=2.10, y_bot=3.5, y_top=35.0, n_trays=9, mat_shell="SS316L_POLISHED", tag="T-201_FCC_Frac", half_cut=half_cut)

        ctx.ortho_pipe([(rx + 3.65, 24.5, rz), (gx - 5.15, 24.5, gz)], 0.55, "PIPING_N2_AMBER", "Spent_Standpipe", from_tag="R-201_FCC", to_tag="R-202_Regenerator")
        ctx.ortho_pipe(_ortho_path(reg["y_west"](7.5), (rx + 0.65, 3.0, rz), mid_x=rx + 0.65), 0.55, "SAFETY_RED_VALVE", "Regen_Standpipe", from_tag="R-202_Regenerator", to_tag="R-201_FCC")
        ctx.ortho_pipe(_ortho_path((rx, 38.6, rz), frac["y_west"](24.0), mid_y=40.5, mid_z=2.5), 0.45, "PIPING_H2_ROSE", "Cracked_Vapor_To_Frac", from_tag="R-201_FCC", to_tag="T-201_FCC_Frac")

    def u300(ctx: CT2PlantContext, half_cut: bool):
        # F-201 VB Coil Furnace (8x5.5x12 m) -> D-201 Soaker Drum (OD 3.2x16 m, 435 C) -> T-202 VB Frac (OD 3.6x28 m)
        fx, fz = -9.5, -3.0
        fvb = ctx.build_box_unit(fx - 4.0, 0.0, fz - 2.75, fx + 4.0, 12.0, fz + 2.75, wall=0.35, mat="REFRACTORY_BRICK", tag="F-201_VB_Heater", half_cut=half_cut)
        for dx in (-1.6, 0.0, 1.6):
            ctx.cyl_y(fx + dx, fz - 0.6, 0.24, 1.5, 11.0, "SS304_SATIN", f"VB_Coil_{dx:+.1f}")
        soak = ctx.build_tray_column(-1.5, fz, r_out=1.60, y_bot=2.5, y_top=16.5, n_trays=5, mat_shell="INSULATION_CLAD_ALU", tag="D-201_Soaker_435C", half_cut=half_cut)
        vbfr = ctx.build_tray_column(-1.5, 8.5, r_out=1.80, y_bot=3.0, y_top=27.0, n_trays=7, mat_shell="SS316L_POLISHED", tag="T-202_VB_Frac", half_cut=half_cut)
        ctx.ortho_pipe([fvb["y_east"](8.5), soak["y_west"](8.5)], 0.28, "CRUDE_OIL_DARK", "VB_Coil_To_Soaker", from_tag="F-201_VB_Heater", to_tag="D-201_Soaker_435C")
        ctx.ortho_pipe(_ortho_path(soak["top"], vbfr["y_back"](16.0), mid_y=18.2), 0.26, "PIPING_N2_AMBER", "Soaker_To_VBFrac", from_tag="D-201_Soaker_435C", to_tag="T-202_VB_Frac")

    def u400(ctx: CT2PlantContext, half_cut: bool):
        # D-202A & D-202B Delayed Coker Twin Swing Drums (OD 7.6 x 28 m on 10 m concrete deck) + 26 m Decoking Derrick (to y=64 m)
        c1, c2, cz = 9.5, 19.0, -3.0
        ctx.box(c1 - 4.5, 0.0, cz - 4.5, c2 + 4.5, 10.0, cz + 4.5, "SIEMENS_PLINTH_RAL7022", "Coker_Deck_10m")
        for tag, xx, fill in [("D-202A_Coker_Active", c1, True), ("D-202B_Coker_Cutting", c2, False)]:
            ctx.build_tray_column(xx, cz, r_out=3.80, y_bot=10.5, y_top=36.0, n_trays=0, mat_shell="SS316L_POLISHED", tag=tag, half_cut=half_cut, liquid_pool=False, with_skirt=False)
            if fill:
                ctx.half_cyl_y(xx, cz, 3.45, 0.0, 11.2, 27.5, "COKE_CARBON_BLACK", "Green_PetCoke_Bed", n_seg=14)
        ctx.box(c2 - 1.5, 39.2, cz - 1.5, c2 + 1.5, 64.0, cz + 1.5, "SAFETY_YELLOW_OSHA", "Decoking_Derrick_26m")
        ctx.cyl_y(c2, cz, 0.22, 16.0, 63.5, "PIPING_DI_CYAN", "Hydro_Jet_Lance")

    def u500(ctx: CT2PlantContext, half_cut: bool):
        # Merox Sweetening 1-5 + Minalk DIP
        mx, mz = 28.0, -3.0
        m1 = ctx.build_tray_column(mx, mz, r_out=1.20, y_bot=2.0, y_top=14.0, n_trays=4, mat_shell="SS304_SATIN", tag="T-203_Merox_Ext", half_cut=half_cut)
        m2 = ctx.build_tray_column(mx + 4.5, mz, r_out=1.20, y_bot=2.0, y_top=16.0, n_trays=0, mat_shell="PRODUCT_GREEN", tag="T-204_Merox_Oxd", half_cut=half_cut)
        m4 = ctx.build_horiz_vessel(mx + 2.2, 4.0, 8.5, r_out=1.50, length=9.0, mat_shell="SS316L_POLISHED", tag="V-201_Merox_DIP", half_cut=half_cut, dual_liquid=True)
        ctx.ortho_pipe(_ortho_path(m1["top"], m2["y_west"](12.0), mid_y=15.4), 0.20, "PRODUCT_GREEN", "Merox1_To_2", from_tag="T-203_Merox_Ext", to_tag="T-204_Merox_Oxd")
        ctx.ortho_pipe(_ortho_path(m2["top"], m4["top"], mid_y=17.4, mid_z=8.3), 0.20, "PRODUCT_GREEN", "Merox2_To_DIP", from_tag="T-204_Merox_Oxd", to_tag="V-201_Merox_DIP")

    def u600(ctx: CT2PlantContext, half_cut: bool):
        # Cat Desulfurization R1 / R2 Bauxite Twin Beds + H2/Fuel Gas Separator
        bx, bz = 38.5, -3.0
        r1 = ctx.build_tray_column(bx, bz, r_out=1.50, y_bot=2.5, y_top=14.5, n_trays=0, mat_shell="TITANIUM_GRADE2", tag="R-203_CatDesulf_R1", half_cut=half_cut, liquid_pool=False)
        ctx.half_cyl_y(bx, bz, 1.32, 0.0, 5.0, 12.2, "CATALYST_ZEOLITE_TAN", "Bauxite_Bed_R1", n_seg=12)
        r2 = ctx.build_tray_column(bx + 4.8, bz, r_out=1.50, y_bot=2.5, y_top=14.5, n_trays=0, mat_shell="RESIN_AMBER", tag="R-204_CatDesulf_R2", half_cut=half_cut, liquid_pool=False)
        ctx.half_cyl_y(bx + 4.8, bz, 1.32, 0.0, 5.0, 12.2, "CATALYST_PT_GOLD", "Bauxite_Bed_R2", n_seg=12)
        h2s = ctx.build_horiz_vessel(41.0, 4.0, 7.5, r_out=1.10, length=6.8, mat_shell="SS316L_POLISHED", tag="V-202_Desulf_Sep", half_cut=half_cut)
        ctx.ortho_pipe(_ortho_path(r1["top"], r2["y_west"](10.0), mid_y=16.0), 0.18, "PRODUCT_GREEN", "R203_To_R204_Swing", from_tag="R-203_CatDesulf_R1", to_tag="R-204_CatDesulf_R2")
        ctx.ortho_pipe(_ortho_path(r2["top"], h2s["top"], mid_y=16.0, mid_z=7.4), 0.18, "PRODUCT_GREEN", "R204_To_H2Sep", from_tag="R-204_CatDesulf_R2", to_tag="V-202_Desulf_Sep")
        ctx.ortho_pipe(_ortho_path(h2s["east"], (48.0, 4.0, 7.5)), 0.18, "PRODUCT_GREEN", "BL_OUT_SweetFuel", from_tag="V-202_Desulf_Sep", to_tag="BL_OUT")

    def u700(ctx: CT2PlantContext):
        ctx.ortho_pipe([(-47.5, 2.5, -3.0), (-40.5, 2.5, -3.0)], 0.30, "CRUDE_OIL_DARK", "VGO_To_FCC", from_tag="BL_IN", to_tag="R-201_FCC")
        ctx.ortho_pipe(_ortho_path((-18.5, 5.5, -3.0), (-13.5, 6.0, -3.0), mid_y=5.5), 0.28, "CRUDE_OIL_DARK", "FCC_Slurry_To_VB", from_tag="T-201_FCC_Frac", to_tag="F-201_VB_Heater")
        ctx.ortho_pipe(_ortho_path((-1.5, 4.0, 8.5), (9.5, 11.2, -3.0), mid_y=12.5, mid_z=2.5), 0.28, "CRUDE_OIL_DARK", "VB_Resid_To_CokerA", from_tag="T-202_VB_Frac", to_tag="D-202A_Coker_Active")
        ctx.ortho_pipe(_ortho_path((-1.5, 5.0, 8.5), (19.0, 11.2, -3.0), mid_y=14.0, mid_z=4.0), 0.26, "CRUDE_OIL_DARK", "VB_Resid_To_CokerB", from_tag="T-202_VB_Frac", to_tag="D-202B_Coker_Cutting")
        ctx.ortho_pipe(_ortho_path((9.5, 38.6, -3.0), (28.0, 12.0, -3.0), mid_y=40.2), 0.24, "PRODUCT_GREEN", "CokerA_Gasoline_To_Merox", from_tag="D-202A_Coker_Active", to_tag="T-203_Merox_Ext")
        ctx.ortho_pipe(_ortho_path((19.0, 38.6, -3.0), (28.0, 13.5, -3.0), mid_y=42.0), 0.22, "PRODUCT_GREEN", "CokerB_Vapor_To_Merox", from_tag="D-202B_Coker_Cutting", to_tag="T-203_Merox_Ext")
        ctx.ortho_pipe(_ortho_path((31.5, 5.7, 8.4), (38.5, 12.0, -3.0), mid_y=18.5, mid_z=-11.0), 0.20, "PRODUCT_GREEN", "MeroxDIP_To_CatDesulf", from_tag="V-201_Merox_DIP", to_tag="R-203_CatDesulf_R1")

    labels = [
        _lbl_eq("U100_Structural_PipeRack", "1:1 REF", "Operator 1.75m + 10m Rod", "True 1:1 Meter Scale", "Reference", -47.2, 10.5, 14.5),
        _lbl_eq("U200_FCC_Riser_Regen", "R-201", "FCC Riser + Disengager", "Riser OD 1.4x34m", "520 C | <0.1s Mix", -40.5, 39.5, -3.0),
        _lbl_eq("U200_FCC_Riser_Regen", "R-202", "FCC Regenerator", "OD 10.5 x 24.0 m", "650-730 C | Zeolite", -29.0, 26.0, -3.0),
        _lbl_eq("U200_FCC_Riser_Regen", "T-201", "FCC Main Fractionator", "OD 4.2 x 36.0 m", "9 Trays | Slurry Bot", -18.5, 37.5, -3.0),
        _lbl_eq("U300_Visbreaker_Soaker_1_7", "F-201 / D-201", "VB Coil Furnace + Soaker", "Soaker OD 3.2 x 16 m", "485 -> 435 C Less Coke", -5.5, 18.0, -3.0),
        _lbl_eq("U300_Visbreaker_Soaker_1_7", "T-202", "VB Fractionator", "OD 3.6 x 28.0 m", "Distillate -> VR", -1.5, 29.0, 8.5),
        _lbl_eq("U400_Delayed_Coker_Twin", "D-202A / B", "Coker Twin Drums + 26m Derrick", "OD 7.6 x 28 m | Top 64 m", "500-650 C Cyclic", 14.5, 64.5, -3.0),
        _lbl_eq("U500_Merox_1_5_Minalk_DIP", "T-203 / T-204", "Merox 1 Extractor & 2 Oxidizer", "OD 2.4 x 14-16 m", "Co-Pc + Air", 30.2, 18.0, -3.0),
        _lbl_eq("U500_Merox_1_5_Minalk_DIP", "V-201", "Merox 4 Settler / DIP", "OD 3.0 x 9.0 m", "NaOH + DIP 90% S", 30.2, 6.2, 8.5),
        _lbl_eq("U600_Cat_Desulf_R1_R2", "R-203 / R-204", "Cat Desulf Bauxite R1/R2", "OD 3.0 x 14 m", "350-400 C | RSH->H2S", 40.9, 17.0, -3.0),
        _lbl_eq("U600_Cat_Desulf_R1_R2", "V-202", "Desulf H2/Gas Separator", "OD 2.2 x 7.0 m", "Sweet Naphtha Out", 41.0, 6.2, 7.5),
        _lbl_int("U200_FCC_Riser_Regen", "CYCLONES + BED", "2 Cyclones & Fluid Zeolite Bed", -29.0, 11.5, -2.5),
        _lbl_int("U400_Delayed_Coker_Twin", "PET COKE / JET", "Drum A Coke Fill | B Hydro Lance", 14.2, 22.0, -2.5),
        _lbl_stm("U200_FCC_Riser_Regen", "Spent & Regen Standpipes ->", -34.5, 25.0, -3.0),
        _lbl_stm("U400_Delayed_Coker_Twin", "Coker Vapor -> Merox ->", 24.0, 41.5, -3.0),
    ]

    return {
        "slug": "CT2_Plant02_HeavyOil_FCC_Coker_Sweetening",
        "title": "Plant 02 (1:1 m): Heavy Oil Conversion (FCC, Visbreaker, Coker) & Sweetening",
        "exam_part": "Part I (SR-C06, SR-C08, SR-C09, SR-C18) & Part II (SB-C08, SB-C09, SB-C15)",
        "scale_meta": SCALE_META_DEFAULT,
        "shared_units": [("U100_Structural_PipeRack", u100), ("U700_Interconnecting_Piping", u700)],
        "sectioned_units": [
            ("U200_FCC_Riser_Regen", u200),
            ("U300_Visbreaker_Soaker_1_7", u300),
            ("U400_Delayed_Coker_Twin", u400),
            ("U500_Merox_1_5_Minalk_DIP", u500),
            ("U600_Cat_Desulf_R1_R2", u600),
        ],
        "units_meta": [
            {"id": "U200_FCC_Riser_Regen", "name": "FCC Riser, Regenerator & T-201 Main Frac", "pfd": "SR-PFD-12 / SR-PFD-13 / DWG-05", "conditions": "Riser 500-540 C, 34 m | Regen OD 10.5 m, 650-730 C | Frac 36 m", "halfcut_inside": "2 disengager cyclones, spent/regen standpipes & dense fluidized tan zeolite bed", "keywords": "50 um feed drops <0.1s, carbonium ion cracking, attrition+shrinkage, Main Fractionator"},
            {"id": "U300_Visbreaker_Soaker_1_7", "name": "Visbreaker (Coil + 435 C Soaker + Frac)", "pfd": "SR-PFD-11 / DWG-06", "conditions": "Furnace 485 C | Soaker 435 C (OD 3.2 x 16 m) -> T-202 (28 m)", "halfcut_inside": "Exposed heating coils + sieve-baffled Soaker Drum & Fractionator trays", "keywords": "Lower Soaker T (435 C) + adiabatic soak yields LESS COKE than high-T coil VB"},
            {"id": "U400_Delayed_Coker_Twin", "name": "Delayed Coker Twin Drums & 64 m Derrick", "pfd": "SR-PFD-16 / DWG-06", "conditions": "OD 7.6 x 28 m drums on 10 m deck + 26 m derrick (top 64 m)", "halfcut_inside": "Drum A filled w/ pet-coke bed; Drum B w/ hydraulic cutting derrick & water-jet lance", "keywords": "CDE = (CCRf - CCRl)/CCRf, Sulfur raises coke yield & forms inseparable S-Coke bond"},
            {"id": "U500_Merox_1_5_Minalk_DIP", "name": "Merox Sweetening (1-5 & Minalk DIP)", "pfd": "SR-PFD-08 / SB-PFD-05 / DWG-11", "conditions": "Extractor + Oxidizer (OD 2.4 m) + V-201 DIP Settler", "halfcut_inside": "1. Extractor trays, 2. Oxidizer tower, 4. Horizontal Settler dual phases + DIP", "keywords": "4 NaSR + O2 + 2 H2O -> 2 RSSR + 4 NaOH; Minalk DIP stops peroxide attack"},
            {"id": "U600_Cat_Desulf_R1_R2", "name": "Cat Desulfurization Twin R1/R2 & V-202", "pfd": "SR-PFD-09 / DWG-12", "conditions": "350-400 C vapor over Clay/Bauxite | Steam + Air regen", "halfcut_inside": "Swing R1 active bauxite bed (R-SH -> H2S) + R2 regen bed + V-202 H2/Fuel Gas sep", "keywords": "Unlike Merox, cracks R-SH completely to H2S (stripped out) below 400 C"},
        ],
        "flow_paths": [
            {"name": "FCC Riser -> Disengager -> Regen & Main Frac", "color": "#f59e0b", "pts": [[-40.5, 2.5, -3.0], [-40.5, 38.6, -3.0], [-29.0, 24.5, -3.0], [-18.5, 24.0, -3.0]]},
            {"name": "Visbreaker -> Delayed Coker Twin Drums", "color": "#38bdf8", "pts": [[-9.5, 8.5, -3.0], [-1.5, 16.5, -3.0], [-1.5, 18.2, 8.5], [9.5, 11.2, -3.0], [9.5, 40.2, -3.0]]},
            {"name": "Merox 1-5 -> DIP -> Cat Desulf R1/R2", "color": "#10b981", "pts": [[28.0, 15.0, -3.0], [32.5, 17.0, -3.0], [30.2, 5.7, 8.4], [38.5, 12.0, -3.0], [43.3, 15.0, -3.0], [41.0, 5.7, 7.4]]},
        ],
        "labels_3d": labels,
    }


# =============================================================================
# PLANT 03: REFORMING, HDS, ISOMERIZATION, CO SHIFT & 3-STAGE CLAUS SRU (1:1 METERS)
# =============================================================================
def plant03_spec() -> dict[str, Any]:
    def u100(ctx: CT2PlantContext):
        _build_common_u100(ctx)

    def u200(ctx: CT2PlantContext, half_cut: bool):
        # R-301 HDT (OD 3.2x18 m) -> V-301 HP H2 Sep -> T-301 Amine Scrubber (OD 2.4x22 m)
        r301 = ctx.build_tray_column(-40.5, -3.0, r_out=1.60, y_bot=2.5, y_top=17.5, n_trays=0, mat_shell="SS316L_POLISHED", tag="R-301_HDT_Reactor", half_cut=half_cut, liquid_pool=False)
        ctx.half_cyl_y(-40.5, -3.0, 1.38, 0.0, 11.5, 15.5, "CATALYST_PT_GOLD", "Top_CoMo_Bed", n_seg=12)
        ctx.half_cyl_y(-40.5, -3.0, 1.38, 0.0, 5.0, 9.0, "CATALYST_ZEOLITE_TAN", "Bot_NiMo_Bed", n_seg=12)
        v301 = ctx.build_horiz_vessel(-37.0, 4.0, 8.5, r_out=1.20, length=7.0, mat_shell="SS316L_POLISHED", tag="V-301_HPH2Sep", half_cut=half_cut)
        t301 = ctx.build_tray_column(-33.5, -3.0, r_out=1.20, y_bot=2.5, y_top=21.5, n_trays=5, mat_shell="SS304_SATIN", tag="T-301_AmineScrub", half_cut=half_cut)
        ctx.ortho_pipe(_ortho_path(r301["top"], v301["top"], mid_y=19.2, mid_z=8.3), 0.22, "PIPING_H2_ROSE", "HDT_To_HPH2Sep", from_tag="R-301_HDT_Reactor", to_tag="V-301_HPH2Sep")
        ctx.ortho_pipe(_ortho_path(v301["top"], t301["y_front"](12.0), mid_y=12.0), 0.20, "PIPING_N2_AMBER", "HPH2Sep_To_Amine", from_tag="V-301_HPH2Sep", to_tag="T-301_AmineScrub")

    def u300(ctx: CT2PlantContext, half_cut: bool):
        # 4-Stage Reformer with progressive sizes: R1 OD 2.4 < R2 OD 2.8 < R3 OD 3.2 < R4 OD 3.8
        heaters = []
        reactors = []
        r_specs = [(1.20, 10.0), (1.40, 12.0), (1.60, 14.0), (1.90, 16.0)]
        xs = (-25.5, -18.5, -11.5, -4.5)
        for k, (xx, (rad, ht)) in enumerate(zip(xs, r_specs)):
            fh = ctx.build_box_unit(xx - 2.3, 0.5, -5.2, xx + 2.3, 10.0, -0.8, 0.30, "REFRACTORY_BRICK", f"F-30{k+1}_Heater", half_cut=half_cut)
            rk = ctx.build_tray_column(xx, 8.0, r_out=rad, y_bot=2.0, y_top=2.0 + ht, n_trays=0, mat_shell="TITANIUM_GRADE2", tag=f"R-30{k+2}_RefR{k+1}", half_cut=half_cut, liquid_pool=False)
            ctx.half_cyl_y(xx, 8.0, rad * 0.85, 0.0, 4.0, 0.5 + ht, "CATALYST_PT_GOLD", f"Pt_Al2O3_Bed_{k+1}", n_seg=12)
            heaters.append(fh)
            reactors.append(rk)
            ctx.ortho_pipe(_ortho_path(fh["y_front"](7.5), rk["y_back"](7.5), mid_z=2.5), 0.20, "PIPING_H2_ROSE", f"F30{k+1}_To_R{k+1}", from_tag=f"F-30{k+1}_Heater", to_tag=f"R-30{k+2}_RefR{k+1}")
        for k in range(3):
            rk, fh_next = reactors[k], heaters[k + 1]
            ctx.ortho_pipe(_ortho_path(rk["top"], fh_next["y_front"](7.5), mid_y=rk["y_top"] + 2.2, mid_z=0.5), 0.20, "PRODUCT_GREEN", f"R{k+1}_To_F{k+2}", from_tag=f"R-30{k+2}_RefR{k+1}", to_tag=f"F-30{k+2}_Heater")

    def u400(ctx: CT2PlantContext, half_cut: bool):
        # Isomerization + AlCl3 Recovery / HCl Stripper
        iso = ctx.build_tray_column(3.5, -3.0, r_out=1.40, y_bot=2.0, y_top=14.5, n_trays=0, mat_shell="SS316L_POLISHED", tag="R-305_Isom", half_cut=half_cut, liquid_pool=False)
        ctx.half_cyl_y(3.5, -3.0, 1.20, 0.0, 4.5, 12.2, "RESIN_AMBER", "Isom_Cat_Bed", n_seg=12)
        rec = ctx.build_tray_column(9.0, -3.0, r_out=1.10, y_bot=2.0, y_top=19.5, n_trays=5, mat_shell="SS304_SATIN", tag="T-302_AlCl3Strip", half_cut=half_cut)
        ctx.ortho_pipe(_ortho_path(iso["top"], rec["y_west"](12.0), mid_y=16.5), 0.18, "PRODUCT_GREEN", "Isom_To_AlCl3Strip", from_tag="R-305_Isom", to_tag="T-302_AlCl3Strip")
        ctx.ortho_pipe(_ortho_path(rec["top"], iso["y_east"](11.0), mid_y=21.0), 0.14, "PIPING_DI_CYAN", "HCl_Recycle", from_tag="T-302_AlCl3Strip", to_tag="R-305_Isom")
        ctx.ortho_pipe(_ortho_path(rec["bot_east"], (12.0, 2.6, -3.0)), 0.18, "PRODUCT_GREEN", "BL_OUT_Isomerate", from_tag="T-302_AlCl3Strip", to_tag="BL_OUT")

    def u500(ctx: CT2PlantContext, half_cut: bool):
        # Steam Reformer -> HTS (FeO/Cr2O3) -> LTS (Cu/ZnO)
        sref = ctx.build_box_unit(14.5 - 3.2, 0.5, -5.8, 14.5 + 3.2, 14.5, -0.2, 0.35, "REFRACTORY_BRICK", "F-305_SteamRef", half_cut=half_cut)
        hts = ctx.build_tray_column(21.0, -3.0, r_out=1.60, y_bot=2.0, y_top=12.5, n_trays=0, mat_shell="TITANIUM_GRADE2", tag="R-306_HTS", half_cut=half_cut, liquid_pool=False)
        ctx.half_cyl_y(21.0, -3.0, 1.38, 0.0, 4.0, 10.5, "REFRACTORY_BRICK", "FeO_Cr2O3_Bed", n_seg=12)
        lts = ctx.build_tray_column(26.5, -3.0, r_out=1.70, y_bot=2.0, y_top=12.5, n_trays=0, mat_shell="COPPER_COIL", tag="R-307_LTS", half_cut=half_cut, liquid_pool=False)
        ctx.half_cyl_y(26.5, -3.0, 1.48, 0.0, 4.0, 10.5, "CATALYST_PT_GOLD", "CuO_ZnO_Bed", n_seg=12)
        ctx.ortho_pipe([sref["y_east"](9.5), hts["y_west"](9.5)], 0.22, "PIPING_N2_AMBER", "Syngas_To_HTS", from_tag="F-305_SteamRef", to_tag="R-306_HTS")
        ctx.ortho_pipe([hts["y_east"](8.5), lts["y_west"](8.5)], 0.22, "PIPING_DI_CYAN", "HTS_To_LTS", from_tag="R-306_HTS", to_tag="R-307_LTS")
        ctx.ortho_pipe(_ortho_path(lts["top"], (26.5, 14.5, 6.5)), 0.20, "PIPING_H2_ROSE", "BL_OUT_PureH2", from_tag="R-307_LTS", to_tag="BL_OUT")

    def u600(ctx: CT2PlantContext, half_cut: bool):
        # 3-Stage Claus SRU: Furnace -> 3 Al2O3 Beds + 3 Yellow Sulfur Condensers in strict series
        cf = ctx.build_box_unit(32.5 - 2.2, 0.5, -5.2, 32.5 + 2.2, 10.0, -0.8, 0.30, "REFRACTORY_BRICK", "F-306_ClausFurnace", half_cut=half_cut)
        prev_tag, prev_pt = "F-306_ClausFurnace", cf["y_east"](7.0)
        for k, bx in enumerate((37.5, 42.5, 47.5)):
            bed_tag = f"R-30{k+8}_ClausBed{k+1}"
            cnd_tag = f"E-30{k+1}_SulfurCond{k+1}"
            bed = ctx.build_tray_column(bx, -3.0, r_out=1.10, y_bot=2.0, y_top=12.0, n_trays=0, mat_shell="SS304_SATIN", tag=bed_tag, half_cut=half_cut, liquid_pool=False)
            ctx.half_cyl_y(bx, -3.0, 0.92, 0.0, 3.8, 9.8, "CATALYST_ZEOLITE_TAN", f"Al2O3_Cat_{k+1}", n_seg=12)
            cnd = ctx.build_horiz_vessel(bx, 2.8, 7.0, r_out=0.95, length=3.8, mat_shell="SULFUR_YELLOW", tag=cnd_tag, half_cut=half_cut)
            ctx.ortho_pipe(_ortho_path(prev_pt, bed["y_west"](7.5), mid_y=13.5), 0.18, "SULFUR_YELLOW", f"To_{bed_tag}", from_tag=prev_tag, to_tag=bed_tag)
            ctx.ortho_pipe(_ortho_path(bed["top"], cnd["top"], mid_y=13.5, mid_z=6.9), 0.16, "SULFUR_YELLOW", f"{bed_tag}_To_{cnd_tag}", from_tag=bed_tag, to_tag=cnd_tag)
            prev_tag, prev_pt = cnd_tag, cnd["east"]
        ctx.ortho_pipe(_ortho_path(prev_pt, (51.0, 2.8, 7.0)), 0.18, "SULFUR_YELLOW", "BL_OUT_MoltenSulfur", from_tag=prev_tag, to_tag="BL_OUT")

    def u700(ctx: CT2PlantContext):
        ctx.ortho_pipe([(-47.0, 12.0, -3.0), (-42.1, 12.0, -3.0)], 0.24, "PRODUCT_GREEN", "SourNaphtha_In", from_tag="BL_IN", to_tag="R-301_HDT_Reactor")
        ctx.ortho_pipe(_ortho_path((-33.5, 17.0, -3.0), (-27.8, 6.5, -3.0), mid_y=17.0), 0.22, "PRODUCT_GREEN", "SweetNaphtha_To_F301", from_tag="T-301_AmineScrub", to_tag="F-301_Heater")
        ctx.ortho_pipe(_ortho_path((-4.5, 19.8, 8.0), (2.1, 10.5, -3.0), mid_y=19.8, mid_z=2.0), 0.20, "PRODUCT_GREEN", "Reformate_To_Isom", from_tag="R-305_RefR4", to_tag="R-305_Isom")
        ctx.ortho_pipe([(11.3, 6.5, -3.0), (14.5, 6.5, -3.0)], 0.20, "PIPING_DI_CYAN", "NG_Steam_To_SteamRef", from_tag="BL_IN", to_tag="F-305_SteamRef")
        ctx.ortho_pipe(_ortho_path((-33.5, 23.2, -3.0), (32.5, 10.0, -3.0), mid_y=24.0, mid_z=-11.0), 0.20, "SULFUR_YELLOW", "H2S_AcidGas_To_Claus", from_tag="T-301_AmineScrub", to_tag="F-306_ClausFurnace")

    labels = [
        _lbl_eq("U100_Structural_PipeRack", "1:1 REF", "Operator 1.75m + 10m Rod", "True 1:1 Meter Scale", "Reference", -47.2, 10.5, 14.5),
        _lbl_eq("U200_HDT_HDS_Amine", "R-301 / V-301", "HDT Reactor & HP H2 Sep", "OD 3.2 x 18 m", "Co-Mo / Ni-Mo", -40.5, 20.0, -3.0),
        _lbl_eq("U200_HDT_HDS_Amine", "T-301", "MEA Amine Scrubber", "OD 2.4 x 22 m", "H2S -> Claus", -33.5, 23.5, -3.0),
        _lbl_eq("U300_CatReformer_F1_R4", "F-301..304", "4 Interstage Reheaters", "4.6 x 4.4 x 9.5 m", "Endothermic Reheat", -15.0, 11.5, -3.0),
        _lbl_eq("U300_CatReformer_F1_R4", "R-302..305", "4-Stage Reformer R1..R4", "OD 2.4 < 2.8 < 3.2 < 3.8 m", "490-525 C | Pt/Al2O3", -11.5, 20.5, 8.0),
        _lbl_eq("U400_Isomerization_AlCl3", "R-305", "Isomerization Reactor", "OD 2.8 x 15 m", "150-200 C | H2", 3.5, 16.5, -3.0),
        _lbl_eq("U400_Isomerization_AlCl3", "T-302", "AlCl3 Rec. & HCl Stripper", "OD 2.2 x 20 m", "RON 65 -> 88", 9.0, 21.5, -3.0),
        _lbl_eq("U500_SteamRef_HTS_LTS", "F-305", "Steam Reformer Box", "6.4 x 5.6 x 14 m", "CH4 + H2O -> Syngas", 14.5, 16.0, -3.0),
        _lbl_eq("U500_SteamRef_HTS_LTS", "R-306 / R-307", "HTS (FeO) & LTS (Cu/ZnO)", "OD 3.2-3.4 x 12 m", "450 -> 200 C Shift", 23.8, 15.0, -3.0),
        _lbl_eq("U600_Claus_3Stage_SRU", "F-306", "Claus Thermal Furnace", "4.4 x 4.4 x 9.5 m", "1200 C | 65% S", 32.5, 11.8, -3.0),
        _lbl_eq("U600_Claus_3Stage_SRU", "R-308..310 / E-301..3", "3-Stage Al2O3 Beds + Condensers", "OD 2.2 x 11 m + Cond.", "97.9% S Recovery", 42.5, 14.5, -3.0),
        _lbl_int("U200_HDT_HDS_Amine", "CoMo + NiMo", "Dual S/N Catalyst Beds", -40.5, 12.0, -2.5),
        _lbl_int("U300_CatReformer_F1_R4", "STEPPED R1..R4", "Diameter Steps Up R1->R4", -11.5, 11.0, 8.0),
        _lbl_stm("U600_Claus_3Stage_SRU", "H2S Acid Gas Overhead -> Claus", 0.0, 25.0, -11.0),
    ]

    return {
        "slug": "CT2_Plant03_Reforming_HDS_COShift_ClausSRU",
        "title": "Plant 03 (1:1 m): Hydrotreating, 4-Stage Reformer (F1-R4), Isomerization, CO Shift & Claus",
        "exam_part": "Part I (SR-C05, SR-C07) & Part II (SB-C10..SB-C14)",
        "scale_meta": SCALE_META_DEFAULT,
        "shared_units": [("U100_Structural_PipeRack", u100), ("U700_Interconnecting_Piping", u700)],
        "sectioned_units": [
            ("U200_HDT_HDS_Amine", u200),
            ("U300_CatReformer_F1_R4", u300),
            ("U400_Isomerization_AlCl3", u400),
            ("U500_SteamRef_HTS_LTS", u500),
            ("U600_Claus_3Stage_SRU", u600),
        ],
        "units_meta": [
            {"id": "U200_HDT_HDS_Amine", "name": "Naphtha HDS (R-301), V-301 & Amine Scrubber", "pfd": "SR-PFD-10 / SB-PFD-04 / DWG-07", "conditions": "OD 3.2 x 18 m | 250-450 C | Co-Mo (S) + Ni-Mo (N)", "halfcut_inside": "Dual Co-Mo & Ni-Mo catalyst beds, HP H2 Separator & MEA Scrubber trays", "keywords": "C-S hydrogenolysis -> H2S + amine loop to Claus; HDS targets S vs HDT targets S/N/O/olefins"},
            {"id": "U300_CatReformer_F1_R4", "name": "4-Stage Reformer (R1 2.4m -> R4 3.8m)", "pfd": "SR-PFD-15 / DWG-07", "conditions": "490-525 C | 0.5-0.8% Pt/Al2O3 | Interstage Reheaters F1..F4", "halfcut_inside": "4 progressively wider radial-flow Pt beds alternating with 4 fired heaters", "keywords": "Endothermic naphthene dehydrogenation demands 4 heaters; H2 recycle suppresses coking"},
            {"id": "U400_Isomerization_AlCl3", "name": "Naphtha Isomerization & AlCl3 Recovery", "pfd": "SB-PFD-03 / 2026 CO2-II", "conditions": "150-200 C | 15-20 bar | H2 + HCl promoter -> RON 88", "halfcut_inside": "Isom bed + AlCl3/HCl overhead stripper & recycle loop", "keywords": "H2 stops hydrocracking/coking; AlCl3 recovered overhead + HCl recycled"},
            {"id": "U500_SteamRef_HTS_LTS", "name": "Steam Reformer + 2-Stage CO Shift (HTS/LTS)", "pfd": "SB-PFD-06 Panel A / DWG-13", "conditions": "HTS FeO (350-550 C) -> LTS Cu/ZnO (150-250 C) <0.3% CO", "halfcut_inside": "Exposed HTS fast-kinetics iron bed and LTS equilibrium-cooled copper/zinc bed", "keywords": "CO+H2O <-> CO2+H2 (-41 kJ/mol): high T fast kinetics (HTS), low T high eq conv (LTS)"},
            {"id": "U600_Claus_3Stage_SRU", "name": "3-Stage Claus SRU & Liquid Sulfur Condensers", "pfd": "SB-PFD-06 Panel B / DWG-13", "conditions": "Thermal 1200 C + 3 Al2O3 Beds (89.5% -> 96.0% -> 97.9%)", "halfcut_inside": "Thermal furnace, 3 Al2O3 catalytic beds & bright yellow liquid sulfur condensers", "keywords": "Multi-stage cooling removes liquid S product driving exothermic equilibrium right via Le Chatelier"},
        ],
        "flow_paths": [
            {"name": "Sour Naphtha -> HDS -> F1..R4 -> Isomerization", "color": "#10b981", "pts": [[-40.5, 19.0, -3.0], [-33.5, 17.0, -3.0], [-25.5, 7.5, -3.0], [-18.5, 7.5, 8.0], [-4.5, 19.8, 8.0], [3.5, 16.5, -3.0], [9.0, 12.0, -3.0]]},
            {"name": "Acid Gas (H2S) -> Claus 3-Stage Sulfur Recovery", "color": "#eab308", "pts": [[-33.5, 23.2, -3.0], [-33.5, 24.0, -11.0], [32.5, 24.0, -11.0], [32.5, 10.0, -3.0], [37.5, 13.5, -3.0], [42.5, 13.5, -3.0], [47.5, 13.5, -3.0]]},
        ],
        "labels_3d": labels,
    }


# =============================================================================
# PLANT 04: PETROCHEMICALS (CRACKER, SOHIO, CUMENE, PHENOL, FT & POLYMERS) (1:1 M)
# =============================================================================
def plant04_spec() -> dict[str, Any]:
    def u100(ctx: CT2PlantContext):
        _build_common_u100(ctx)

    def u200(ctx: CT2PlantContext, half_cut: bool):
        # F-401 Steam Cracker (12 x 6.5 x 16 m + 30 m stack) -> E-401 TLE Quench Boiler (OD 2.2 x 14 m)
        fc = ctx.build_box_unit(-44.0, 0.5, -6.25, -32.0, 16.5, 0.25, 0.35, "REFRACTORY_BRICK", "F-401_SteamCracker", half_cut=half_cut)
        for k in range(4):
            ctx.cyl_y(-42.0 + k * 2.6, -3.2, 0.24, 1.8, 15.0, "PIPING_H2_ROSE", f"Cracker_Coil_{k+1}")
        ctx.cyl_y(-38.0, -4.0, 0.95, 16.5, 32.0, "STRUCTURAL_SLATE_IS800", "F401_Stack", r_in=0.78)
        tle = ctx.build_tray_column(-27.5, -3.0, r_out=1.10, y_bot=4.0, y_top=17.5, n_trays=0, mat_shell="SS316L_POLISHED", tag="E-401_TLE_Quench", half_cut=half_cut, liquid_pool=False)
        for tx in (-0.42, 0.0, 0.42):
            ctx.cyl_y(-27.5 + tx, -3.0, 0.14, 4.5, 16.8, "GOLD_COATED_CONTACT", f"TLE_Tube_{tx:+.2f}")
        ctx.ortho_pipe([fc["y_east"](12.0), tle["y_west"](12.0)], 0.30, "PIPING_H2_ROSE", "Cracker_To_TLE", from_tag="F-401_SteamCracker", to_tag="E-401_TLE_Quench")

    def u300(ctx: CT2PlantContext, half_cut: bool):
        # R-401 Sohio Fluid Bed (OD 6.5 x 20 m) -> T-401 Scrubber (OD 3.0x24 m) + R-402 Cumene 3-Bed Cold-Shot (OD 3.2x18 m)
        r401 = ctx.build_tray_column(-19.5, -3.0, r_out=3.25, y_bot=3.0, y_top=20.0, n_trays=0, mat_shell="SS316L_POLISHED", tag="R-401_Sohio_Fluid", half_cut=half_cut, liquid_pool=False)
        ctx.half_cyl_y(-19.5, -3.0, 2.85, 0.0, 5.0, 14.0, "CATALYST_ZEOLITE_TAN", "MoBiP_FluidBed", n_seg=12)
        for ry in (7.0, 9.5, 12.0):
            ctx.cyl_y(-19.5, -3.0, 1.80, ry, ry + 0.25, "COPPER_COIL", f"Sohio_SteamCoil_{ry:.1f}")
        t401 = ctx.build_tray_column(-12.0, -3.0, r_out=1.50, y_bot=2.5, y_top=23.5, n_trays=6, mat_shell="SS304_SATIN", tag="T-401_SohioScrub", half_cut=half_cut)
        r402 = ctx.build_tray_column(-15.5, 8.5, r_out=1.60, y_bot=2.5, y_top=18.5, n_trays=0, mat_shell="TITANIUM_GRADE2", tag="R-402_Cumene_ColdShot", half_cut=half_cut, liquid_pool=False)
        for k, yb in enumerate((4.5, 9.0, 13.5)):
            ctx.half_cyl_y(-15.5, 8.5, 1.38, 0.0, yb, yb + 2.5, "CATALYST_PT_GOLD", f"H3PO4_Bed_{k+1}", n_seg=12)
        ctx.ortho_pipe(_ortho_path(r401["top"], t401["y_west"](15.0), mid_y=21.8), 0.24, "PRODUCT_GREEN", "Sohio_To_Scrub", from_tag="R-401_Sohio_Fluid", to_tag="T-401_SohioScrub")
        ctx.ortho_pipe(_ortho_path(t401["top"], (-12.0, 26.5, -3.0)), 0.20, "PRODUCT_GREEN", "BL_OUT_ACN", from_tag="T-401_SohioScrub", to_tag="BL_OUT")
        ctx.ortho_pipe(_ortho_path(r402["bot_east"], (-11.0, 3.2, 8.5)), 0.20, "PRODUCT_GREEN", "BL_OUT_Cumene", from_tag="R-402_Cumene_ColdShot", to_tag="BL_OUT")

    def u400(ctx: CT2PlantContext, half_cut: bool):
        # Phenol Hydrochlorination (CuCl2 + SiO2) + EB/Styrene Tower
        r1 = ctx.build_tray_column(-3.5, -3.0, r_out=1.30, y_bot=2.5, y_top=14.5, n_trays=0, mat_shell="RESIN_AMBER", tag="R-403_Phenol_CuCl2", half_cut=half_cut, liquid_pool=False)
        r2 = ctx.build_tray_column(2.0, -3.0, r_out=1.30, y_bot=2.5, y_top=14.5, n_trays=0, mat_shell="SS316L_POLISHED", tag="R-404_Phenol_SiO2", half_cut=half_cut, liquid_pool=False)
        st = ctx.build_tray_column(-0.8, 8.5, r_out=1.50, y_bot=2.5, y_top=22.0, n_trays=5, mat_shell="PRODUCT_GREEN", tag="T-402_EB_Styrene", half_cut=half_cut)
        ctx.ortho_pipe(_ortho_path(r1["top"], r2["y_west"](10.0), mid_y=16.5), 0.18, "PIPING_N2_AMBER", "PhCl_To_R404", from_tag="R-403_Phenol_CuCl2", to_tag="R-404_Phenol_SiO2")
        ctx.ortho_pipe(_ortho_path(r2["top"], r1["y_east"](11.0), mid_y=17.8), 0.14, "PIPING_DI_CYAN", "HCl_ClosedRecycle", from_tag="R-404_Phenol_SiO2", to_tag="R-403_Phenol_CuCl2")
        ctx.ortho_pipe(_ortho_path(r2["bot_east"], (5.0, 3.0, -3.0)), 0.18, "PRODUCT_GREEN", "BL_OUT_Phenol", from_tag="R-404_Phenol_SiO2", to_tag="BL_OUT")
        ctx.ortho_pipe(_ortho_path(st["top"], (-0.8, 25.0, 8.5)), 0.20, "PRODUCT_GREEN", "BL_OUT_Styrene", from_tag="T-402_EB_Styrene", to_tag="BL_OUT")

    def u500(ctx: CT2PlantContext, half_cut: bool):
        # F-402 Coke Oven (10 x 6 x 9 m) -> R-405 FT Arge + R-406 FT Synthol Riser
        co = ctx.build_box_unit(11.0 - 5.0, 0.5, -6.0, 11.0 + 5.0, 9.5, 0.0, 0.35, "REFRACTORY_BRICK", "F-402_CokeOven", half_cut=half_cut)
        ctx.half_cyl_y(11.0, -3.0, 2.2, 0.0, 1.0, 6.2, "COKE_CARBON_BLACK", "Coke_Charge_Bed", n_seg=12)
        arge = ctx.build_tray_column(20.5, -3.0, r_out=1.60, y_bot=2.5, y_top=17.5, n_trays=0, mat_shell="SS316L_POLISHED", tag="R-405_FT_Arge", half_cut=half_cut, liquid_pool=False)
        for tx in (-0.65, 0.0, 0.65):
            ctx.cyl_y(20.5 + tx, -3.0, 0.16, 4.0, 15.8, "CATALYST_PT_GOLD", f"Arge_CoFe_Tube_{tx:+.2f}")
        syn = ctx.build_tray_column(16.0, 8.5, r_out=1.40, y_bot=2.5, y_top=26.5, n_trays=0, mat_shell="PIPING_N2_AMBER", tag="R-406_FT_Synthol", half_cut=half_cut, liquid_pool=False)
        ctx.ortho_pipe(_ortho_path(co["top"], arge["y_west"](12.0), mid_y=12.0), 0.22, "PIPING_DI_CYAN", "CokeSyngas_To_Arge", from_tag="F-402_CokeOven", to_tag="R-405_FT_Arge")
        ctx.ortho_pipe(_ortho_path(co["y_front"](7.5), syn["y_back"](14.0), mid_y=14.0, mid_z=4.0), 0.22, "PIPING_DI_CYAN", "CokeSyngas_To_Synthol", from_tag="F-402_CokeOven", to_tag="R-406_FT_Synthol")
        ctx.ortho_pipe(_ortho_path(arge["top"], (20.5, 20.5, -3.0)), 0.18, "PRODUCT_GREEN", "BL_OUT_FTWax", from_tag="R-405_FT_Arge", to_tag="BL_OUT")

    def u600(ctx: CT2PlantContext, half_cut: bool):
        # R-407 HDPE ZN CSTR (OD 4.0 x 14 m, wall 0.10 m) & R-408 LDPE 2500 atm Forged Autoclave (OD 2.2 m, wall 0.36 m!)
        hdpe = ctx.build_agitated_reactor(29.5, -3.0, r_out=2.00, y_bot=2.5, y_top=13.5, mat_shell="SS316L_POLISHED", tag="R-407_HDPE_ZN", half_cut=half_cut, n_impellers=2, mat_contents="PRODUCT_GREEN", wall_override=0.10)
        ldpe = ctx.build_agitated_reactor(37.5, -3.0, r_out=1.10, y_bot=2.5, y_top=13.5, mat_shell="FLANGE_FORGED_SS", tag="R-408_LDPE_2500atm", half_cut=half_cut, n_impellers=3, mat_contents="BRINE_WATER_BLUE", wall_override=0.36)
        ctx.ortho_pipe(_ortho_path(hdpe["y_east"](6.5), (33.5, 6.5, -3.0)), 0.18, "PRODUCT_GREEN", "BL_OUT_HDPE", from_tag="R-407_HDPE_ZN", to_tag="BL_OUT")
        ctx.ortho_pipe(_ortho_path(ldpe["y_east"](6.5), (41.5, 6.5, -3.0)), 0.16, "BRINE_WATER_BLUE", "BL_OUT_LDPE", from_tag="R-408_LDPE_2500atm", to_tag="BL_OUT")

    def u700(ctx: CT2PlantContext):
        ctx.ortho_pipe([(-47.5, 6.5, -3.0), (-44.0, 6.5, -3.0)], 0.28, "CRUDE_OIL_DARK", "Naphtha_To_Cracker", from_tag="BL_IN", to_tag="F-401_SteamCracker")
        ctx.ortho_pipe(_ortho_path((-27.5, 19.3, -3.0), (-19.5, 22.0, -3.0), mid_y=21.2), 0.24, "PRODUCT_GREEN", "Propylene_To_Sohio", from_tag="E-401_TLE_Quench", to_tag="R-401_Sohio_Fluid")
        ctx.ortho_pipe(_ortho_path((-27.5, 15.0, -3.0), (-15.5, 20.5, 8.5), mid_y=20.0, mid_z=4.0), 0.22, "PRODUCT_GREEN", "Propylene_To_Cumene", from_tag="E-401_TLE_Quench", to_tag="R-402_Cumene_ColdShot")
        ctx.ortho_pipe([(-6.5, 6.5, -3.0), (-4.8, 6.5, -3.0)], 0.18, "RESIN_AMBER", "Benzene_To_Phenol", from_tag="BL_IN", to_tag="R-403_Phenol_CuCl2")
        ctx.ortho_pipe(_ortho_path((-27.5, 19.3, -3.0), (-0.8, 13.0, 8.5), mid_y=24.2, mid_z=8.5), 0.22, "PRODUCT_GREEN", "Ethylene_To_EBStyrene", from_tag="E-401_TLE_Quench", to_tag="T-402_EB_Styrene")
        ctx.ortho_pipe(_ortho_path((-27.5, 19.3, -3.0), (27.3, 10.5, -3.0), mid_y=25.0, mid_z=-11.0), 0.24, "PRODUCT_GREEN", "Ethylene_To_HDPE", from_tag="E-401_TLE_Quench", to_tag="R-407_HDPE_ZN")
        ctx.ortho_pipe(_ortho_path((-27.5, 19.3, -3.0), (36.2, 10.5, -3.0), mid_y=26.2, mid_z=-11.0), 0.22, "PRODUCT_GREEN", "Ethylene_To_LDPE", from_tag="E-401_TLE_Quench", to_tag="R-408_LDPE_2500atm")

    labels = [
        _lbl_eq("U100_Structural_PipeRack", "1:1 REF", "Operator 1.75m + 10m Rod", "True 1:1 Meter Scale", "Reference", -47.2, 10.5, 14.5),
        _lbl_eq("U200_Cracker_TLE", "F-401", "850 C Steam Cracker", "12 x 6.5 x 16 m + 32m Stack", "<0.5s | Trace H2S", -38.0, 19.5, -3.0),
        _lbl_eq("U200_Cracker_TLE", "E-401", "TLE Quench Boiler", "OD 2.2 x 14 m", "Freeze Cracking", -27.5, 19.8, -3.0),
        _lbl_eq("U300_Sohio_Cumene_ColdShot", "R-401", "Sohio ACN Fluid Bed", "OD 6.5 x 20 m", "Mo-Bi-P 450 C", -19.5, 22.5, -3.0),
        _lbl_eq("U300_Sohio_Cumene_ColdShot", "T-401", "Sohio Water/H2SO4 Scrub", "OD 3.0 x 24 m", "NH3 Neutralize", -12.0, 25.5, -3.0),
        _lbl_eq("U300_Sohio_Cumene_ColdShot", "R-402", "Cumene 3-Bed Cold-Shot", "OD 3.2 x 18 m", "C3H8 Quench", -15.5, 20.5, 8.5),
        _lbl_eq("U400_Phenol_EB_Styrene", "R-403 / R-404", "Phenol HydroCl2 Reactors", "OD 2.6 x 14 m", "CuCl2 240C -> SiO2 350C", -0.8, 16.5, -3.0),
        _lbl_eq("U400_Phenol_EB_Styrene", "T-402", "EB AlCl3 & Styrene Tower", "OD 3.0 x 22 m", "Dilution Steam", -0.8, 24.0, 8.5),
        _lbl_eq("U500_CokeOven_FischerTropsch", "F-402", "By-Product Coke Oven", "10 x 6 x 9 m", "1050 C | Foul Main", 11.0, 11.0, -3.0),
        _lbl_eq("U500_CokeOven_FischerTropsch", "R-405 / R-406", "FT Arge & Synthol Riser", "Arge 17.5m | Synthol 26.5m", "Co/Fe 220-330 C", 18.2, 28.0, 2.0),
        _lbl_eq("U600_HDPE_ZN_LDPE_Autoclave", "R-407", "HDPE Ziegler-Natta CSTR", "OD 4.0 x 14 m | Wall 0.10 m", "10 atm | Linear 0.96", 29.5, 18.5, -3.0),
        _lbl_eq("U600_HDPE_ZN_LDPE_Autoclave", "R-408", "LDPE High-P Autoclave", "OD 2.2 m | Wall 0.36 m!", "2500 atm Free-Rad", 37.5, 18.5, -3.0),
        _lbl_int("U300_Sohio_Cumene_ColdShot", "COILS + 3-BED", "Copper Coils + H3PO4 Cold-Shot", -19.5, 10.5, -2.5),
        _lbl_int("U600_HDPE_ZN_LDPE_Autoclave", "0.36m FORGED WALL", "2500 atm LDPE Thick Wall + 3 Impellers", 37.5, 8.5, -2.5),
        _lbl_stm("U200_Cracker_TLE", "Ethylene Rack -> HDPE & LDPE", 0.0, 26.8, -11.0),
    ]

    return {
        "slug": "CT2_Plant04_Petrochemicals_Cracker_FT_Polymers",
        "title": "Plant 04 (1:1 m): Steam Cracker, Sohio ACN, Phenol/Styrene, Fischer-Tropsch & Polyolefins",
        "exam_part": "Part I (SR-C19, SR-C21, SR-C24..C25) & Part II (SB-C16..C20, SB-C22..C23)",
        "scale_meta": SCALE_META_DEFAULT,
        "shared_units": [("U100_Structural_PipeRack", u100), ("U700_Interconnecting_Piping", u700)],
        "sectioned_units": [
            ("U200_Cracker_TLE", u200),
            ("U300_Sohio_Cumene_ColdShot", u300),
            ("U400_Phenol_EB_Styrene", u400),
            ("U500_CokeOven_FischerTropsch", u500),
            ("U600_HDPE_ZN_LDPE_Autoclave", u600),
        ],
        "units_meta": [
            {"id": "U200_Cracker_TLE", "name": "F-401 Steam Cracker & E-401 TLE Quench Boiler", "pfd": "SR-PFD-14 / DWG-08", "conditions": "12 x 6.5 x 16 m firebox | 800-850 C | <0.5 s | Trace H2S", "halfcut_inside": "4 serpentine coils + vertical shell-and-tube TLE boiler", "keywords": "<0.5 s residence preserves olefins; TLE freezes secondary cracking; trace H2S stops coking"},
            {"id": "U300_Sohio_Cumene_ColdShot", "name": "R-401 Sohio ACN (OD 6.5 m) & R-402 Cumene", "pfd": "SB-PFD-09 / DWG-14", "conditions": "Mo-Bi-P 400-500 C | 3-Bed Cumene w/ C3H8 cold-shot", "halfcut_inside": "Sohio fluid bed + copper coils, H2SO4/water scrubber & 3-bed H3PO4 reactor", "keywords": "Water scrub neutralizes NH3 preventing base ACN polymerization; cold C3H8 stops hot spots"},
            {"id": "U400_Phenol_EB_Styrene", "name": "R-403/404 Phenol & T-402 EB/Styrene", "pfd": "SB-PFD-07 / SB-PFD-08", "conditions": "CuCl2 (240 C) -> SiO2 (350 C) | EB AlCl3 -> Styrene", "halfcut_inside": "Twin Raschig hydrochlorination vessels + EB/Styrene tray tower", "keywords": "Closed-loop HCl recycle; Chirodeep P48 C6H5Cl note; steam cuts p_EB & decokes Fe2O3/K2O"},
            {"id": "U500_CokeOven_FischerTropsch", "name": "F-402 Coke Oven & FT Arge / Synthol", "pfd": "SR-PFD-17 / SB-PFD-10 / DWG-16", "conditions": "Coke 1050 C | Arge LTFT 220-270 C | Synthol 330 C (26.5 m)", "halfcut_inside": "Coke charge chamber + Arge multi-tubular steam-cooled bed vs Synthol riser", "keywords": "Higher T raises CO conv but lowers alpha (more CH4); Higher P -> longer wax chains"},
            {"id": "U600_HDPE_ZN_LDPE_Autoclave", "name": "R-407 HDPE (10 atm) vs R-408 LDPE (2500 atm)", "pfd": "SB-PFD-11 / DWG-10", "conditions": "HDPE wall 0.10 m vs LDPE forged wall 0.36 m (2500 atm!)", "halfcut_inside": "Thick 0.36 m LDPE wall contrasting HDPE thin wall + multi-Rushton turbines", "keywords": "Norrish-Trommsdorff gel effect; linear HDPE (0.96) vs branched LDPE (0.92)"},
        ],
        "flow_paths": [
            {"name": "Cracker -> TLE -> Ethylene to HDPE & 2500 atm LDPE", "color": "#10b981", "pts": [[-38.0, 12.0, -3.0], [-27.5, 19.3, -3.0], [-27.5, 25.0, -11.0], [29.5, 25.0, -11.0], [29.5, 10.5, -3.0], [37.5, 10.5, -3.0]]},
            {"name": "TLE Propylene -> Sohio ACN + Cumene Cold-Shot", "color": "#38bdf8", "pts": [[-27.5, 19.3, -3.0], [-19.5, 21.8, -3.0], [-12.0, 23.5, -3.0], [-15.5, 18.5, 8.5]]},
            {"name": "Coke Oven Syngas -> Arge / Synthol FT", "color": "#f59e0b", "pts": [[11.0, 10.5, -3.0], [20.5, 12.0, -3.0], [16.0, 14.0, 8.5]]},
        ],
        "labels_3d": labels,
    }


# =============================================================================
# PLANT 05: BIO-REFINERY (SUGAR, ETHANOL, BIOMASS, SOAP/GLYCERINE & LEATHER) (1:1 M)
# =============================================================================
def plant05_spec() -> dict[str, Any]:
    def u100(ctx: CT2PlantContext):
        _build_common_u100(ctx)

    def u200(ctx: CT2PlantContext, half_cut: bool):
        # M-501 4-Roll Sugar Mill (12 x 5 x 6.5 m) -> E-501 Multi-Effect Evaporator (OD 3.2 x 14 m)
        mx, mz = -38.0, -3.0
        mill = ctx.build_box_unit(mx - 6.0, 0.0, mz - 2.5, mx + 6.0, 6.5, mz + 2.5, 0.25, "STRUCTURAL_SLATE_IS800", "M-501_SugarMill", half_cut=half_cut)
        for k in range(4):
            rx = mx - 3.9 + k * 2.6
            gap = 0.28 - k * 0.06
            ctx.cyl_z(rx, 2.5 - gap, 0.52, mz - 2.0, mz + 1.8, "GOLD_COATED_CONTACT", f"Bot_GroovedRoll_{k+1}")
            ctx.cyl_z(rx, 4.1 + gap, 0.52, mz - 2.0, mz + 1.8, "GOLD_COATED_CONTACT", f"Top_GroovedRoll_{k+1}")
        evap = ctx.build_tray_column(mx, 8.5, r_out=1.60, y_bot=1.8, y_top=14.0, n_trays=3, mat_shell="SS304_SATIN", tag="E-501_MEE_Evap", half_cut=half_cut)
        ctx.ortho_pipe(_ortho_path(mill["y_front"](3.2), evap["y_back"](6.5), mid_z=2.0), 0.22, "PRODUCT_GREEN", "Juice_To_Evap", from_tag="M-501_SugarMill", to_tag="E-501_MEE_Evap")

    def u300(ctx: CT2PlantContext, half_cut: bool):
        # R-501 Sterile SS316L Fermenter (OD 4.8 x 16 m + HEPA) & R-502 Biomass Pretreatment (OD 2.8 x 13 m)
        ferm = ctx.build_agitated_reactor(-23.5, -3.0, r_out=2.40, y_bot=2.5, y_top=15.0, mat_shell="SS316L_POLISHED", tag="R-501_Fermenter", half_cut=half_cut, n_impellers=2, mat_contents="RESIN_AMBER")
        ctx.cyl_y(-24.8, -4.0, 0.35, 16.5, 18.2, "PTFE_TEFLON_WHITE", "HEPA_02um_Filter")
        bio = ctx.build_tray_column(-15.5, -3.0, r_out=1.40, y_bot=2.0, y_top=12.5, n_trays=0, mat_shell="TITANIUM_GRADE2", tag="R-502_BiomassPretreat", half_cut=half_cut, liquid_pool=False)
        ctx.ortho_pipe(_ortho_path(bio["top"], ferm["y_east"](11.0), mid_y=14.0), 0.20, "RESIN_AMBER", "Hydrolyzate_To_Fermenter", from_tag="R-502_BiomassPretreat", to_tag="R-501_Fermenter")

    def u400(ctx: CT2PlantContext, half_cut: bool):
        # T-501 Beer Still (OD 3.0 x 24 m) -> T-502 Fusel Rectifier (OD 2.6 x 22 m) <-> V-501 Benzene Decanter (OD 2.8 x 8 m)
        bs = ctx.build_tray_column(-4.0, -3.0, r_out=1.50, y_bot=2.5, y_top=23.0, n_trays=7, mat_shell="SS304_SATIN", tag="T-501_BeerStill", half_cut=half_cut)
        rec = ctx.build_tray_column(3.5, -3.0, r_out=1.30, y_bot=2.5, y_top=21.0, n_trays=6, mat_shell="SS316L_POLISHED", tag="T-502_Rectifier", half_cut=half_cut)
        dec = ctx.build_horiz_vessel(-0.2, 4.5, 8.5, r_out=1.40, length=8.0, mat_shell="SS316L_POLISHED", tag="V-501_BenzeneDecanter", half_cut=half_cut, dual_liquid=True)
        ctx.box(1.2, 3.3, 7.2, 1.5, 5.2, 8.7, "GOLD_COATED_CONTACT", "Decanter_Phase_Weir")
        ctx.ortho_pipe(_ortho_path(bs["top"], rec["y_west"](15.0), mid_y=24.8), 0.22, "PRODUCT_GREEN", "BeerStill_To_Rectifier", from_tag="T-501_BeerStill", to_tag="T-502_Rectifier")
        ctx.ortho_pipe(_ortho_path(rec["top"], dec["top"], mid_y=22.5, mid_z=8.3), 0.18, "PIPING_N2_AMBER", "Azeo_To_Decanter", from_tag="T-502_Rectifier", to_tag="V-501_BenzeneDecanter")
        ctx.ortho_pipe(_ortho_path(dec["west"], rec["y_front"](17.5), mid_y=17.5, mid_z=2.5), 0.16, "PIPING_DI_CYAN", "Benzene_Reflux", from_tag="V-501_BenzeneDecanter", to_tag="T-502_Rectifier")

    def u500(ctx: CT2PlantContext, half_cut: bool):
        # T-503 Colgate Fat Hydrolyzer (slender OD 1.8 x 25 m, 45 atm) -> V-502 FA Flash + Cation/Anion Resins
        hy = ctx.build_tray_column(14.5, -3.0, r_out=0.90, y_bot=2.0, y_top=24.5, n_trays=4, mat_shell="SS316L_POLISHED", tag="T-503_ColgateHydrolyzer", half_cut=half_cut)
        fl = ctx.build_tray_column(21.0, -3.0, r_out=1.20, y_bot=4.5, y_top=14.5, n_trays=0, mat_shell="SS304_SATIN", tag="V-502_FA_FlashTank", half_cut=half_cut, liquid_pool=True)
        cat = ctx.build_tray_column(14.5, 8.5, r_out=0.90, y_bot=1.5, y_top=8.0, n_trays=0, mat_shell="RESIN_AMBER", tag="C-501_CationResin", half_cut=half_cut, liquid_pool=False)
        an = ctx.build_tray_column(21.0, 8.5, r_out=0.90, y_bot=1.5, y_top=8.0, n_trays=0, mat_shell="PRODUCT_GREEN", tag="C-502_AnionResin", half_cut=half_cut, liquid_pool=False)
        ctx.ortho_pipe(_ortho_path(hy["top"], fl["y_west"](12.0), mid_y=26.0), 0.18, "PIPING_H2_ROSE", "OvhdFA_To_FlashTank", from_tag="T-503_ColgateHydrolyzer", to_tag="V-502_FA_FlashTank")
        ctx.ortho_pipe(_ortho_path(fl["top"], (25.0, 16.5, -3.0)), 0.18, "PIPING_N2_AMBER", "BL_OUT_FattyAcids", from_tag="V-502_FA_FlashTank", to_tag="BL_OUT")
        ctx.ortho_pipe(_ortho_path(hy["bot"], cat["y_back"](6.0), mid_z=2.5), 0.16, "BRINE_WATER_BLUE", "SweetWater_To_Cation", from_tag="T-503_ColgateHydrolyzer", to_tag="C-501_CationResin")
        ctx.ortho_pipe([cat["y_east"](5.0), an["y_west"](5.0)], 0.16, "BRINE_WATER_BLUE", "Cation_To_Anion", from_tag="C-501_CationResin", to_tag="C-502_AnionResin")
        ctx.ortho_pipe([an["y_east"](5.0), (26.0, 5.0, 8.5)], 0.16, "PRODUCT_GREEN", "BL_OUT_PureGlycerine", from_tag="C-502_AnionResin", to_tag="BL_OUT")

    def u600(ctx: CT2PlantContext, half_cut: bool):
        # D-501 Leather Rotating Tanning Drum (OD 3.8 x 4.2 m)
        drm = ctx.build_horiz_vessel(32.5, 4.2, -3.0, r_out=1.90, length=4.2, mat_shell="REFRACTORY_BRICK", tag="D-501_TanningDrum", half_cut=half_cut, dual_liquid=True)
        for px in (-1.2, 0.0, 1.2):
            ctx.cyl_y(32.5 + px, -3.8, 0.16, 3.0, 5.4, "GOLD_COATED_CONTACT", f"Tanning_Peg_{px:+.1f}")
        ctx.ortho_pipe(_ortho_path((28.0, 6.8, -3.0), drm["top"], mid_y=6.8), 0.16, "PIPING_DI_CYAN", "ChromeTannin_In", from_tag="BL_IN", to_tag="D-501_TanningDrum")
        ctx.ortho_pipe(_ortho_path(drm["east"], (40.5, 4.2, -3.0)), 0.16, "BRINE_WATER_BLUE", "BL_OUT_SpentLiquor", from_tag="D-501_TanningDrum", to_tag="BL_OUT")

    def u700(ctx: CT2PlantContext):
        ctx.ortho_pipe([(-47.0, 3.5, -3.0), (-44.0, 3.5, -3.0)], 0.24, "PRODUCT_GREEN", "Cane_Feed_In", from_tag="BL_IN", to_tag="M-501_SugarMill")
        ctx.ortho_pipe(_ortho_path((-38.0, 15.6, 8.5), (-25.9, 10.5, -3.0), mid_y=17.2, mid_z=2.0), 0.22, "RESIN_AMBER", "Molasses_To_Fermenter", from_tag="E-501_MEE_Evap", to_tag="R-501_Fermenter")
        ctx.ortho_pipe(_ortho_path((-23.5, 16.5, -3.0), (-4.0, 14.0, -3.0), mid_y=19.0), 0.22, "PRODUCT_GREEN", "Beer_To_BeerStill", from_tag="R-501_Fermenter", to_tag="T-501_BeerStill")
        ctx.ortho_pipe([(11.5, 10.0, -3.0), (13.6, 10.0, -3.0)], 0.18, "RESIN_AMBER", "TallOil_Feed_In", from_tag="BL_IN", to_tag="T-503_ColgateHydrolyzer")

    labels = [
        _lbl_eq("U100_Structural_PipeRack", "1:1 REF", "Operator 1.75m + 10m Rod", "True 1:1 Meter Scale", "Reference", -47.2, 10.5, 14.5),
        _lbl_eq("U200_SugarMill_4Roll_Evap", "M-501", "4-Roll Sugarcane Mill", "12 x 5 x 6.5 m", "Decreasing Nip Gap", -38.0, 8.2, -3.0),
        _lbl_eq("U200_SugarMill_4Roll_Evap", "E-501", "Multi-Effect Evaporator", "OD 3.2 x 14 m", "57 C Vacuum MEE", -38.0, 16.0, 8.5),
        _lbl_eq("U300_Fermenter_Biomass", "R-501", "Sterile SS316L Fermenter", "OD 4.8 x 16 m + HEPA", "30-32 C | pH 4.5", -23.5, 20.5, -3.0),
        _lbl_eq("U300_Fermenter_Biomass", "R-502", "Biomass Pretreatment", "OD 2.8 x 13 m", "Steam Exp 160-260 C", -15.5, 14.5, -3.0),
        _lbl_eq("U400_Ethanol_BeerStill_Decanter", "T-501 / T-502", "Beer Still & Fusel Rectifier", "OD 3.0x24m & OD 2.6x22m", "95.6% Azeotrope", -0.2, 25.5, -3.0),
        _lbl_eq("U400_Ethanol_BeerStill_Decanter", "V-501", "Ternary Benzene Decanter", "OD 2.8 x 8.0 m", "64.9 C Benzene Split", -0.2, 7.2, 8.5),
        _lbl_eq("U500_SoapFlash_GlycerineResins", "T-503", "Colgate Fat Hydrolyzer", "OD 1.8 x 25 m (Slender)", "250 C | 45 atm ZnO", 14.5, 26.5, -3.0),
        _lbl_eq("U500_SoapFlash_GlycerineResins", "V-502", "Overhead FA Flash Tank", "OD 2.4 x 10 m", "Removes H2O/Air", 21.0, 16.5, -3.0),
        _lbl_eq("U500_SoapFlash_GlycerineResins", "C-501 / C-502", "Cation & Anion Resins", "OD 1.8 x 7.5 m", "Stops MEE Fouling", 17.8, 9.5, 8.5),
        _lbl_eq("U600_Leather_Tanning_Drum", "D-501", "Rotating Tanning Drum", "OD 3.8 x 4.2 m", "Ca(OH)2 -> Cr2(SO4)3", 32.5, 8.2, -3.0),
        _lbl_int("U200_SugarMill_4Roll_Evap", "4 GROOVED ROLLS", "Narrowing Nip Gap Across 4 Stands", -38.0, 3.8, -2.5),
        _lbl_int("U400_Ethanol_BeerStill_Decanter", "WEIR SPLIT", "Benzene / H2O-EtOH Interface", -0.2, 4.5, 8.5),
        _lbl_int("U600_Leather_Tanning_Drum", "PEGS + LIQUOR", "Rotating Drum Internal Agitation Pegs", 32.5, 4.2, -2.5),
    ]

    return {
        "slug": "CT2_Plant05_BioRefinery_Sugar_Ethanol_Oleo_Leather",
        "title": "Plant 05 (1:1 m): Sugar Mill, Fermenters, Ethanol Decanter, Soap/Glycerine & Leather",
        "exam_part": "Part I (SR-C10..C12, SR-C22..C23) & Part II (SB-C21)",
        "scale_meta": SCALE_META_DEFAULT,
        "shared_units": [("U100_Structural_PipeRack", u100), ("U700_Interconnecting_Piping", u700)],
        "sectioned_units": [
            ("U200_SugarMill_4Roll_Evap", u200),
            ("U300_Fermenter_Biomass", u300),
            ("U400_Ethanol_BeerStill_Decanter", u400),
            ("U500_SoapFlash_GlycerineResins", u500),
            ("U600_Leather_Tanning_Drum", u600),
        ],
        "units_meta": [
            {"id": "U200_SugarMill_4Roll_Evap", "name": "M-501 4-Roll Mill & E-501 Evaporator", "pfd": "SB-PFD-12 Panel A / DWG-15", "conditions": "Decreasing nip gap (4 stands) + imbibition | MEE 57 C", "halfcut_inside": "Exposed 4 grooved crushing roll pairs + evaporator trays", "keywords": "Decreasing nip gap maintains hydraulic juice velocity gradient maximizing sucrose extraction"},
            {"id": "U300_Fermenter_Biomass", "name": "R-501 Sterile SS316L Fermenter & R-502 Biomass", "pfd": "SR-PFD-18 / SR-PFD-20 / DWG-09", "conditions": "OD 4.8 x 16 m | 30-32 C, pH 4.5, 0.2 um HEPA | Steam Exp 160-260 C", "halfcut_inside": "Jacketed SS316L fermenter w/ 2 Rushton turbines & biomass pretreatment digester", "keywords": "SS316L beats Cu enzyme poisoning; physical/chemical/physicochemical/biological pretreatments"},
            {"id": "U400_Ethanol_BeerStill_Decanter", "name": "T-501 Beer Still, T-502 & V-501 Decanter", "pfd": "SB-PFD-12 Panel B / SR-PFD-20 / DWG-15", "conditions": "Breaks 95.6% EtOH-H2O azeotrope | 64.9 C ternary overhead", "halfcut_inside": "Beer Still (Slops bottoms), Fusel Rectifier & Decanter phase separation weir", "keywords": "Invertase/Zymase reactions; amino-acid fusel oil co-product; Decanter splits benzene layer"},
            {"id": "U500_SoapFlash_GlycerineResins", "name": "T-503 Colgate (OD 1.8x25m), FA Flash & Resins", "pfd": "SR-PFD-19 / DWG-09", "conditions": "250 C, 45 atm ZnO hydrolyzer -> FA Flash -> Cation/Anion Resins", "halfcut_inside": "Fat splitter -> Overhead FA Flash Tank + sequential Cation (H+)/Anion (OH-) beds", "keywords": "Overhead FA flash removes H2O/air preventing thermal darkening; resins stop MEE salt fouling"},
            {"id": "U600_Leather_Tanning_Drum", "name": "D-501 Rotating Chrome/Veg Tanning Drum", "pfd": "SR-PFD-20 Panel B (Fig 25.6)", "conditions": "OD 3.8 x 4.2 m | Ca(OH)2 -> NH4Cl bate -> Cr2(SO4)3 or Bark", "halfcut_inside": "Exposed rotating tanning drum internals showing internal pegs & liquor bath", "keywords": "Beamhouse -> Pickling -> Veg (sole) / Chrome Cr2(SO4)3 (soft upper) -> Finishing; Corfam"},
        ],
        "flow_paths": [
            {"name": "Cane Mill -> Fermenter -> Beer Still -> Decanter", "color": "#10b981", "pts": [[-38.0, 3.5, -3.0], [-38.0, 15.6, 8.5], [-23.5, 16.5, -3.0], [-4.0, 14.0, -3.0], [-4.0, 24.8, -3.0], [3.5, 22.5, -3.0], [-0.2, 5.7, 8.5]]},
            {"name": "Colgate 45 atm -> FA Flash & Sweet-Water Resins", "color": "#f43f5e", "pts": [[14.5, 26.0, -3.0], [21.0, 14.5, -3.0], [14.5, 8.0, 8.5], [21.0, 8.0, 8.5]]},
        ],
        "labels_3d": labels,
    }


PLANT_REGISTRY: dict[int, Any] = {
    1: plant01_spec,
    2: plant02_spec,
    3: plant03_spec,
    4: plant04_spec,
    5: plant05_spec,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build 5 True 1:1 Complete + Half-Cut CT-II Plants in SolidWorks 2025")
    parser.add_argument("--plant", type=int, choices=[1, 2, 3, 4, 5], help="Build specific plant number (1..5)")
    parser.add_argument("--plants", nargs="+", type=int, choices=[1, 2, 3, 4, 5], help="Build multiple specific plants")
    parser.add_argument("--all", action="store_true", help="Build all 5 plants")
    parser.add_argument("--force", action="store_true", help="Force rebuild cached parts")
    parser.add_argument("--check-connectivity", action="store_true", help="Run pure-Python 3D pipe connectivity audit (no SolidWorks)")
    parser.add_argument("--sync-labels", action="store_true", help="Sync updated labels_3d, flow_paths & connectivity metadata to existing manifests without SolidWorks")
    parser.add_argument(
        "--repack-plant",
        type=int,
        choices=[1, 2, 3, 4, 5],
        help="Re-tessellate existing STEP files to lightweight PBR GLB/OBJ/STL without SolidWorks",
    )
    args = parser.parse_args()

    targets = args.plants if args.plants else ([1, 2, 3, 4, 5] if (args.all or args.plant is None) else [args.plant])

    if args.check_connectivity:
        all_ok = True
        for pnum in targets:
            spec = PLANT_REGISTRY[pnum]()
            res = audit_plant_connectivity(spec)
            status = "PASS" if res["passed"] else "FAIL"
            print(
                f"[{status}] Plant {pnum} ({res['slug']}): "
                f"{res['connected_equipment_count']}/{res['equipment_count']} equipment piped | "
                f"{res['pipe_count']} ortho pipes | {len(res['errors'])} errors"
            )
            for err in res["errors"]:
                print(f"   ERR: {err}")
            if not res["passed"]:
                all_ok = False
        return 0 if all_ok else 1

    if args.sync_labels:
        audit_path = PLANTS_ROOT / "ct2_all_plants_cad_audit.json"
        audit_data = json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.exists() else {}
        for pnum in targets:
            spec = PLANT_REGISTRY[pnum]()
            slug = spec["slug"]
            mpath = PLANTS_ROOT / slug / "plant_manifest.json"
            if not mpath.exists():
                raise FileNotFoundError(f"Missing manifest: {mpath}")
            man = json.loads(mpath.read_text(encoding="utf-8"))
            conn = audit_plant_connectivity(spec)
            man["title"] = spec["title"]
            man["scale_meta"] = spec["scale_meta"]
            man["units_meta"] = spec["units_meta"]
            man["flow_paths"] = spec["flow_paths"]
            man["labels_3d"] = spec["labels_3d"]
            man["connectivity_audit"] = conn
            mpath.write_text(json.dumps(man, indent=2), encoding="utf-8")
            audit_data[slug] = man
            print(f"[SYNC] Plant {pnum} ({slug}): {len(spec['labels_3d'])} labels | {conn['connected_equipment_count']}/{conn['equipment_count']} piped")
        audit_path.write_text(json.dumps(audit_data, indent=2), encoding="utf-8")
        return 0

    PLANTS_ROOT.mkdir(parents=True, exist_ok=True)
    manifests: dict[str, Any] = {}
    audit_path = PLANTS_ROOT / "ct2_all_plants_cad_audit.json"
    if audit_path.exists():
        try:
            manifests = json.loads(audit_path.read_text(encoding="utf-8"))
        except Exception:
            manifests = {}

    if args.repack_plant is not None:
        spec = PLANT_REGISTRY[args.repack_plant]()
        pdir = PLANTS_ROOT / spec["slug"]
        print(f"=== REPACKING PLANT {args.repack_plant} FROM STEP (NO SOLIDWORKS): {spec['slug']} ===")
        man = repack_plant_meshes_from_step(spec, pdir, tol_linear=15.0, tol_angular=0.35)
        manifests[spec["slug"]] = man
        audit_path.write_text(json.dumps(manifests, indent=2), encoding="utf-8")
        print(f"REPACK COMPLETE -> Audit saved to {audit_path}")
        return 0

    sw = connect_solidworks_headless()
    print(f"Connected to SolidWorks 2025 (targets: {targets}, force={args.force})")

    for pnum in targets:
        spec = PLANT_REGISTRY[pnum]()
        pdir = PLANTS_ROOT / spec["slug"]
        print(f"\n=== BUILDING PLANT {pnum}: {spec['slug']} ===")
        man = export_plant_assembly(sw, spec, pdir, force=args.force)
        manifests[spec["slug"]] = man

    try:
        sw.ExitApp()
    except Exception:
        pass

    audit_path.write_text(json.dumps(manifests, indent=2), encoding="utf-8")
    print(f"\nALL REQUESTED PLANTS BUILT CLEANLY -> Audit saved to {audit_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
