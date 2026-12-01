"""SolidWorks 2025 End-to-End Chemical Plant B-Rep Engine (Complete & 180-deg Front-Open Half-Cut).

Subclasses SWModelContext to add watertight 180-degree front-open (+Z open) half-cut
vessels, heads, boxes, sieve-tray/packing columns, agitated jacketed reactors, structural
ISMB pipe racks, DCS operator consoles, and unified .SLDASM/.SLDPRT/.STEP/.GLB/.OBJ/.STL
multi-view assembly export.
"""

from __future__ import annotations

import ctypes
import json
import math
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

SCRIPTS_CAD = Path(r"d:\CompeteEnginner\PEM_Green_Hydrogen_Digital_Twin\cad_and_geometry")
if str(SCRIPTS_CAD) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_CAD))

from sw_brep_primitives_h2 import (  # type: ignore
    PBR_MATERIALS,
    SWModelContext,
    _match_mesh_to_ledger,
)

# Register domain-specific industrial process materials into the shared PBR/SW palette
PBR_MATERIALS.update({
    "REFRACTORY_BRICK": {
        "rgba": [178, 86, 52, 255],
        "metallic": 0.08,
        "roughness": 0.78,
        "sw_rgb": (0.70, 0.34, 0.20),
        "ambient": 0.42, "diffuse": 0.78, "specular": 0.18, "shininess": 0.15,
    },
    "CATALYST_ZEOLITE_TAN": {
        "rgba": [210, 174, 114, 255],
        "metallic": 0.10,
        "roughness": 0.75,
        "sw_rgb": (0.82, 0.68, 0.45),
        "ambient": 0.45, "diffuse": 0.78, "specular": 0.20, "shininess": 0.20,
    },
    "CATALYST_PT_GOLD": {
        "rgba": [224, 178, 56, 255],
        "metallic": 0.78,
        "roughness": 0.28,
        "sw_rgb": (0.88, 0.70, 0.22),
        "ambient": 0.45, "diffuse": 0.76, "specular": 0.80, "shininess": 0.65,
    },
    "SULFUR_YELLOW": {
        "rgba": [235, 212, 34, 255],
        "metallic": 0.06,
        "roughness": 0.46,
        "sw_rgb": (0.92, 0.83, 0.13),
        "ambient": 0.50, "diffuse": 0.82, "specular": 0.30, "shininess": 0.28,
    },
    "CRUDE_OIL_DARK": {
        "rgba": [44, 34, 28, 255],
        "metallic": 0.12,
        "roughness": 0.24,
        "sw_rgb": (0.17, 0.13, 0.11),
        "ambient": 0.30, "diffuse": 0.48, "specular": 0.65, "shininess": 0.60,
    },
    "BRINE_WATER_BLUE": {
        "rgba": [36, 138, 212, 255],
        "metallic": 0.12,
        "roughness": 0.18,
        "sw_rgb": (0.14, 0.54, 0.83),
        "ambient": 0.42, "diffuse": 0.70, "specular": 0.72, "shininess": 0.65,
    },
    "PRODUCT_GREEN": {
        "rgba": [34, 168, 98, 255],
        "metallic": 0.44,
        "roughness": 0.30,
        "sw_rgb": (0.13, 0.66, 0.38),
        "ambient": 0.42, "diffuse": 0.76, "specular": 0.55, "shininess": 0.45,
    },
    "COKE_CARBON_BLACK": {
        "rgba": [34, 38, 44, 255],
        "metallic": 0.16,
        "roughness": 0.82,
        "sw_rgb": (0.13, 0.15, 0.17),
        "ambient": 0.25, "diffuse": 0.45, "specular": 0.18, "shininess": 0.15,
    },
    "SECTION_CUT_EDGE": {
        "rgba": [226, 76, 44, 255],
        "metallic": 0.24,
        "roughness": 0.38,
        "sw_rgb": (0.89, 0.30, 0.17),
        "ambient": 0.52, "diffuse": 0.85, "specular": 0.45, "shininess": 0.35,
    },
    "COPPER_COIL": {
        "rgba": [214, 118, 52, 255],
        "metallic": 0.90,
        "roughness": 0.22,
        "sw_rgb": (0.84, 0.46, 0.20),
        "ambient": 0.45, "diffuse": 0.78, "specular": 0.85, "shininess": 0.70,
    },
    "GLASS_SIGHT": {
        "rgba": [196, 232, 248, 175],
        "metallic": 0.08,
        "roughness": 0.10,
        "sw_rgb": (0.77, 0.91, 0.97),
        "ambient": 0.55, "diffuse": 0.65, "specular": 0.92, "shininess": 0.88,
    },
})


def connect_solidworks_headless():
    """Attach thread desktop to WinSta0\\Default and dispatch SolidWorks 2025 COM cleanly."""
    import pythoncom
    import win32com.client

    try:
        user32 = ctypes.windll.user32
        h_desk = user32.OpenDesktopW("Default", 0, False, 0x01FF)
        if h_desk:
            user32.SetThreadDesktop(h_desk)
    except Exception:
        pass
    pythoncom.CoInitialize()
    sw = win32com.client.Dispatch("SldWorks.Application")
    sw.Visible = False
    sw.UserControl = False
    return sw


class CT2PlantContext(SWModelContext):
    """Extended SolidWorks 2025 B-Rep builder for true 1:1 meter Complete & 180-deg +Z Half-Cut plants."""

    def __init__(self, sw, part_name):
        super().__init__(sw, part_name)
        self.equipment_boxes: dict[str, list[float]] = {}
        self.pipe_records: list[dict[str, Any]] = []

    def register_equipment(self, tag: str, bbox: list[float]):
        """Record canonical 3D equipment bounding box in meters for connectivity verification."""
        if tag in self.equipment_boxes:
            ob = self.equipment_boxes[tag]
            self.equipment_boxes[tag] = [
                min(ob[0], bbox[0]), min(ob[1], bbox[1]), min(ob[2], bbox[2]),
                max(ob[3], bbox[3]), max(ob[4], bbox[4]), max(ob[5], bbox[5]),
            ]
        else:
            self.equipment_boxes[tag] = [float(v) for v in bbox]

    def half_cyl_y(
        self, cx: float, cz: float, r_out: float, r_in: float,
        y1: float, y2: float, mat: str, subtag: str, n_seg: int = 16,
    ):
        """Extrude vertical half-cylinder (z <= cz, open toward +Z front camera)."""
        pts: list[tuple[float, float]] = []
        for k in range(n_seg + 1):
            th = math.pi * k / n_seg
            pts.append((cx + r_out * math.cos(th), cz - r_out * math.sin(th)))
        if r_in > 1e-4 and r_in < r_out - 1e-4:
            for k in range(n_seg, -1, -1):
                th = math.pi * k / n_seg
                pts.append((cx + r_in * math.cos(th), cz - r_in * math.sin(th)))
        self.prism_y(pts, y1, y2, mat, subtag)

    def half_cyl_x(
        self, cy: float, cz: float, r_out: float, r_in: float,
        x1: float, x2: float, mat: str, subtag: str, n_seg: int = 16,
    ):
        """Extrude horizontal X-axis half-cylinder (z <= cz, open toward +Z front camera)."""
        pts: list[tuple[float, float]] = []
        for k in range(n_seg + 1):
            th = -math.pi / 2.0 + math.pi * k / n_seg
            pts.append((cz - r_out * math.cos(th), cy + r_out * math.sin(th)))
        if r_in > 1e-4 and r_in < r_out - 1e-4:
            for k in range(n_seg, -1, -1):
                th = -math.pi / 2.0 + math.pi * k / n_seg
                pts.append((cz - r_in * math.cos(th), cy + r_in * math.sin(th)))
        self.prism_x(pts, x1, x2, mat, subtag)

    def shell_cyl_y(
        self, cx: float, cz: float, r_out: float, r_in: float,
        y1: float, y2: float, mat: str, subtag: str, half_cut: bool = False,
    ):
        if not half_cut:
            self.cyl_y(cx, cz, r_out, y1, y2, mat, subtag, r_in=r_in)
            return
        self.half_cyl_y(cx, cz, r_out, r_in, y1, y2, mat, subtag)
        if r_in > 1e-4 and r_in < r_out - 1e-4:
            half_t = max(0.035, (r_out - r_in) * 0.45)
            for side, x_a, x_b in [
                ("R", cx + r_in, cx + r_out),
                ("L", cx - r_out, cx - r_in),
            ]:
                self.box(x_a, y1, cz - half_t, x_b, y2, cz + half_t, "SECTION_CUT_EDGE", f"{subtag}_CutEdge{side}")

    def shell_cyl_x(
        self, cy: float, cz: float, r_out: float, r_in: float,
        x1: float, x2: float, mat: str, subtag: str, half_cut: bool = False,
    ):
        if not half_cut:
            self.cyl_x(cy, cz, r_out, x1, x2, mat, subtag, r_in=r_in)
            return
        self.half_cyl_x(cy, cz, r_out, r_in, x1, x2, mat, subtag)
        if r_in > 1e-4 and r_in < r_out - 1e-4:
            half_t = max(0.035, (r_out - r_in) * 0.45)
            for side, y_a, y_b in [
                ("Top", cy + r_in, cy + r_out),
                ("Bot", cy - r_out, cy - r_in),
            ]:
                self.box(x1, y_a, cz - half_t, x2, y_b, cz + half_t, "SECTION_CUT_EDGE", f"{subtag}_CutEdge{side}")

    def shell_head_y(
        self, cx: float, cz: float, y_tan: float, r_out: float, wall: float,
        head_dir: int = 1, mat: str = "SS316L_POLISHED", subtag: str = "ASME_Head",
        half_cut: bool = False,
    ):
        if not half_cut:
            self.asme_2to1_head_y(cx, cz, y_tan, r_out, head_dir=head_dir, mat=mat, subtag=subtag)
            return
        h_dish = r_out / 2.0
        tiers = 6
        min_r = max(0.12, r_out * 0.06)
        for i in range(tiers):
            f0 = i / tiers
            f1 = (i + 1) / tiers
            th = (math.pi / 2.0) * f0
            ro = max(min_r, r_out * math.cos(th))
            ri = 0.0 if i >= tiers - 1 else max(0.0, ro - wall)
            ya = y_tan + head_dir * (h_dish * f0)
            yb = y_tan + head_dir * (h_dish * f1)
            self.half_cyl_y(cx, cz, ro, ri, min(ya, yb), max(ya, yb), mat, f"{subtag}_T{i+1}", n_seg=14)

    def shell_head_x(
        self, cy: float, cz: float, x_tan: float, r_out: float, wall: float,
        head_dir: int = 1, mat: str = "SS316L_POLISHED", subtag: str = "Hemi_Head",
        half_cut: bool = False,
    ):
        if not half_cut:
            self.asme_hemispherical_head_x(cy, cz, x_tan, r_out, head_dir=head_dir, mat=mat, subtag=subtag)
            return
        h_dish = r_out * 0.85
        tiers = 6
        min_r = max(0.12, r_out * 0.06)
        for i in range(tiers):
            f0 = i / tiers
            f1 = (i + 1) / tiers
            th = (math.pi / 2.0) * f0
            ro = max(min_r, r_out * math.cos(th))
            ri = 0.0 if i >= tiers - 1 else max(0.0, ro - wall)
            xa = x_tan + head_dir * (h_dish * f0)
            xb = x_tan + head_dir * (h_dish * f1)
            self.half_cyl_x(cy, cz, ro, ri, min(xa, xb), max(xa, xb), mat, f"{subtag}_T{i+1}", n_seg=14)

    def shell_box(
        self, x1: float, y1: float, z1: float, x2: float, y2: float, z2: float,
        wall: float, mat: str, subtag: str, half_cut: bool = False,
    ):
        """Hollow box enclosure: 6 walls in Complete mode, 5 walls (front z2 open) in Half-Cut mode."""
        xa, xb = min(x1, x2), max(x1, x2)
        ya, yb = min(y1, y2), max(y1, y2)
        za, zb = min(z1, z2), max(z1, z2)
        zc = zb - wall if not half_cut else (za + zb) * 0.5
        self.box(xa, ya, za, xb, ya + wall, zc, mat, f"{subtag}_Floor")
        self.box(xa, yb - wall, za, xb, yb, zc, mat, f"{subtag}_Roof")
        self.box(xa, ya, za, xb, yb, za + wall, mat, f"{subtag}_BackWall")
        self.box(xa, ya, za, xa + wall, yb, zc, mat, f"{subtag}_LeftWall")
        self.box(xb - wall, ya, za, xb, yb, zc, mat, f"{subtag}_RightWall")
        if not half_cut:
            self.box(xa, ya, zb - wall, xb, yb, zb, mat, f"{subtag}_FrontWall")
        else:
            cut_t = max(0.04, wall * 0.45)
            self.box(xa, ya, zc - cut_t, xa + wall, yb, zc + cut_t, "SECTION_CUT_EDGE", f"{subtag}_CutL")
            self.box(xb - wall, ya, zc - cut_t, xb, yb, zc + cut_t, "SECTION_CUT_EDGE", f"{subtag}_CutR")

    # -------------------------------------------------------------------------
    # High-Level True 1:1 Industrial-Scale Plant Subsystems
    # -------------------------------------------------------------------------
    def ortho_pipe(
        self,
        waypoints: list[tuple[float, float, float]],
        r_pipe: float = 0.22,
        mat_pipe: str = "SS316L_POLISHED",
        mat_flange: str = "FLANGE_FORGED_SS",
        subtag: str = "Process_Pipe",
        end_flanges: bool = True,
        from_tag: str = "",
        to_tag: str = "",
    ):
        """Strict orthogonal 3D process pipe with proportional ASME flanges & elbow fittings."""
        if len(waypoints) < 2:
            raise ValueError(f"[{subtag}] Need >= 2 waypoints")
        for i in range(len(waypoints) - 1):
            x1, y1, z1 = waypoints[i]
            x2, y2, z2 = waypoints[i + 1]
            axes_changed = sum(
                1 for d in (abs(x2 - x1), abs(y2 - y1), abs(z2 - z1)) if d > 1e-4
            )
            if axes_changed != 1:
                raise ValueError(
                    f"[{subtag}] Non-orthogonal or zero-length segment {waypoints[i]} -> {waypoints[i+1]}"
                )

        self.pipe_records.append({
            "subtag": subtag,
            "from_tag": from_tag,
            "to_tag": to_tag,
            "r_pipe": float(r_pipe),
            "waypoints": [[float(c) for c in p] for p in waypoints],
        })

        r_elbow = r_pipe * 1.28
        r_flg = r_pipe * 1.90
        t_flg = max(0.08, r_pipe * 0.42)
        n = len(waypoints)
        for i in range(n - 1):
            x1, y1, z1 = waypoints[i]
            x2, y2, z2 = waypoints[i + 1]
            dx, dy, dz = abs(x2 - x1), abs(y2 - y1), abs(z2 - z1)
            if dy > 1e-4:
                self.cyl_y(x1, z1, r_pipe, min(y1, y2), max(y1, y2), mat_pipe, subtag)
            elif dx > 1e-4:
                self.cyl_x(y1, z1, r_pipe, min(x1, x2), max(x1, x2), mat_pipe, subtag)
            else:
                self.cyl_z(x1, y1, r_pipe, min(z1, z2), max(z1, z2), mat_pipe, subtag)

        for i in range(1, n - 1):
            bx, by, bz = waypoints[i]
            self.cyl_y(bx, bz, r_elbow, by - r_elbow, by + r_elbow, mat_flange, f"{subtag}_Elbow")
            self.cyl_x(by, bz, r_elbow, bx - r_elbow, bx + r_elbow, mat_flange, f"{subtag}_Elbow")

        if end_flanges:
            for idx_pt, idx_adj in [(0, 1), (n - 1, n - 2)]:
                px, py, pz = waypoints[idx_pt]
                ax, ay, az = waypoints[idx_adj]
                if abs(py - ay) > 1e-4:
                    self.flange_y(
                        px, pz, py, r_pipe, r_flg, thickness=t_flg,
                        neck_dir=1 if ay > py else -1, n_bolts=6 if r_pipe >= 0.16 else 4,
                        mat=mat_flange, subtag=f"{subtag}_TermFlange",
                    )
                elif abs(px - ax) > 1e-4:
                    self.flange_x(
                        py, pz, px, r_pipe, r_flg, thickness=t_flg,
                        n_bolts=6 if r_pipe >= 0.16 else 4,
                        mat=mat_flange, subtag=f"{subtag}_TermFlange",
                    )
                else:
                    self.flange_z(
                        px, py, pz, r_pipe, r_flg, thickness=t_flg,
                        n_bolts=6 if r_pipe >= 0.16 else 4,
                        mat=mat_flange, subtag=f"{subtag}_TermFlange",
                    )

    def psv_relief_valve_scaled(self, cx: float, cy: float, cz: float, scale: float = 2.5, subtag: str = "PSV_Valve"):
        """1:1 industrial scale API-520 safety relief valve assembly."""
        ri = 0.045 * scale
        ro = 0.055 * scale
        h1 = 0.16 * scale
        h2 = 0.34 * scale
        h3 = 0.56 * scale
        self.cyl_y(cx, cz, ri, cy, cy + h1, "FLANGE_FORGED_SS", f"{subtag}_Inlet")
        self.flange_y(cx, cz, cy, ri, ri * 2.0, thickness=0.04 * scale, neck_dir=1, n_bolts=4, mat="FLANGE_FORGED_SS", subtag=f"{subtag}_InletFlange")
        self.cyl_y(cx, cz, ri * 1.8, cy + h1, cy + h2, "SAFETY_RED_VALVE", f"{subtag}_Body")
        self.cyl_y(cx, cz, ri * 1.4, cy + h2, cy + h3, "SAFETY_RED_VALVE", f"{subtag}_Bonnet")
        self.cyl_x(cy + h1 * 1.4, cz, ro, cx, cx + 0.22 * scale, "FLANGE_FORGED_SS", f"{subtag}_Outlet")

    def build_steel_mezzanine_rack(
        self,
        col_xs: tuple[float, ...] = (-46.0, -16.0, 16.0, 46.0),
        col_zs: tuple[float, ...] = (-19.0, -11.0),
        deck_y: float = 14.0,
        rack_y: float = 24.0,
    ):
        """Build 1:1 structural steel foundation slab, ISMB rack frame, rear walkway, handrails & ladder."""
        x_min, x_max = col_xs[0] - 8.0, col_xs[-1] + 8.0
        self.box(x_min, -0.50, -22.5, x_max, 0.0, 18.5, "SIEMENS_PLINTH_RAL7022", "Concrete_Plant_Pad")
        for cx in col_xs:
            for cz in col_zs:
                self.box(cx - 0.70, 0.0, cz - 0.70, cx + 0.70, 0.15, cz + 0.70, "STRUCTURAL_SLATE_IS800", "Baseplate")
                self.ibeam_y(cx, cz, 0.15, deck_y, depth=0.90, width=0.45, tw=0.04, tf=0.06, mat="STRUCTURAL_SLATE_IS800", subtag="ISMB_Column")
                if cz <= col_zs[0] + 0.5:
                    self.ibeam_y(cx, cz, deck_y, rack_y, depth=0.65, width=0.35, tw=0.03, tf=0.05, mat="STRUCTURAL_SLATE_IS800", subtag="PipeRack_Post")
                    self.ibeam_z(cx, rack_y, cz - 2.4, cz + 5.6, depth=0.50, width=0.28, tw=0.03, tf=0.04, mat="STRUCTURAL_SLATE_IS800", subtag="PipeRack_Cantilever")
        for cz in col_zs:
            self.ibeam_x(deck_y, cz, col_xs[0] - 1.0, col_xs[-1] + 1.0, depth=0.90, width=0.45, tw=0.04, tf=0.06, mat="STRUCTURAL_SLATE_IS800", subtag="Long_Girder")
        self.ibeam_x(rack_y - 0.45, col_zs[0], col_xs[0] - 1.0, col_xs[-1] + 1.0, depth=0.55, width=0.30, tw=0.03, tf=0.05, mat="STRUCTURAL_SLATE_IS800", subtag="Rack_Stringer")
        for cx in col_xs:
            self.ibeam_z(cx, deck_y, col_zs[0], col_zs[-1], depth=0.80, width=0.40, tw=0.04, tf=0.05, mat="STRUCTURAL_SLATE_IS800", subtag="Cross_Girder")
        # Rear elevated walkway & OSHA yellow safety rails
        self.box(col_xs[0] - 1.0, deck_y - 0.08, col_zs[0] - 1.2, col_xs[-1] + 1.0, deck_y + 0.08, col_zs[0] + 2.6, "DECK_GALVANIZED", "Mezzanine_Walkway")
        z_rail = col_zs[0] - 1.10
        self.cyl_x(deck_y + 1.25, z_rail, 0.075, col_xs[0] - 1.0, col_xs[-1] + 1.0, "SAFETY_YELLOW_OSHA", "Handrail_Top")
        self.cyl_x(deck_y + 0.65, z_rail, 0.065, col_xs[0] - 1.0, col_xs[-1] + 1.0, "SAFETY_YELLOW_OSHA", "Handrail_Mid")
        for rx in col_xs:
            self.cyl_y(rx, z_rail, 0.075, deck_y, deck_y + 1.25, "SAFETY_YELLOW_OSHA", "Handrail_Post")
        # Access ladder at west end
        lx = col_xs[0] - 1.2
        lz = col_zs[0] + 0.8
        self.cyl_y(lx, lz - 0.55, 0.065, 0.0, deck_y + 1.25, "SAFETY_YELLOW_OSHA", "Ladder_Rail_L")
        self.cyl_y(lx, lz + 0.55, 0.065, 0.0, deck_y + 1.25, "SAFETY_YELLOW_OSHA", "Ladder_Rail_R")
        n_rungs = 12
        for kr in range(1, n_rungs + 1):
            ry = deck_y * (kr / n_rungs)
            self.cyl_z(lx, ry, 0.045, lz - 0.55, lz + 0.55, "SAFETY_YELLOW_OSHA", f"Ladder_Rung_{kr}")

    def build_control_console(self, cx: float, cz: float, tag: str = "DCS_Control_Room"):
        """True 1:1 Control Building / SIEMENS PCS7 DCS House (6.4 m x 4.4 m x 4.0 m)."""
        self.box(cx - 3.4, 0.0, cz - 2.4, cx + 3.4, 0.35, cz + 2.4, "SIEMENS_PLINTH_RAL7022", f"{tag}_Plinth")
        self.box(cx - 3.2, 0.35, cz - 2.2, cx + 3.2, 4.15, cz + 2.2, "SIEMENS_RAL7035", f"{tag}_Building")
        self.box(cx - 2.5, 1.85, cz + 2.15, cx - 0.3, 3.20, cz + 2.28, "HMI_SCREEN_DARK", f"{tag}_Window_L")
        self.box(cx + 0.3, 1.85, cz + 2.15, cx + 2.5, 3.20, cz + 2.28, "HMI_SCREEN_DARK", f"{tag}_Window_R")
        self.cyl_z(cx - 1.4, 3.65, 0.16, cz + 2.15, cz + 2.34, "LED_GREEN", f"{tag}_RunLED")
        self.cyl_z(cx + 1.4, 3.65, 0.16, cz + 2.15, cz + 2.34, "SIEMENS_PETROL_TEAL", f"{tag}_StatusBeacon")

    def build_scale_operator(self, cx: float, cz: float):
        """1.75 m tall engineer figure + 10.0 m segmented scale rod for 1:1 plant scale reference."""
        # Engineer figure (1.75 m total height)
        self.cyl_y(cx - 0.11, cz, 0.08, 0.0, 0.85, "STRUCTURAL_SLATE_IS800", "Operator_Leg_L")
        self.cyl_y(cx + 0.11, cz, 0.08, 0.0, 0.85, "STRUCTURAL_SLATE_IS800", "Operator_Leg_R")
        self.box(cx - 0.24, 0.85, cz - 0.14, cx + 0.24, 1.45, cz + 0.14, "SECTION_CUT_EDGE", "Operator_HiVisVest")
        self.cyl_y(cx, cz, 0.12, 1.45, 1.66, "REFRACTORY_BRICK", "Operator_Head")
        self.cyl_y(cx, cz, 0.15, 1.64, 1.75, "SAFETY_YELLOW_OSHA", "Operator_Hardhat")
        # 10.0 m segmented scale pole next to operator
        px = cx + 1.4
        self.box(px - 0.35, 0.0, cz - 0.35, px + 0.35, 0.20, cz + 0.35, "STRUCTURAL_SLATE_IS800", "ScalePole_Base")
        for m in range(10):
            mat_seg = "SAFETY_YELLOW_OSHA" if m % 2 == 0 else "COKE_CARBON_BLACK"
            self.cyl_y(px, cz, 0.14, float(m), float(m + 1), mat_seg, f"ScalePole_Seg_{m+1}")

    def build_refinery_pump(self, cx: float, cz: float, y_base: float = 0.0, tag: str = "Pump") -> dict[str, tuple[float, float, float]]:
        """1:1 industrial centrifugal pump skid returning suction & discharge ports."""
        self.box(cx - 0.85, y_base, cz - 1.15, cx + 0.85, y_base + 0.22, cz + 1.85, "STRUCTURAL_SLATE_IS800", f"{tag}_Baseplate")
        yv = y_base + 0.85
        self.cyl_z(cx, yv, 0.52, cz - 0.45, cz + 0.35, "SS316L_POLISHED", f"{tag}_Volute")
        self.cyl_z(cx, yv, 0.18, cz - 1.05, cz - 0.45, "SS316L_POLISHED", f"{tag}_SuctionNozzle")
        self.flange_z(cx, yv, cz - 1.05, 0.18, 0.34, thickness=0.10, n_bolts=4, mat="FLANGE_FORGED_SS", subtag=f"{tag}_SuctionFlange")
        self.cyl_y(cx, cz, 0.16, yv + 0.40, yv + 1.15, "SS316L_POLISHED", f"{tag}_DischargeNozzle")
        self.flange_y(cx, cz, yv + 1.15, 0.16, 0.32, thickness=0.10, neck_dir=1, n_bolts=4, mat="FLANGE_FORGED_SS", subtag=f"{tag}_DischargeFlange")
        self.cyl_z(cx, yv, 0.26, cz + 0.35, cz + 0.70, "SAFETY_YELLOW_OSHA", f"{tag}_CouplingGuard")
        self.cyl_z(cx, yv, 0.44, cz + 0.70, cz + 1.80, "MOTOR_IEC_BLUE", f"{tag}_DriveMotor")
        bbox = [cx - 0.85, y_base, cz - 1.15, cx + 0.85, yv + 1.25, cz + 1.85]
        self.register_equipment(tag, bbox)
        return {
            "suction": (cx, yv, cz - 1.05),
            "discharge": (cx, yv + 1.15, cz),
            "bbox": bbox,
        }

    def build_box_unit(
        self, x1: float, y1: float, z1: float, x2: float, y2: float, z2: float,
        wall: float, mat: str, tag: str, half_cut: bool = False,
    ) -> dict[str, Any]:
        """Rectangular firebox/mill enclosure with registered equipment bbox and exact port coords."""
        self.shell_box(x1, y1, z1, x2, y2, z2, wall, mat, tag, half_cut=half_cut)
        xa, xb = min(x1, x2), max(x1, x2)
        ya, yb = min(y1, y2), max(y1, y2)
        za, zb = min(z1, z2), max(z1, z2)
        cx, cy, cz = 0.5 * (xa + xb), 0.5 * (ya + yb), 0.5 * (za + zb)
        bbox = [xa, ya, za, xb, yb, zb]
        self.register_equipment(tag, bbox)
        return {
            "west": (xa, cy, cz),
            "east": (xb, cy, cz),
            "top": (cx, yb, cz),
            "bot": (cx, ya, cz),
            "y_west": lambda y: (xa, y, cz),
            "y_east": lambda y: (xb, y, cz),
            "y_front": lambda y: (cx, y, zb),
            "cx": cx, "cy": cy, "cz": cz, "bbox": bbox,
        }

    def build_cyl_exchanger_x(
        self, cy: float, cz: float, r_out: float, x1: float, x2: float,
        mat: str, tag: str, half_cut: bool = False,
    ) -> dict[str, Any]:
        """Horizontal shell-and-tube exchanger / ejector oriented along X with registered bbox & ports."""
        xa, xb = min(x1, x2), max(x1, x2)
        wall = max(0.06, r_out * 0.08)
        self.shell_cyl_x(cy, cz, r_out, r_out - wall, xa, xb, mat, tag, half_cut=half_cut)
        self.flange_x(cy, cz, xa, r_out * 0.75, r_out * 1.15, thickness=max(0.08, r_out * 0.14), n_bolts=4 if not half_cut else 0, mat="FLANGE_FORGED_SS", subtag=f"{tag}_FlangeL")
        self.flange_x(cy, cz, xb, r_out * 0.75, r_out * 1.15, thickness=max(0.08, r_out * 0.14), n_bolts=4 if not half_cut else 0, mat="FLANGE_FORGED_SS", subtag=f"{tag}_FlangeR")
        bbox = [xa, cy - r_out, cz - r_out, xb, cy + r_out, cz + r_out]
        self.register_equipment(tag, bbox)
        return {
            "west": (xa, cy, cz),
            "east": (xb, cy, cz),
            "top": (0.5 * (xa + xb), cy + r_out, cz),
            "bot": (0.5 * (xa + xb), cy - r_out, cz),
            "front": (0.5 * (xa + xb), cy, cz + r_out),
            "bbox": bbox,
        }

    def build_tray_column(
        self,
        cx: float,
        cz: float,
        r_out: float,
        y_bot: float,
        y_top: float,
        n_trays: int = 7,
        mat_shell: str = "SS316L_POLISHED",
        tag: str = "Column",
        half_cut: bool = False,
        packing_zones: list[tuple[float, float]] | None = None,
        liquid_pool: bool = True,
        wall_override: float | None = None,
        with_skirt: bool = True,
    ) -> dict[str, Any]:
        """Full 1:1 vertical column/vessel returning exact nozzle port coordinates & bbox."""
        wall = float(wall_override) if wall_override else max(0.08, r_out * 0.055)
        r_in = max(0.25, r_out - wall)
        if with_skirt and y_bot > 0.2:
            self.shell_cyl_y(cx, cz, r_out * 0.98, r_out * 0.88, 0.0, y_bot, "STRUCTURAL_SLATE_IS800", f"{tag}_Skirt", half_cut=half_cut)
            self.flange_y(cx, cz, 0.05, r_out * 0.90, r_out * 1.12, thickness=max(0.12, r_out * 0.08), neck_dir=1, n_bolts=8 if not half_cut else 0, mat="FLANGE_FORGED_SS", subtag=f"{tag}_BaseRing")
        self.shell_cyl_y(cx, cz, r_out, r_in, y_bot, y_top, mat_shell, f"{tag}_Shell", half_cut=half_cut)
        self.shell_head_y(cx, cz, y_top, r_out, wall, head_dir=1, mat=mat_shell, subtag=f"{tag}_TopHead", half_cut=half_cut)
        self.shell_head_y(cx, cz, y_bot, r_out, wall, head_dir=-1, mat=mat_shell, subtag=f"{tag}_BotHead", half_cut=half_cut)

        if packing_zones:
            for idx, (pz0, pz1) in enumerate(packing_zones):
                self.cyl_y(cx, cz, r_in * 0.95, pz0, pz1, "GOLD_COATED_CONTACT", f"{tag}_StructPacking_{idx+1}")
        elif n_trays > 0:
            span = (y_top - y_bot) * 0.80
            y0 = y_bot + (y_top - y_bot) * 0.12
            tray_h = max(0.12, (y_top - y_bot) * 0.008)
            dc_h = max(0.28, span / max(1, n_trays) * 0.45)
            dc_w = max(0.10, r_in * 0.08)
            for k in range(n_trays):
                ty = y0 + span * (k / max(1, n_trays - 1))
                self.cyl_y(cx, cz, r_in * 0.95, ty, ty + tray_h, "TITANIUM_GRADE2", f"{tag}_Tray_{k+1}")
                dx = r_in * 0.56 if k % 2 == 0 else -r_in * 0.56
                self.box(cx + dx - dc_w, ty - dc_h, cz - r_in * 0.48, cx + dx + dc_w, ty, cz + dc_w, "FLANGE_FORGED_SS", f"{tag}_Downcomer_{k+1}")

        if liquid_pool:
            self.half_cyl_y(cx, cz, r_in * 0.94, 0.0, y_bot + 0.12, y_bot + max(0.45, (y_top - y_bot) * 0.08), "CRUDE_OIL_DARK", f"{tag}_BottomPool", n_seg=12)

        y_apex = y_top + r_out * 0.5
        noz_h = max(0.80, r_out * 0.45)
        self.cyl_y(cx, cz, min(0.45, r_out * 0.24), y_apex - 0.15, y_apex + noz_h, "FLANGE_FORGED_SS", f"{tag}_OvhdNozzle")
        psv_s = max(1.6, min(3.2, r_out * 1.4))
        self.psv_relief_valve_scaled(cx - r_out * 0.45, y_top + r_out * 0.35, cz - r_out * 0.15, scale=psv_s, subtag=f"{tag}_PSV")

        y_bot_apex = max(0.15, y_bot - r_out * 0.45)
        bbox = [cx - r_out, 0.0 if with_skirt else y_bot_apex, cz - r_out, cx + r_out, y_apex + noz_h, cz + r_out]
        self.register_equipment(tag, bbox)
        return {
            "top": (cx, y_apex + noz_h, cz),
            "bot": (cx, max(0.4, y_bot * 0.55), cz),
            "bot_east": (cx + r_out, max(0.6, y_bot + 0.6), cz),
            "bot_west": (cx - r_out, max(0.6, y_bot + 0.6), cz),
            "y_west": lambda y: (cx - r_out, y, cz),
            "y_east": lambda y: (cx + r_out, y, cz),
            "y_front": lambda y: (cx, y, cz + r_out),
            "y_back": lambda y: (cx, y, cz - r_out),
            "cx": cx, "cz": cz, "r_out": r_out, "y_bot": y_bot, "y_top": y_top,
            "bbox": bbox,
        }

    def build_horiz_vessel(
        self,
        cx: float,
        cy: float,
        cz: float,
        r_out: float,
        length: float,
        mat_shell: str = "SS316L_POLISHED",
        tag: str = "Drum",
        half_cut: bool = False,
        dual_liquid: bool = False,
    ) -> dict[str, Any]:
        """True 1:1 horizontal drum/decanter/desalter on twin IS800 saddles returning exact port coords."""
        wall = max(0.07, r_out * 0.07)
        r_in = max(0.25, r_out - wall)
        x1, x2 = cx - length / 2.0, cx + length / 2.0
        h_dish = r_out * 0.85
        sad_w = max(0.32, length * 0.06)
        for sx in (cx - length * 0.30, cx + length * 0.30):
            self.box(sx - sad_w, 0.0, cz - r_out * 0.82, sx + sad_w, max(0.35, cy - r_out * 0.65), cz + r_out * 0.50, "STRUCTURAL_SLATE_IS800", f"{tag}_Saddle")
        self.shell_cyl_x(cy, cz, r_out, r_in, x1, x2, mat_shell, f"{tag}_Shell", half_cut=half_cut)
        self.shell_head_x(cy, cz, x1, r_out, wall, head_dir=-1, mat=mat_shell, subtag=f"{tag}_LeftHead", half_cut=half_cut)
        self.shell_head_x(cy, cz, x2, r_out, wall, head_dir=1, mat=mat_shell, subtag=f"{tag}_RightHead", half_cut=half_cut)
        if dual_liquid:
            self.half_cyl_x(cy - r_in * 0.02, cz, r_in * 0.92, 0.0, x1 + 0.15, x2 - 0.15, "BRINE_WATER_BLUE", f"{tag}_HeavyPhase", n_seg=12)
        noz_top = cy + r_out + max(0.70, r_out * 0.45)
        self.cyl_y(cx, cz - r_out * 0.12, min(0.35, r_out * 0.22), cy + r_out * 0.85, noz_top, "FLANGE_FORGED_SS", f"{tag}_TopNozzle")
        bbox = [x1 - h_dish, 0.0, cz - r_out, x2 + h_dish, noz_top, cz + r_out]
        self.register_equipment(tag, bbox)
        return {
            "west": (x1 - h_dish, cy, cz),
            "east": (x2 + h_dish, cy, cz),
            "top": (cx, noz_top, cz - r_out * 0.12),
            "bot": (cx, cy - r_out, cz),
            "front": (cx, cy, cz + r_out),
            "cx": cx, "cy": cy, "cz": cz, "r_out": r_out,
            "bbox": bbox,
        }

    def build_agitated_reactor(
        self,
        cx: float,
        cz: float,
        r_out: float,
        y_bot: float,
        y_top: float,
        mat_shell: str = "SS316L_POLISHED",
        tag: str = "Reactor",
        half_cut: bool = False,
        n_impellers: int = 2,
        mat_contents: str = "BRINE_WATER_BLUE",
        wall_override: float | None = None,
    ) -> dict[str, Any]:
        """True 1:1 jacketed agitated reactor/fermenter/autoclave returning exact port coords."""
        wall = float(wall_override) if wall_override else max(0.08, r_out * 0.065)
        r_in = max(0.25, r_out - wall)
        r_jkt = r_out + max(0.18, r_out * 0.10)
        self.shell_cyl_y(cx, cz, r_out * 0.96, r_out * 0.86, 0.0, y_bot, "STRUCTURAL_SLATE_IS800", f"{tag}_Legs", half_cut=half_cut)
        self.shell_cyl_y(cx, cz, r_jkt, r_out + 0.04, y_bot + 0.6, y_top - 0.6, "SS304_SATIN", f"{tag}_Jacket", half_cut=half_cut)
        self.shell_cyl_y(cx, cz, r_out, r_in, y_bot, y_top, mat_shell, f"{tag}_Vessel", half_cut=half_cut)
        self.shell_head_y(cx, cz, y_top, r_out, wall, head_dir=1, mat=mat_shell, subtag=f"{tag}_TopHead", half_cut=half_cut)
        self.shell_head_y(cx, cz, y_bot, r_out, wall, head_dir=-1, mat=mat_shell, subtag=f"{tag}_BotHead", half_cut=half_cut)
        y_apex = y_top + r_out * 0.5
        motor_top = y_apex + max(2.2, r_out * 1.1)
        self.cyl_y(cx, cz, max(0.10, r_in * 0.09), y_bot + 0.4, y_apex + 0.9, "GOLD_COATED_CONTACT", f"{tag}_Shaft")
        self.cyl_y(cx, cz, max(0.45, r_out * 0.30), y_apex + 0.8, motor_top, "MOTOR_IEC_BLUE", f"{tag}_DriveMotor")
        for idx in range(n_impellers):
            yi = y_bot + (y_top - y_bot) * (0.28 + idx * 0.32)
            self.cyl_y(cx, cz, r_in * 0.56, yi, yi + 0.12, "GOLD_COATED_CONTACT", f"{tag}_ImpellerDisc_{idx+1}")
            self.box(cx - r_in * 0.64, yi - 0.12, cz - 0.05, cx + r_in * 0.64, yi + 0.22, cz + 0.05, "GOLD_COATED_CONTACT", f"{tag}_BladesX_{idx+1}")
        self.half_cyl_y(cx, cz, r_in * 0.93, 0.0, y_bot + 0.15, y_bot + (y_top - y_bot) * 0.48, mat_contents, f"{tag}_FluidBatch", n_seg=12)
        bbox = [cx - r_jkt, 0.0, cz - r_jkt, cx + r_jkt, motor_top, cz + r_jkt]
        self.register_equipment(tag, bbox)
        return {
            "top": (cx + r_out * 0.45, y_top + r_out * 0.45, cz),
            "bot": (cx, max(0.6, y_bot * 0.65), cz),
            "y_west": lambda y: (cx - r_jkt, y, cz),
            "y_east": lambda y: (cx + r_jkt, y, cz),
            "cx": cx, "cz": cz, "r_out": r_jkt, "y_bot": y_bot, "y_top": y_top,
            "bbox": bbox,
        }


def convert_step_to_pbr_scene_fast(
    step_path: str,
    part_prefix: str,
    body_ledger: list[dict[str, Any]],
    tol_linear: float = 15.0,
    tol_angular: float = 0.35,
):
    """Load SolidWorks STEP at controllable OpenCASCADE tessellation tolerance and attach PBR materials."""
    raw = trimesh.load(
        step_path,
        force="scene",
        tol_linear=tol_linear,
        tol_angular=tol_angular,
    )
    if isinstance(raw, trimesh.Trimesh):
        sc_in = trimesh.Scene()
        sc_in.add_geometry(raw, node_name="body_0")
    else:
        sc_in = raw

    all_bounds = sc_in.bounds
    scale_factor = 1.0
    span_m = 10.0
    if all_bounds is not None:
        span = float(np.max(all_bounds[1] - all_bounds[0]))
        if span > 500.0:
            scale_factor = 0.001
        span_m = span * scale_factor

    valid_ledger = [e for e in body_ledger if e.get("bbox") and len(e["bbox"]) >= 6]
    tol = max(0.02, min(0.20, span_m * 0.002))
    if valid_ledger:
        b_arr = np.asarray([e["bbox"][:6] for e in valid_ledger], dtype=float)
        b_min = b_arr[:, :3]
        b_max = b_arr[:, 3:6]
        b_mid = 0.5 * (b_min + b_max)
        b_vol = np.prod(np.maximum(b_max - b_min, 1e-4), axis=1)
    else:
        b_min = b_max = b_mid = b_vol = None

    grouped_meshes: dict[tuple[str, str], list[trimesh.Trimesh]] = {}
    for node_name in sc_in.graph.nodes_geometry:
        xf, geom_key = sc_in.graph[node_name]
        g = sc_in.geometry[geom_key].copy()
        g.apply_transform(xf)
        if scale_factor != 1.0:
            g.apply_scale(scale_factor)
        if len(g.faces) == 0:
            continue

        try:
            sub_patches = g.split(only_watertight=False)
        except Exception:
            sub_patches = [g]

        for patch in sub_patches:
            if len(patch.faces) == 0 or patch.bounds is None:
                continue
            if b_min is not None:
                m_min = patch.bounds[0]
                m_max = patch.bounds[1]
                m_mid = 0.5 * (m_min + m_max)
                inside = np.all(m_min >= (b_min - tol), axis=1) & np.all(m_max <= (b_max + tol), axis=1)
                dist = np.linalg.norm(m_mid - b_mid, axis=1)
                clamped = np.minimum(np.maximum(m_mid, b_min), b_max)
                outside_dist = np.linalg.norm(m_mid - clamped, axis=1)
                score = np.where(
                    inside,
                    b_vol * 100.0 + dist * 0.05,
                    1e6 + outside_dist * 1e4 + dist * 10.0 + b_vol,
                )
                best_idx = int(np.argmin(score))
                entry = valid_ledger[best_idx]
                mat_key, subtag = entry["material"], entry["subtag"]
            else:
                mat_key, subtag = _match_mesh_to_ledger(patch.bounds, body_ledger)
            grouped_meshes.setdefault((subtag, mat_key), []).append(patch)

    pbr_scene = trimesh.Scene()
    total_v = 0
    total_f = 0
    node_idx = 0

    for (subtag, mat_key), mesh_list in grouped_meshes.items():
        node_idx += 1
        merged = trimesh.util.concatenate(mesh_list)
        try:
            merged = trimesh.graph.smooth_shade(merged, angle=math.radians(38.0))
        except Exception:
            pass

        mcfg = PBR_MATERIALS.get(mat_key, PBR_MATERIALS["SS316L_POLISHED"])
        rgba_norm = [c / 255.0 for c in mcfg["rgba"]]
        pbr_mat = PBRMaterial(
            name=f"{part_prefix}_{subtag}_{mat_key}",
            baseColorFactor=rgba_norm,
            metallicFactor=float(mcfg["metallic"]),
            roughnessFactor=float(mcfg["roughness"]),
            doubleSided=True,
        )
        merged.visual = TextureVisuals(material=pbr_mat)

        node_name = f"{part_prefix}_{node_idx:03d}__{subtag}__{mat_key}"
        pbr_scene.add_geometry(merged, node_name=node_name, geom_name=node_name)
        total_v += len(merged.vertices)
        total_f += len(merged.faces)

    return pbr_scene, total_v, total_f, node_idx


def _export_trimesh_formats(scene: trimesh.Scene, stem_path: Path):
    """Export combined trimesh.Scene cleanly into .glb, .obj (+.mtl), and .stl."""
    scene.export(str(stem_path.with_suffix(".glb")))
    scene.export(str(stem_path.with_suffix(".obj")))
    meshes = scene.dump()
    if meshes:
        combined = trimesh.util.concatenate(meshes)
        combined.export(str(stem_path.with_suffix(".stl")))


def _assemble_in_solidworks(sw, part_paths: list[Path], out_asm: Path, out_step: Path):
    """Preload component .SLDPRT files, build native .SLDASM at plant origin, and export .STEP."""
    import pythoncom
    import win32com.client

    asm_tpl = r"C:\ProgramData\SolidWorks\SOLIDWORKS 2025\templates\Assembly.asmdot"
    if not Path(asm_tpl).exists():
        asm_tpl = sw.GetUserPreferenceStringValue(9)

    open_docs = []
    for pp in part_paths:
        err = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        warn = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        d = sw.OpenDoc6(str(pp), 1, 1, "", err, warn)
        if d:
            open_docs.append(d)

    asm = sw.NewDocument(asm_tpl, 0, 0, 0)
    if not asm:
        raise RuntimeError(f"Failed creating SolidWorks assembly: {out_asm}")

    for pp in part_paths:
        asm.AddComponent4(str(pp), "", 0.0, 0.0, 0.0)

    try:
        asm.ForceRebuild3(False)
    except Exception:
        pass

    for fpath in (out_asm, out_step):
        if fpath.exists():
            try:
                fpath.unlink()
            except OSError:
                pass
        asm.SaveAs3(str(fpath), 0, 2)

    try:
        t_attr = getattr(asm, "GetTitle", "")
        sw.CloseDoc(t_attr() if callable(t_attr) else str(t_attr))
    except Exception:
        pass

    for d in open_docs:
        try:
            t_attr = getattr(d, "GetTitle", "")
            sw.CloseDoc(t_attr() if callable(t_attr) else str(t_attr))
        except Exception:
            pass


def export_plant_assembly(
    sw,
    plant_spec: dict[str, Any],
    plant_dir: Path,
    force: bool = False,
) -> dict[str, Any]:
    """Build Complete and Half-Cut views of a full multi-unit CT-II plant in SolidWorks 2025.

    Expected keys in plant_spec:
      - slug: str (e.g. 'CT2_Plant01_Crude_Refining_Complex')
      - title: str
      - exam_part: str
      - shared_units: list[(unit_id, builder_fn)]
      - sectioned_units: list[(unit_id, builder_fn(ctx, half_cut))]
      - units_meta: list[dict]
      - flow_paths: list[dict]
    """
    t0 = time.perf_counter()
    plant_dir.mkdir(parents=True, exist_ok=True)
    parts_dir = plant_dir / "components"
    parts_dir.mkdir(parents=True, exist_ok=True)

    slug = plant_spec["slug"]
    unit_glbs_complete: list[tuple[str, Path, dict[str, Any]]] = []
    unit_glbs_halfcut: list[tuple[str, Path, dict[str, Any]]] = []
    part_paths_complete: list[Path] = []
    part_paths_halfcut: list[Path] = []
    unit_records: dict[str, Any] = {}

    def _build_one_unit(unit_id: str, variant_tag: str, fn_call: Callable[[CT2PlantContext], None]) -> tuple[Path, Path, dict[str, Any]]:
        stem = f"{unit_id}_{variant_tag}" if variant_tag else unit_id
        prt = parts_dir / f"{stem}.SLDPRT"
        stp = parts_dir / f"{stem}.STEP"
        glb = parts_dir / f"{stem}.glb"
        ldg_file = parts_dir / f"{stem}_ledger.json"

        if not force and prt.exists() and stp.exists() and glb.exists() and ldg_file.exists():
            info = json.loads(ldg_file.read_text(encoding="utf-8"))
            print(f"  [SKIP CACHED] {stem} ({info.get('bodies', '?')} bodies, {info.get('faces', '?')} faces)")
            return prt, glb, info

        ctx = CT2PlantContext(sw, stem[:12])
        fn_call(ctx)
        ledger = list(ctx.body_ledger)
        ctx.save_part(str(prt), step_path=str(stp), close_doc=True)
        sc, verts, faces, nodes = convert_step_to_pbr_scene_fast(
            str(stp), unit_id, ledger, tol_linear=15.0, tol_angular=0.35
        )
        sc.export(str(glb))
        b = sc.bounds
        bbox = [float(b[0][0]), float(b[0][1]), float(b[0][2]), float(b[1][0]), float(b[1][1]), float(b[1][2])] if b is not None else [0, 0, 0, 0, 0, 0]
        info_disk = {
            "unit_id": unit_id,
            "stem": stem,
            "sldprt": str(prt),
            "step": str(stp),
            "glb": str(glb),
            "bodies": len(ledger),
            "vertices": int(verts),
            "faces": int(faces),
            "nodes": int(nodes),
            "bbox": bbox,
            "body_ledger": ledger,
        }
        ldg_file.write_text(json.dumps(info_disk, indent=2), encoding="utf-8")
        info_manifest = {k: v for k, v in info_disk.items() if k != "body_ledger"}
        print(f"  [SW B-REP] {stem}: {len(ledger)} bodies | {verts} verts | {faces} faces")
        return prt, glb, info_manifest

    # 1. Shared units (built once, used in both Complete & Half-Cut assemblies)
    for uid, fn in plant_spec["shared_units"]:
        prt, glb, info = _build_one_unit(uid, "Shared", fn)
        part_paths_complete.append(prt)
        part_paths_halfcut.append(prt)
        unit_glbs_complete.append((uid, glb, info))
        unit_glbs_halfcut.append((uid, glb, info))
        unit_records[f"{uid}_Shared"] = {k: v for k, v in info.items() if k != "body_ledger"}

    # 2. Sectionable process units (built in BOTH Complete and Half-Cut)
    for uid, fn in plant_spec["sectioned_units"]:
        prt_c, glb_c, info_c = _build_one_unit(uid, "Complete", lambda c, f=fn: f(c, False))
        prt_h, glb_h, info_h = _build_one_unit(uid, "HalfCut", lambda c, f=fn: f(c, True))
        part_paths_complete.append(prt_c)
        part_paths_halfcut.append(prt_h)
        unit_glbs_complete.append((uid, glb_c, info_c))
        unit_glbs_halfcut.append((uid, glb_h, info_h))
        unit_records[f"{uid}_Complete"] = {k: v for k, v in info_c.items() if k != "body_ledger"}
        unit_records[f"{uid}_HalfCut"] = {k: v for k, v in info_h.items() if k != "body_ledger"}

    # 3. Assemble native .SLDASM + .STEP and merge PBR .GLB / .OBJ / .STL for BOTH modes
    modes_summary: dict[str, Any] = {}
    for mode_label, p_list, glb_list in [
        ("Complete", part_paths_complete, unit_glbs_complete),
        ("HalfCut", part_paths_halfcut, unit_glbs_halfcut),
    ]:
        asm_stem = plant_dir / f"{slug}_{mode_label}"
        asm_path = asm_stem.with_suffix(".SLDASM")
        stp_path = asm_stem.with_suffix(".STEP")
        _assemble_in_solidworks(sw, p_list, asm_path, stp_path)
        modes_summary[mode_label] = _merge_unit_glbs_into_mode(
            asm_stem, asm_path, stp_path, glb_list, mode_label
        )

    conn_audit = audit_plant_connectivity(plant_spec)
    manifest = {
        "slug": slug,
        "title": plant_spec["title"],
        "exam_part": plant_spec["exam_part"],
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "scale_meta": plant_spec.get("scale_meta", {"scale": "1:1 meters", "operator_height_m": 1.75, "grid_step_m": 5.0}),
        "modes": modes_summary,
        "units_meta": plant_spec["units_meta"],
        "flow_paths": plant_spec["flow_paths"],
        "labels_3d": plant_spec.get("labels_3d", []),
        "connectivity_audit": conn_audit,
        "unit_records": unit_records,
    }
    mpath = plant_dir / "plant_manifest.json"
    mpath.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


class MockPlantContext(CT2PlantContext):
    """Lightweight geometry/connectivity tracker implementing CT2PlantContext without SolidWorks COM."""

    def __init__(self, part_name: str = "MockUnit"):
        self.sw = None
        self.part_name = part_name
        self.body_ledger = []
        self.equipment_boxes: dict[str, list[float]] = {}
        self.pipe_records: list[dict[str, Any]] = []

    def _rec(self, mat: str, subtag: str, bb: list[float]):
        self.body_ledger.append({"body_name": f"B_{len(self.body_ledger)+1}", "material": mat, "subtag": subtag, "bbox": bb})

    def box(self, x1, y1, z1, x2, y2, z2, mat, subtag):
        self._rec(mat, subtag, [min(x1, x2), min(y1, y2), min(z1, z2), max(x1, x2), max(y1, y2), max(z1, z2)])

    def cyl_y(self, cx, cz, r, y1, y2, mat, subtag, r_in=0.0):
        self._rec(mat, subtag, [cx - r, min(y1, y2), cz - r, cx + r, max(y1, y2), cz + r])

    def cyl_x(self, cy, cz, r, x1, x2, mat, subtag, r_in=0.0):
        self._rec(mat, subtag, [min(x1, x2), cy - r, cz - r, max(x1, x2), cy + r, cz + r])

    def cyl_z(self, cx, cy, r, z1, z2, mat, subtag, r_in=0.0):
        self._rec(mat, subtag, [cx - r, cy - r, min(z1, z2), cx + r, cy + r, max(z1, z2)])

    def prism_y(self, pts_xz, y1, y2, mat, subtag):
        xs = [p[0] for p in pts_xz]
        zs = [p[1] for p in pts_xz]
        self._rec(mat, subtag, [min(xs), min(y1, y2), min(zs), max(xs), max(y1, y2), max(zs)])

    def prism_x(self, pts_zy, x1, x2, mat, subtag):
        zs = [p[0] for p in pts_zy]
        ys = [p[1] for p in pts_zy]
        self._rec(mat, subtag, [min(x1, x2), min(ys), min(zs), max(x1, x2), max(ys), max(zs)])

    def prism_z(self, pts_xy, z1, z2, mat, subtag):
        xs = [p[0] for p in pts_xy]
        ys = [p[1] for p in pts_xy]
        self._rec(mat, subtag, [min(xs), min(ys), min(z1, z2), max(xs), max(ys), max(z1, z2)])

    def asme_2to1_head_y(self, cx, cz, y_tan, r_vessel, head_dir=1, mat="SS316L_POLISHED", subtag="Head"):
        h = r_vessel / 2.0
        self._rec(mat, subtag, [cx - r_vessel, min(y_tan, y_tan + head_dir * h), cz - r_vessel, cx + r_vessel, max(y_tan, y_tan + head_dir * h), cz + r_vessel])

    def asme_hemispherical_head_x(self, cy, cz, x_tan, r_vessel, head_dir=1, mat="SS316L_POLISHED", subtag="Head"):
        h = r_vessel * 0.85
        self._rec(mat, subtag, [min(x_tan, x_tan + head_dir * h), cy - r_vessel, cz - r_vessel, max(x_tan, x_tan + head_dir * h), cy + r_vessel, cz + r_vessel])

    def ibeam_y(self, cx, cz, y1, y2, depth=0.3, width=0.14, tw=0.01, tf=0.015, mat="STRUCTURAL_SLATE_IS800", subtag="ISMB"):
        self.box(cx - width / 2, y1, cz - depth / 2, cx + width / 2, y2, cz + depth / 2, mat, subtag)

    def ibeam_x(self, cy_top, cz, x1, x2, depth=0.3, width=0.14, tw=0.01, tf=0.015, mat="STRUCTURAL_SLATE_IS800", subtag="ISMB"):
        self.box(x1, cy_top - depth, cz - width / 2, x2, cy_top, cz + width / 2, mat, subtag)

    def ibeam_z(self, cx, cy_top, z1, z2, depth=0.3, width=0.14, tw=0.01, tf=0.015, mat="STRUCTURAL_SLATE_IS800", subtag="ISMB"):
        self.box(cx - width / 2, cy_top - depth, z1, cx + width / 2, cy_top, z2, mat, subtag)

    def flange_y(self, cx, cz, y_face, r_pipe, r_flange, thickness=0.08, neck_dir=1, n_bolts=4, mat="FLANGE_FORGED_SS", subtag="Flange"):
        self.cyl_y(cx, cz, r_flange, y_face, y_face + neck_dir * thickness, mat, subtag)

    def flange_x(self, cy, cz, x_face, r_pipe, r_flange, thickness=0.08, n_bolts=4, mat="FLANGE_FORGED_SS", subtag="Flange"):
        self.cyl_x(cy, cz, r_flange, x_face - thickness / 2, x_face + thickness / 2, mat, subtag)

    def flange_z(self, cx, cy, z_face, r_pipe, r_flange, thickness=0.08, n_bolts=4, mat="FLANGE_FORGED_SS", subtag="Flange"):
        self.cyl_z(cx, cy, r_flange, z_face - thickness / 2, z_face + thickness / 2, mat, subtag)

    def industrial_valve_x(self, cx, cy, cz, r_pipe, mat_body="FLANGE_FORGED_SS", mat_wheel="SAFETY_RED_VALVE", subtag="Valve"):
        self.cyl_x(cy, cz, r_pipe * 1.4, cx - r_pipe * 1.7, cx + r_pipe * 1.7, mat_body, subtag)

    def industrial_valve_y(self, cx, cy, cz, r_pipe, mat_body="FLANGE_FORGED_SS", mat_wheel="SAFETY_RED_VALVE", subtag="Valve"):
        self.cyl_y(cx, cz, r_pipe * 1.4, cy - r_pipe * 1.7, cy + r_pipe * 1.7, mat_body, subtag)


def _point_to_bbox_dist(pt: tuple[float, float, float], bb: list[float]) -> float:
    x, y, z = pt
    dx = max(bb[0] - x, 0.0, x - bb[3])
    dy = max(bb[1] - y, 0.0, y - bb[4])
    dz = max(bb[2] - z, 0.0, z - bb[5])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _point_to_segment_dist(pt: tuple[float, float, float], a: list[float], b: list[float]) -> float:
    px, py, pz = pt
    vx, vy, vz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    L2 = vx * vx + vy * vy + vz * vz
    if L2 < 1e-10:
        return math.sqrt((px - a[0]) ** 2 + (py - a[1]) ** 2 + (pz - a[2]) ** 2)
    t = max(0.0, min(1.0, ((px - a[0]) * vx + (py - a[1]) * vy + (pz - a[2]) * vz) / L2))
    cx, cy, cz = a[0] + t * vx, a[1] + t * vy, a[2] + t * vz
    return math.sqrt((px - cx) ** 2 + (py - cy) ** 2 + (pz - cz) ** 2)


def audit_plant_connectivity(plant_spec: dict[str, Any], max_gap_m: float = 0.65) -> dict[str, Any]:
    """Run full pure-Python 3D pipe-to-equipment connectivity validation with zero SolidWorks dependency."""
    mock = MockPlantContext(plant_spec["slug"])
    for _, fn in plant_spec["shared_units"]:
        fn(mock)
    for _, fn in plant_spec["sectioned_units"]:
        fn(mock, False)

    boxes = mock.equipment_boxes
    pipes = mock.pipe_records
    errors: list[str] = []
    connected_tags: set[str] = set()

    for idx_pr, pr in enumerate(pipes):
        wps = pr["waypoints"]
        for i in range(len(wps) - 1):
            a, b = wps[i], wps[i + 1]
            axes = sum(1 for d in (abs(b[0] - a[0]), abs(b[1] - a[1]), abs(b[2] - a[2])) if d > 1e-4)
            if axes != 1:
                errors.append(f"Pipe {pr['subtag']} non-orthogonal segment {a} -> {b}")

        for role, pt, tag in [("from", tuple(wps[0]), pr.get("from_tag", "")), ("to", tuple(wps[-1]), pr.get("to_tag", ""))]:
            if tag.startswith("BL_"):
                continue
            if not tag:
                errors.append(f"Pipe {pr['subtag']} missing explicit {role}_tag")
                continue
            if tag.startswith("HDR_"):
                best_hd = min(
                    (
                        _point_to_segment_dist(pt, owps[j], owps[j + 1])
                        for j_pr, opr in enumerate(pipes)
                        if j_pr != idx_pr
                        for owps in [opr["waypoints"]]
                        for j in range(len(owps) - 1)
                    ),
                    default=1e9,
                )
                if best_hd > max_gap_m:
                    errors.append(f"Pipe {pr['subtag']} {role} header tap {pt} is {best_hd:.2f} m (> {max_gap_m} m) from any pipe")
                continue
            if tag not in boxes:
                errors.append(f"Pipe {pr['subtag']} references unregistered {role}_tag '{tag}'")
                continue
            d = _point_to_bbox_dist(pt, boxes[tag])
            if d > max_gap_m:
                errors.append(f"Pipe {pr['subtag']} {role} endpoint {pt} is {d:.2f} m (> {max_gap_m} m) from '{tag}' bbox {boxes[tag]}")
            else:
                connected_tags.add(tag)

    orphans = sorted(set(boxes.keys()) - connected_tags)
    if orphans:
        errors.append(f"Orphaned unpiped equipment units: {orphans}")

    return {
        "slug": plant_spec["slug"],
        "equipment_count": len(boxes),
        "pipe_count": len(pipes),
        "connected_equipment_count": len(connected_tags),
        "orphan_count": len(orphans),
        "orphans": orphans,
        "errors": errors,
        "passed": len(errors) == 0,
    }


def _merge_unit_glbs_into_mode(
    asm_stem: Path,
    asm_path: Path,
    stp_path: Path,
    glb_list: list[tuple[str, Path, dict[str, Any]]],
    mode_label: str,
) -> dict[str, Any]:
    """Merge component .glb files into plant .glb, .obj/.mtl, and .stl exports."""
    master_sc = trimesh.Scene()
    tot_b, tot_v, tot_f = 0, 0, 0
    for uid, u_glb, u_info in glb_list:
        tot_b += int(u_info["bodies"])
        tot_v += int(u_info["vertices"])
        tot_f += int(u_info["faces"])
        sc_u = trimesh.load(str(u_glb), force="scene")
        for nname in sc_u.graph.nodes_geometry:
            xf, gkey = sc_u.graph[nname]
            g = sc_u.geometry[gkey].copy()
            g.apply_transform(xf)
            master_sc.add_geometry(g, node_name=f"{uid}__{nname}")

    _export_trimesh_formats(master_sc, asm_stem)
    rec = {
        "sldasm": str(asm_path),
        "step": str(stp_path),
        "glb": str(asm_stem.with_suffix(".glb")),
        "obj": str(asm_stem.with_suffix(".obj")),
        "mtl": str(asm_stem.with_suffix(".mtl")),
        "stl": str(asm_stem.with_suffix(".stl")),
        "sldasm_bytes": asm_path.stat().st_size if asm_path.exists() else 0,
        "step_bytes": stp_path.stat().st_size if stp_path.exists() else 0,
        "glb_bytes": asm_stem.with_suffix(".glb").stat().st_size,
        "obj_bytes": asm_stem.with_suffix(".obj").stat().st_size,
        "stl_bytes": asm_stem.with_suffix(".stl").stat().st_size if asm_stem.with_suffix(".stl").exists() else 0,
        "bodies": tot_b,
        "vertices": tot_v,
        "faces": tot_f,
    }
    print(
        f"  [ASSEMBLY {mode_label}] {asm_path.name} -> {tot_b} bodies, "
        f"{tot_f} faces, {rec['glb_bytes'] / 1e6:.2f} MB GLB"
    )
    return rec


def _recover_ledger_from_glb(glb_path: Path) -> list[dict[str, Any]]:
    """Recover per-body bounding box + material/subtag entries from an existing component GLB."""
    sc_old = trimesh.load(str(glb_path), force="scene")
    recovered: list[dict[str, Any]] = []
    for nname in sc_old.graph.nodes_geometry:
        xf, gkey = sc_old.graph[nname]
        g = sc_old.geometry[gkey].copy()
        g.apply_transform(xf)
        try:
            g.merge_vertices()
        except Exception:
            pass
        parts = str(nname).split("__")
        if len(parts) >= 3:
            subtag, mat_key = parts[-2], parts[-1]
        else:
            subtag, mat_key = "SolidBody", "SS316L_POLISHED"
        try:
            subs = g.split(only_watertight=False)
        except Exception:
            subs = [g]
        for sub in subs:
            b = sub.bounds
            if b is None:
                continue
            recovered.append({
                "material": mat_key,
                "subtag": subtag,
                "bbox": [
                    float(b[0][0]), float(b[0][1]), float(b[0][2]),
                    float(b[1][0]), float(b[1][1]), float(b[1][2]),
                ],
            })
    return recovered


def repack_plant_meshes_from_step(
    plant_spec: dict[str, Any],
    plant_dir: Path,
    tol_linear: float = 15.0,
    tol_angular: float = 0.35,
) -> dict[str, Any]:
    """Re-tessellate existing SolidWorks STEP files cleanly without relaunching SolidWorks."""
    t0 = time.perf_counter()
    parts_dir = plant_dir / "components"
    slug = plant_spec["slug"]

    unit_glbs_complete: list[tuple[str, Path, dict[str, Any]]] = []
    unit_glbs_halfcut: list[tuple[str, Path, dict[str, Any]]] = []
    unit_records: dict[str, Any] = {}

    def _repack_one(uid: str, variant_tag: str) -> tuple[Path, dict[str, Any]]:
        stem = f"{uid}_{variant_tag}"
        prt = parts_dir / f"{stem}.SLDPRT"
        stp = parts_dir / f"{stem}.STEP"
        glb = parts_dir / f"{stem}.glb"
        ldg_file = parts_dir / f"{stem}_ledger.json"

        old_info = json.loads(ldg_file.read_text(encoding="utf-8")) if ldg_file.exists() else {}
        ledger = old_info.get("body_ledger")
        if not ledger and glb.exists():
            ledger = _recover_ledger_from_glb(glb)
        ledger = ledger or []

        sc, verts, faces, nodes = convert_step_to_pbr_scene_fast(
            str(stp), uid, ledger, tol_linear=tol_linear, tol_angular=tol_angular
        )
        sc.export(str(glb))
        b = sc.bounds
        bbox = [float(b[0][0]), float(b[0][1]), float(b[0][2]), float(b[1][0]), float(b[1][1]), float(b[1][2])] if b is not None else [0, 0, 0, 0, 0, 0]
        bodies_count = int(old_info.get("bodies") or len(ledger))
        info_disk = {
            "unit_id": uid,
            "stem": stem,
            "sldprt": str(prt),
            "step": str(stp),
            "glb": str(glb),
            "bodies": bodies_count,
            "vertices": int(verts),
            "faces": int(faces),
            "nodes": int(nodes),
            "bbox": bbox,
            "body_ledger": ledger,
        }
        ldg_file.write_text(json.dumps(info_disk, indent=2), encoding="utf-8")
        info_manifest = {k: v for k, v in info_disk.items() if k != "body_ledger"}
        print(f"  [REPACK] {stem}: {bodies_count} bodies | {verts} verts | {faces} faces | {glb.stat().st_size / 1e6:.2f} MB")
        return glb, info_manifest

    for uid, _ in plant_spec["shared_units"]:
        glb, info = _repack_one(uid, "Shared")
        unit_glbs_complete.append((uid, glb, info))
        unit_glbs_halfcut.append((uid, glb, info))
        unit_records[f"{uid}_Shared"] = info

    for uid, _ in plant_spec["sectioned_units"]:
        glb_c, info_c = _repack_one(uid, "Complete")
        glb_h, info_h = _repack_one(uid, "HalfCut")
        unit_glbs_complete.append((uid, glb_c, info_c))
        unit_glbs_halfcut.append((uid, glb_h, info_h))
        unit_records[f"{uid}_Complete"] = info_c
        unit_records[f"{uid}_HalfCut"] = info_h

    modes_summary: dict[str, Any] = {}
    for mode_label, glb_list in [
        ("Complete", unit_glbs_complete),
        ("HalfCut", unit_glbs_halfcut),
    ]:
        asm_stem = plant_dir / f"{slug}_{mode_label}"
        modes_summary[mode_label] = _merge_unit_glbs_into_mode(
            asm_stem,
            asm_stem.with_suffix(".SLDASM"),
            asm_stem.with_suffix(".STEP"),
            glb_list,
            mode_label,
        )

    manifest = {
        "slug": slug,
        "title": plant_spec["title"],
        "exam_part": plant_spec["exam_part"],
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "scale_meta": plant_spec.get("scale_meta", {"scale": "1:1 meters", "operator_height_m": 1.75, "grid_step_m": 5.0}),
        "modes": modes_summary,
        "units_meta": plant_spec["units_meta"],
        "flow_paths": plant_spec["flow_paths"],
        "labels_3d": plant_spec.get("labels_3d", []),
        "connectivity_audit": audit_plant_connectivity(plant_spec),
        "unit_records": unit_records,
    }
    (plant_dir / "plant_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
