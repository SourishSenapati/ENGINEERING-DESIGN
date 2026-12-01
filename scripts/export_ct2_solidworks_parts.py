r"""CT-II SolidWorks 2025 Headless B-Rep Exporter (16 ASME B-Rep Assemblies: CT2_01..16).

Uses live Dassault Systemes SOLIDWORKS 2025 via COM (SldWorks.Application) and
SWModelContext ASME primitives (asme_2to1_head_y, asme_hemispherical_head_x,
flange_y, flange_x, ibeam_x, cyl_y, box) to export authentic .SLDPRT and .STEP
CAD files into d:\CompeteEnginner\models_3d\solidworks_ct2\.
"""

from __future__ import annotations

import ctypes
import json
import sys
from pathlib import Path
from typing import Any

SCRIPTS_CAD = Path(r"d:\CompeteEnginner\PEM_Green_Hydrogen_Digital_Twin\cad_and_geometry")
GLB_DIR = Path(r"d:\CompeteEnginner\models_3d")
SW_OUT_DIR = GLB_DIR / "solidworks_ct2"
AUDIT_PATH = Path(r"d:\CompeteEnginner\examination\ct2_master_2026\ct2_cad_audit.json")


def build_specs():
    """Return 10 rich ASME B-Rep SolidWorks build functions."""
    def b01(ctx):
        ctx.cyl_x(0.65, 0.0, 0.55, -1.6, 1.6, "SS316L_POLISHED", "Desalter_Shell", r_in=0.51)
        ctx.asme_hemispherical_head_x(0.65, 0.0, -1.6, 0.55, head_dir=-1, mat="SS316L_POLISHED", subtag="Left_Hemi_Head")
        ctx.asme_hemispherical_head_x(0.65, 0.0, 1.6, 0.55, head_dir=1, mat="SS316L_POLISHED", subtag="Right_Hemi_Head")
        ctx.flange_x(0.65, 0.0, -1.6, 0.50, 0.62, n_bolts=8, mat="FLANGE_FORGED_SS", subtag="Left_End_Flange")
        ctx.flange_x(0.65, 0.0, 1.6, 0.50, 0.62, n_bolts=8, mat="FLANGE_FORGED_SS", subtag="Right_End_Flange")
        ctx.ibeam_z(-1.1, 0.14, -0.50, 0.50, mat="STRUCTURAL_SLATE_IS800", subtag="Saddle_West")
        ctx.ibeam_z(1.1, 0.14, -0.50, 0.50, mat="STRUCTURAL_SLATE_IS800", subtag="Saddle_East")
        ctx.box(-1.2, 0.72, -0.35, 1.2, 0.76, 0.35, "GOLD_COATED_CONTACT", "Upper_HV_Electrode_Grid")
        ctx.box(-1.2, 0.52, -0.35, 1.2, 0.56, 0.35, "TITANIUM_GRADE2", "Lower_Ground_Electrode_Grid")

    def b02(ctx):
        ctx.box(-1.6, 0.0, -0.9, 1.6, 2.2, 0.9, "STRUCTURAL_SLATE_IS800", "Box_Furnace_Refractory_Casing")
        ctx.box(-0.15, 0.0, -0.82, 0.15, 1.15, 0.82, "CERAMIC_BUSHING_BROWN", "Refractory_Bridge_Wall")
        for i in range(6):
            z = -0.60 + i * 0.24
            ctx.cyl_x(1.75, z, 0.0525, -1.4, -0.1, "SS304_SATIN", f"Radiant_Roof_Tube_{i+1}", r_in=0.042)
        for rz in [0.95, 1.25, 1.55]:
            for cx in [0.45, 0.85, 1.25]:
                ctx.cyl_z(cx, rz, 0.044, -0.70, 0.70, "TITANIUM_GRADE2", f"Conv_Tube_{cx:.2f}_{rz:.2f}")
        ctx.cyl_y(0.95, 0.0, 0.32, 2.20, 3.10, "STRUCTURAL_SLATE_IS800", "Flue_Gas_Stack", r_in=0.27)

    def b03(ctx):
        ctx.cyl_y(0.0, 0.0, 0.55, 0.30, 3.60, "SS316L_POLISHED", "CDU_Column_Shell", r_in=0.51)
        ctx.asme_2to1_head_y(0.0, 0.0, 3.60, 0.55, head_dir=1, mat="SS316L_POLISHED", subtag="Top_ASME_Head")
        ctx.asme_2to1_head_y(0.0, 0.0, 0.30, 0.55, head_dir=-1, mat="SS316L_POLISHED", subtag="Bottom_ASME_Head")
        ctx.flange_y(0.0, 0.0, 0.0, 0.55, 0.66, neck_dir=1, n_bolts=12, mat="FLANGE_FORGED_SS", subtag="Skirt_Base_Ring")
        for idx, y in enumerate([0.7, 1.2, 1.7, 2.2, 2.7, 3.2]):
            ctx.cyl_y(0.0, 0.0, 0.50, y, y + 0.03, "TITANIUM_GRADE2", f"Draw_Tray_{idx+1}")
        ctx.cyl_y(1.05, 0.0, 0.20, 1.1, 2.1, "SS304_SATIN", "Kerosene_Side_Stripper", r_in=0.175)

    def b04(ctx):
        ctx.cyl_y(0.0, 0.0, 0.78, 0.35, 2.50, "SS316L_POLISHED", "VDU_Large_Diam_Shell", r_in=0.74)
        ctx.asme_2to1_head_y(0.0, 0.0, 2.50, 0.78, head_dir=1, mat="SS316L_POLISHED", subtag="VDU_Top_Head")
        ctx.asme_2to1_head_y(0.0, 0.0, 0.35, 0.78, head_dir=-1, mat="SS316L_POLISHED", subtag="VDU_Bot_Head")
        ctx.cyl_y(0.0, 0.0, 0.72, 0.85, 1.35, "GOLD_COATED_CONTACT", "Structured_Packing_Bed_1")
        ctx.cyl_y(0.0, 0.0, 0.72, 1.55, 2.05, "GOLD_COATED_CONTACT", "Structured_Packing_Bed_2")
        ctx.cyl_x(2.85, 0.0, 0.14, 0.30, 1.55, "PIPING_N2_AMBER", "Steam_Ejector_Diffuser", r_in=0.10)
        ctx.flange_x(2.85, 0.0, 1.55, 0.14, 0.22, n_bolts=6, mat="FLANGE_FORGED_SS", subtag="Ejector_Flange")

    def b05(ctx):
        ctx.cyl_y(-0.85, 0.0, 0.16, 0.0, 2.8, "SS304_SATIN", "FCC_Riser_Reactor", r_in=0.13)
        ctx.cyl_y(-0.85, 0.0, 0.45, 2.4, 3.5, "SS316L_POLISHED", "FCC_Disengager_Cyclone_Drum", r_in=0.41)
        ctx.asme_2to1_head_y(-0.85, 0.0, 3.5, 0.45, head_dir=1, mat="SS316L_POLISHED", subtag="Disengager_Head")
        ctx.cyl_y(0.85, 0.0, 0.62, 0.3, 2.8, "RESIN_AMBER", "FCC_Regenerator_Shell", r_in=0.58)
        ctx.asme_2to1_head_y(0.85, 0.0, 2.8, 0.62, head_dir=1, mat="RESIN_AMBER", subtag="Regen_Top_Head")

    def b06(ctx):
        ctx.cyl_y(-0.75, 0.0, 0.45, 0.3, 3.2, "SS316L_POLISHED", "Coke_Drum_A", r_in=0.41)
        ctx.asme_2to1_head_y(-0.75, 0.0, 3.2, 0.45, head_dir=1, mat="SS316L_POLISHED", subtag="DrumA_Top_Head")
        ctx.cyl_y(0.75, 0.0, 0.45, 0.3, 3.2, "STRUCTURAL_SLATE_IS800", "Coke_Drum_B", r_in=0.41)
        ctx.asme_2to1_head_y(0.75, 0.0, 3.2, 0.45, head_dir=1, mat="STRUCTURAL_SLATE_IS800", subtag="DrumB_Top_Head")
        ctx.cyl_y(0.0, 0.90, 0.32, 0.4, 2.2, "RESIN_AMBER", "Visbreaker_Soaker_Drum", r_in=0.29)

    def b07(ctx):
        for i in range(4):
            cx = -1.2 + i * 0.8
            ctx.cyl_y(cx, 0.0, 0.26, 0.3, 2.1, "TITANIUM_GRADE2", f"Reformer_Reactor_R{i+1}", r_in=0.23)
            ctx.asme_2to1_head_y(cx, 0.0, 2.1, 0.26, head_dir=1, mat="TITANIUM_GRADE2", subtag=f"R{i+1}_Head")
            ctx.cyl_y(cx, 0.0, 0.20, 0.6, 1.8, "GOLD_COATED_CONTACT", f"Pt_Al2O3_Bed_{i+1}")

    def b08(ctx):
        ctx.box(-1.3, 0.0, -0.7, 1.3, 2.5, 0.7, "STRUCTURAL_SLATE_IS800", "Cracker_Radiant_Firebox")
        for i in range(4):
            x = -0.75 + i * 0.50
            ctx.cyl_y(x, 0.0, 0.055, 0.3, 2.3, "PIPING_H2_ROSE", f"Serpentine_Coil_{i+1}", r_in=0.042)
        ctx.cyl_y(1.8, 0.0, 0.24, 1.2, 2.6, "SS316L_POLISHED", "Transfer_Line_Exchanger_TLE", r_in=0.21)
        ctx.flange_y(1.8, 0.0, 2.6, 0.20, 0.30, neck_dir=1, n_bolts=8, mat="FLANGE_FORGED_SS", subtag="TLE_Top_Flange")

    def b09(ctx):
        ctx.cyl_y(-0.8, 0.0, 0.52, 0.25, 2.4, "SS316L_POLISHED", "SS316L_Sterile_Fermenter", r_in=0.49)
        ctx.asme_2to1_head_y(-0.8, 0.0, 2.4, 0.52, head_dir=1, mat="SS316L_POLISHED", subtag="Ferm_Head")
        ctx.cyl_y(-0.8, 0.0, 0.04, 0.3, 2.7, "GOLD_COATED_CONTACT", "Impeller_Shaft")
        ctx.cyl_y(-0.8, 0.0, 0.28, 0.90, 0.96, "GOLD_COATED_CONTACT", "Rushton_Turbine_1")
        ctx.cyl_y(-0.8, 0.0, 0.28, 1.55, 1.61, "GOLD_COATED_CONTACT", "Rushton_Turbine_2")
        ctx.cyl_y(0.9, 0.0, 0.36, 0.25, 2.8, "SS304_SATIN", "Soap_Colgate_Hydrolyzer", r_in=0.33)
        ctx.asme_2to1_head_y(0.9, 0.0, 2.8, 0.36, head_dir=1, mat="SS304_SATIN", subtag="Soap_Head")

    def b10(ctx):
        ctx.box(-1.5, 0.0, -0.65, 1.5, 1.9, 0.65, "CERAMIC_BUSHING_BROWN", "Silica_Brick_Coke_Oven_Chamber")
        ctx.cyl_x(2.15, 0.0, 0.18, -1.5, 1.5, "STRUCTURAL_SLATE_IS800", "Foul_Main_Gas_Header", r_in=0.15)
        ctx.cyl_y(2.3, 0.0, 0.42, 0.25, 2.1, "SS316L_POLISHED", "High_Pressure_Autoclave_LDPE", r_in=0.34)
        ctx.asme_2to1_head_y(2.3, 0.0, 2.1, 0.42, head_dir=1, mat="SS316L_POLISHED", subtag="LDPE_Head")
        ctx.flange_y(2.3, 0.0, 2.1, 0.34, 0.52, neck_dir=1, n_bolts=10, mat="FLANGE_FORGED_SS", subtag="LDPE_HighP_Flange")

    def b11(ctx):
        # Merox 1-5: Extractor (1) + Oxidizer (2) + Horizontal Settler (4) + Disulfide Separator (5)
        ctx.cyl_y(-1.10, 0.0, 0.32, 0.25, 2.10, "SS316L_POLISHED", "Unit1_Merox_Extractor", r_in=0.28)
        ctx.asme_2to1_head_y(-1.10, 0.0, 2.10, 0.32, head_dir=1, mat="SS316L_POLISHED", subtag="Ext_Head")
        ctx.cyl_y(-0.15, 0.0, 0.35, 0.25, 2.20, "RESIN_AMBER", "Unit2_Oxidizer_Tower", r_in=0.31)
        ctx.asme_2to1_head_y(-0.15, 0.0, 2.20, 0.35, head_dir=1, mat="RESIN_AMBER", subtag="Ox_Head")
        ctx.cyl_x(1.65, 0.0, 0.28, 0.50, 1.85, "SS304_SATIN", "Unit4_Horizontal_Settler", r_in=0.25)
        ctx.asme_hemispherical_head_x(1.65, 0.0, 0.50, 0.28, head_dir=-1, mat="SS304_SATIN", subtag="Settler_L")
        ctx.asme_hemispherical_head_x(1.65, 0.0, 1.85, 0.28, head_dir=1, mat="SS304_SATIN", subtag="Settler_R")
        ctx.cyl_y(1.18, 0.0, 0.26, 0.25, 1.15, "TITANIUM_GRADE2", "Unit5_Disulfide_Separator", r_in=0.23)

    def b12(ctx):
        # Catalytic Desulfurization: Preheater + Twin Swing R1/R2 Bauxite Beds + HP Separator
        ctx.box(-1.60, 0.20, -0.55, -0.90, 1.65, 0.55, "STRUCTURAL_SLATE_IS800", "Gasoline_Preheater_Box")
        ctx.cyl_y(-0.35, 0.0, 0.30, 0.25, 1.95, "RESIN_AMBER", "R1_Bauxite_Active_Reactor", r_in=0.26)
        ctx.asme_2to1_head_y(-0.35, 0.0, 1.95, 0.30, head_dir=1, mat="RESIN_AMBER", subtag="R1_Head")
        ctx.cyl_y(0.42, 0.0, 0.30, 0.25, 1.95, "STRUCTURAL_SLATE_IS800", "R2_Swing_Regen_Reactor", r_in=0.26)
        ctx.asme_2to1_head_y(0.42, 0.0, 1.95, 0.30, head_dir=1, mat="STRUCTURAL_SLATE_IS800", subtag="R2_Head")
        ctx.cyl_y(1.25, 0.0, 0.28, 0.35, 1.65, "SS316L_POLISHED", "H2_Recycle_Separator", r_in=0.24)
        ctx.flange_y(1.25, 0.0, 1.65, 0.24, 0.35, neck_dir=1, n_bolts=8, mat="FLANGE_FORGED_SS", subtag="Sep_Flange")

    def b13(ctx):
        # CO Shift (HTS FeO + LTS Cu/ZnO) & 3-Stage Claus SRU
        ctx.cyl_y(-1.20, 0.55, 0.28, 0.25, 1.95, "RESIN_AMBER", "HTS_FeO_Converter", r_in=0.24)
        ctx.cyl_y(-0.45, 0.55, 0.28, 0.25, 1.85, "TITANIUM_GRADE2", "LTS_CuZnO_Converter", r_in=0.24)
        ctx.box(-1.50, 0.20, -0.85, -0.55, 1.15, -0.25, "CERAMIC_BUSHING_BROWN", "Claus_Thermal_Furnace_1200C")
        for idx, cx in enumerate([0.05, 0.68, 1.30]):
            ctx.cyl_y(cx, -0.45, 0.24, 0.25, 1.55, "SS304_SATIN", f"Claus_Al2O3_Bed_{idx+1}", r_in=0.21)
            ctx.asme_2to1_head_y(cx, -0.45, 1.55, 0.24, head_dir=1, mat="SS304_SATIN", subtag=f"Claus_Head_{idx+1}")

    def b14(ctx):
        # Sohio Fluid-Bed (Mo-Bi-P + Cooling Coils) & Multi-Bed Cumene Cold-Shot (H3PO4)
        ctx.cyl_y(-0.85, 0.0, 0.54, 0.25, 2.35, "SS316L_POLISHED", "Sohio_FluidBed_Reactor", r_in=0.49)
        ctx.asme_2to1_head_y(-0.85, 0.0, 2.35, 0.54, head_dir=1, mat="SS316L_POLISHED", subtag="Sohio_Head")
        for cx_off in [-0.20, 0.20]:
            ctx.cyl_y(-0.85 + cx_off, 0.12, 0.04, 0.45, 1.85, "GOLD_COATED_CONTACT", f"Sohio_Cooling_Coil_{cx_off:+.2f}")
        ctx.cyl_y(0.85, 0.0, 0.40, 0.25, 2.45, "RESIN_AMBER", "Cumene_ColdShot_Reactor", r_in=0.35)
        ctx.asme_2to1_head_y(0.85, 0.0, 2.45, 0.40, head_dir=1, mat="RESIN_AMBER", subtag="Cumene_Head")
        for by in [0.55, 1.15, 1.75]:
            ctx.cyl_y(0.85, 0.0, 0.34, by, by + 0.38, "TITANIUM_GRADE2", f"H3PO4_Bed_{by:.2f}")

    def b15(ctx):
        # Sugarcane 4-Roll Decreasing-Gap Mill + Molasses Ethanol Ternary Decanter
        ctx.box(-1.55, 0.0, -0.45, 0.15, 1.35, 0.45, "STRUCTURAL_SLATE_IS800", "Sugarcane_4Roll_Mill_Frame")
        for k in range(4):
            rx = -1.30 + k * 0.40
            gap = 0.08 - k * 0.015
            ctx.cyl_z(rx, 0.55 - gap, 0.12, -0.40, 0.40, "GOLD_COATED_CONTACT", f"Bottom_Grooved_Roll_{k+1}")
            ctx.cyl_z(rx, 0.85 + gap, 0.12, -0.40, 0.40, "GOLD_COATED_CONTACT", f"Top_Grooved_Roll_{k+1}")
        ctx.cyl_x(0.85, 0.0, 0.36, 0.45, 1.75, "SS316L_POLISHED", "Ternary_Benzene_Decanter", r_in=0.32)
        ctx.asme_hemispherical_head_x(0.85, 0.0, 0.45, 0.36, head_dir=-1, mat="SS316L_POLISHED", subtag="Dec_L")
        ctx.asme_hemispherical_head_x(0.85, 0.0, 1.75, 0.36, head_dir=1, mat="SS316L_POLISHED", subtag="Dec_R")

    def b16(ctx):
        # Fischer-Tropsch: Arge Multi-Tubular Fixed-Bed (LTFT) & Synthol CFB Riser (HTFT)
        ctx.cyl_y(-0.85, 0.0, 0.46, 0.25, 2.40, "SS316L_POLISHED", "Arge_LTFT_Shell", r_in=0.42)
        ctx.asme_2to1_head_y(-0.85, 0.0, 2.40, 0.46, head_dir=1, mat="SS316L_POLISHED", subtag="Arge_Head")
        for tx in [-0.20, 0.0, 0.20]:
            ctx.cyl_y(-0.85 + tx, 0.0, 0.045, 0.45, 2.15, "GOLD_COATED_CONTACT", f"Arge_CoFe_Tube_{tx:+.2f}")
        ctx.cyl_y(0.55, 0.0, 0.18, 0.25, 2.65, "PIPING_N2_AMBER", "Synthol_HTFT_Riser", r_in=0.14)
        ctx.cyl_y(1.15, 0.0, 0.42, 1.35, 2.65, "RESIN_AMBER", "Synthol_Hopper_Cyclone", r_in=0.38)
        ctx.asme_2to1_head_y(1.15, 0.0, 2.65, 0.42, head_dir=1, mat="RESIN_AMBER", subtag="Synthol_Head")

    return [
        ("CT2_01_Electrostatic_Desalter", b01),
        ("CT2_02_Box_Furnace_PipeStill", b02),
        ("CT2_03_CDU_Tray_Column_Stripper", b03),
        ("CT2_04_VDU_Column_Steam_Ejector", b04),
        ("CT2_05_FCC_Riser_Regenerator", b05),
        ("CT2_06_Delayed_Coker_Visbreaker", b06),
        ("CT2_07_Reformer_Hydrotreater", b07),
        ("CT2_08_Naphtha_Cracker_TLE", b08),
        ("CT2_09_Sterile_Fermenter_Hydrolyzer", b09),
        ("CT2_10_Coke_Oven_PE_Autoclave", b10),
        ("CT2_11_Merox_Extractor_Oxidizer", b11),
        ("CT2_12_CatDesulf_TwinBeds_Separator", b12),
        ("CT2_13_Claus_SRU_COShift_Converters", b13),
        ("CT2_14_Sohio_FluidBed_Cumene_ColdShot", b14),
        ("CT2_15_Sugarcane_4RollMill_Ethanol_Decanter", b15),
        ("CT2_16_FischerTropsch_Arge_Synthol", b16),
    ]


def verify_fallback_glbs() -> list[dict[str, Any]]:
    glb_names = [
        "ct2_01_electrostatic_desalter_cutaway",
        "ct2_02_box_furnace_pipe_still_cutaway",
        "ct2_03_cdu_tray_column_side_stripper_cutaway",
        "ct2_04_vdu_column_steam_ejector_cutaway",
        "ct2_05_fcc_riser_reactor_regenerator_cutaway",
        "ct2_06_delayed_coker_and_visbreaker_soaker_cutaway",
        "ct2_07_catalytic_reformer_and_hydrotreater_cutaway",
        "ct2_08_naphtha_steam_cracker_and_tle_cutaway",
        "ct2_09_sterile_fermenter_and_soap_hydrolyzer_cutaway",
        "ct2_10_coke_oven_and_polymer_autoclave_cutaway",
        "ct2_11_merox_extractor_oxidizer_cutaway",
        "ct2_12_cat_desulf_twin_beds_cutaway",
        "ct2_13_claus_and_co_shift_cutaway",
        "ct2_14_sohio_cumene_coldshot_cutaway",
        "ct2_15_sugarcane_4roll_decanter_cutaway",
        "ct2_16_fischer_tropsch_arge_synthol_cutaway",
    ]
    rows = []
    for name in glb_names:
        p = GLB_DIR / f"{name}.glb"
        rows.append({
            "name": name,
            "glb_path": str(p),
            "exists": p.exists(),
            "bytes": p.stat().st_size if p.exists() else 0,
        })
    return rows


def main() -> int:
    SW_OUT_DIR.mkdir(parents=True, exist_ok=True)
    audit: dict[str, Any] = {
        "solidworks_installed_dir_exists": Path(r"C:\Program Files\SOLIDWORKS Corp").exists(),
        "com_attempted": True,
        "com_status": "UNKNOWN",
        "exported_parts": [],
        "fallback_glb_audit": verify_fallback_glbs(),
    }

    try:
        user32 = ctypes.windll.user32
        h_desk = user32.OpenDesktopW("Default", 0, False, 0x01FF)
        if h_desk:
            user32.SetThreadDesktop(h_desk)
    except Exception as exc:
        audit["desktop_attach_note"] = f"{type(exc).__name__}: {exc}"

    try:
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        sys.path.insert(0, str(SCRIPTS_CAD))
        from sw_brep_primitives_h2 import SWModelContext

        sw = win32com.client.Dispatch("SldWorks.Application")
        sw.Visible = False
        sw.UserControl = False

        for name, fn in build_specs():
            ctx = SWModelContext(sw, name)
            fn(ctx)
            prt_path = str(SW_OUT_DIR / f"{name}.SLDPRT")
            stp_path = str(SW_OUT_DIR / f"{name}.STEP")
            ctx.save_part(prt_path, step_path=stp_path, close_doc=True)
            audit["exported_parts"].append({
                "name": name,
                "sldprt": prt_path,
                "step": stp_path,
                "sldprt_bytes": Path(prt_path).stat().st_size if Path(prt_path).exists() else 0,
                "step_bytes": Path(stp_path).stat().st_size if Path(stp_path).exists() else 0,
                "bodies": len(ctx.body_ledger),
            })
            print(f"Exported SolidWorks B-Rep: {name} ({len(ctx.body_ledger)} bodies)")
        audit["com_status"] = "SUCCESS"
        try:
            sw.ExitApp()
        except Exception:
            pass
    except Exception as exc:
        audit["com_status"] = f"BLOCKED_OR_FAILED: {type(exc).__name__}: {exc}"
        print(f"SolidWorks COM attempt did not complete: {audit['com_status']}")

    AUDIT_PATH.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(f"Wrote honest CAD audit to {AUDIT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
