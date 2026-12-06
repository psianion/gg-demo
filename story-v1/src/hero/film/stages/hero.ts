import * as THREE from 'three';

// THE HERO'S FRAMING (hero doc §2, §3, §7): the authored comp and the camera fitted to it, for a window. The kit
// island's own view starts from it (stage/camera.ts, Stage.tsx), and the homepage rests the island against it
// (Home.tsx, HERO_REST).

const DEG = Math.PI / 180;

// ---- the shot (hero §2, §3) -------------------------------------------------------
export const ISLAND_RX = 2.6; // half-extents, world units (~5.2 x 3.6 island)
export const ISLAND_RZ = 1.8;
export const HERO_FOV = 32; // FIXED — no FOV tweens ever (motion §10)

// DECISION (P4c, supersedes hero doc §3's "azimuth −18°" — ledgered as a FINDINGS row
// flagged for the P5 ★ review, never only a check pin): the doc wants BOTH −18° and
// §2's diagonal (graphite lower-left). With the shipped seam architecture those are
// mutually exclusive: the seam is a world-x PLANE shared by identity across the
// trilayer, the island drop shadow and the rigs, so its on-screen tilt is set by the
// camera azimuth alone — at −18° the diagonal flips (graphite upper-left; the first
// P4 build shipped −18 and the verify round measured exactly that). The free variable
// §2 names, "its long axis rotated", tilts only the ELLIPSE: rotating the card alone
// breaks the baked path's registration with the staged goblin, and rotating the whole
// staging group moves every prop through the fixed world-x cut, un-deriving the seam
// staging, the caster throw math and the third-lines. +18° delivers the doc's stated
// OUTCOME (the diagonal is the thing §2 argues for) with the architecture as built.
// The two shot angles live in ../heroView.ts — a leaf with no imports.
import { HERO_AZ, HERO_ELEV } from '../heroView.ts';
// G6 — 24° → 18°, and it is the CAMERA that moves because the camera is what was wrong.
//
// The gate is the angle between his face plane and the him→camera ray, band 40–48°. The
// face normal is identical at all four breakpoints; the readings were not (35.1 / 35.9 /
// 37.0 portrait against 47.5 landscape), so the 12.4° spread was never the pose — it was
// this constant plus heroFraming's own `look` walk. §3.4 forbids rotating HIM ("Root
// stays 1.60… no fallback stage") and says nothing about the portrait azimuth, so this is
// the one free variable, and the previous round tabled exactly this remedy and did not
// take it. Swept against the live gate:
//
//   24° → 35.1 / 35.9 / 37.0 / 47.5   (three fails, the shipped reading)
//   21° → 38.1 / 38.8 / 40.0 / 47.5   (two fails)
//   19° → 40.0 / 40.8 / 41.9 / 47.5   (passes, on the boundary)
//   18° → 41.0 / 41.8 / 42.9 / 47.5   (passes; span 41.0–47.5, centred on 44.25)
//
// 18° centres all four in the band instead of clearing it by a rounding error. §2's
// "the seam re-aims steeper, portrait" survives where it is actually authored — the
// portrait comp (COMP.frac 0.92, the cy sink) is untouched, and that is what re-aims the
// composition; the azimuth was carrying an intent the comp already delivers.
export const HERO_AZ_PORTRAIT = 18 * DEG;

// The authored comp (hero §2, §7) — the numbers the camera solve is fitted to, by
// projection, not approximation. Fractions of the viewport; centre = the island's
// world origin on screen.
export const COMP = {
  frac: { landscape: 0.58, portrait: 0.92 }, // island share of viewport width
  // DECISION (P4d, FIX: wide-desktop dead paper — hero §7's spirit over §2's letter):
  // at ≥1800w the old 900px cap left ~28% of the frame as dead paper right of the
  // island. Rebalanced with BOTH knobs §7 allows: the cap rises to 1040px (the island
  // is the poster's subject, not a vignette) and the centre eases toward the frame's
  // middle as the cap bites (see compFor) — the leftover paper splits more evenly
  // while 1440×900 keeps the authored 58vw/0.46 comp untouched.
  maxPx: 1040,
  centerX: { landscape: 0.46, portrait: 0.5 }, // authored: shifted left so the goblin
  // lands the left third-line and the lantern the right (hero §2's diagonal pair)
  // Landscape centre y is the doc's 54vh. Portrait SUPERSEDES the doc's 48vh (P4c,
  // ledgered): at 48vh the brand block (72vw wordmark at 9vh + tagline + meta) lands
  // on the island's far grass at tablet portrait and the bottom 40% of the frame is
  // empty paper — the island drops so the type owns the top paper field and the
  // island the lower body of the page.
  centerY: { landscape: 0.54, portrait: 0.56 },
};

// Where the kit island comes to rest against the authored comp: how far right, as a share of the
// window's width, and at what size. Right of 0 and size of 1 for the film; the single-hero page
// (Home.tsx) sets them, so its words have the left of the window and the island and its sky still
// fit the right. The stage turns its lens to this as the paint crosses (Stage.tsx), rather than
// moving the look: the kit view and its way in orbit the look, so a look off the island would
// swing it about.
//
// `down` lowers it, as a share of the window's height, and `fit`, while set, is asked for all three
// on every frame with the canvas size about to be drawn: the homepage's way into the story (Home.tsx)
// glides the island from its columns to the film's framing while the canvas changes size under it.
// `seen` is where the stage last framed the island before any of this, for the canvas size it drew
// (w, h): its centre (x, y) and its reach (r) in the lens's own units, -1 to 1 across the canvas.
export const HERO_REST: {
  right: number;
  size: number;
  down: number;
  fit: null | ((width: number, height: number) => void);
  seen: { w: number; h: number; x: number; y: number; r: number };
} = {
  right: 0,
  size: 1,
  down: 0,
  fit: null,
  seen: { w: 0, h: 0, x: 0, y: 0, r: 0 },
};

// P4d (FIX: rendered extent): the island RENDERS wider than its rim solve — the
// strata lip (r 1.012), roughen bumps, the rim mark's jitter and stroke overshoot
// add ~4.5% to the projected rim span (measured live at 768×895: 94vw rendered
// against a 92vw rim solve, 8px from the viewport edge). The margin rule is
// absolute, so portrait caps the RIM frac such that rim × RIM_OVERHANG honours
// both the 92vw share and the drawn page margin with air.
export const RIM_OVERHANG = 1.045;

// P4e (FIX: P4d-T3): the island's rendered extent BELOW its centre — strata keel plus
// the trailing roots — as a fraction of its rendered width. Measured live: 0.423 at
// 1440×900 (353px under an 835px span, taken at 0.43 for the roughen swing) and 0.448
// at 768×917 — the portrait lens's steeper +24° azimuth projects the roots deeper, so
// the two aspects carry their own measured number. The bottom rule (hero §2 "nothing
// touches the viewport edge" + direction §6's absolute margin) solves with this at
// EVERY aspect; the raw 1040 cap ran the roots off the bottom of 1920×917 (an
// ordinary 1080p screen with browser chrome).
export const BELOW_FRAC = { landscape: 0.43, portrait: 0.465 };
// the painted pine's tip above the island centre, same units — the tallest rendered
// content (its drawn zigzag tip stroke included), so clearing it clears the rim and
// every crown by construction. MEASURED at the portrait lens, not modelled: the old
// analytic 0.336 was ~60px short at 768×917 (the +24° azimuth and the framing
// solve's look-walk both lift the tip); the walk measured 0.442 of the rim span.
const PINE_TIP = 0.45;

/** The authored comp for a viewport — frac/centre the camera solve is fitted to.
 * Portrait caps the island's 92vw RENDERED extent (rim × RIM_OVERHANG) so nothing
 * of the island — feather, lip, outboard marks — crosses the drawn page margin
 * (direction §6's absolute rule: margin clamp(18px, 2.6vw, 36px) + breathing room). */
export function compFor(width: number, height: number) {
  const portrait = width / Math.max(1, height) < 1;
  const margin = Math.min(36, Math.max(18, 0.026 * width));
  let frac: number;
  let cy = portrait ? COMP.centerY.portrait : COMP.centerY.landscape;
  if (portrait) {
    // aspect-aware solve (P4e generalises the P4d width<560 gate — the hole P4d-T4
    // fell through: at 768 the painted pine grew into the wordmark). The brand block
    // stacks in px from 9vh while the island's extents are width-driven, so the
    // island SINKS until the pine tip clears the type with air, and SHRINKS when the
    // window is too short to also keep the keel + roots off the bottom margin (the
    // flat 0.64 centre cap this replaces ran the island off the page instead).
    const wordmarkH = Math.min(0.72 * width, 420) * (490 / 800);
    const typeBottomPx = 0.09 * height + wordmarkH + 56; // + tagline & meta rows
    frac = Math.min(
      COMP.frac.portrait / RIM_OVERHANG,
      (width - 2 * (margin + 4)) / width / RIM_OVERHANG,
      (height - typeBottomPx - 24 - margin - 8) / ((PINE_TIP + BELOW_FRAC.portrait) * width),
    );
    cy = Math.max(cy, (typeBottomPx + 24 + PINE_TIP * frac * width) / height);
    cy = Math.min(cy, (height - margin - 8 - BELOW_FRAC.portrait * frac * width) / height);
  } else {
    frac = Math.min(
      COMP.frac.landscape,
      COMP.maxPx / width,
      // height-aware term (P4d-T3): short landscape windows pull the cap back down
      // so the rendered island — roots included — always clears the bottom margin;
      // 1440×900 (0.598 head-room) and 1920×1080 keep their authored/capped comps.
      (height * (1 - cy) - margin - 8) / (BELOW_FRAC.landscape * width),
    );
  }
  return {
    portrait,
    frac,
    // landscape centre eases toward the frame's middle as the px cap bites (the
    // COMP.maxPx decision above): 0.46 at the authored 58vw comp, recovering the
    // capped share, never past frame centre — 1440 is untouched, ~1920 lands ≈0.498
    // (measured: dead paper right of the rendered island 29.7% → 24.3%).
    cx: portrait
      ? COMP.centerX.portrait
      : Math.min(0.5, COMP.centerX.landscape + (COMP.frac.landscape - frac)),
    cy,
  };
}

// ---- framing (hero §2, §7) --------------------------------------------------------
//
// CONSCIOUSLY SUPERSEDES framing.ts. That contract holds the film's authored 42°
// horizontal field and pulls back inside a built set (MAX_PULLBACK sized to the
// tavern box). The hero is a poster on an open page: its lens is a fixed 32° tele
// (hero §3) and the comp REBALANCES per breakpoint — the island's on-screen share and
// centre are the authored quantities (COMP above), so the camera is FITTED to them by
// projecting the actual rim, iteratively, instead of trusting a small-angle formula
// (the P4 verify round measured the formula 3–5vw and 5vh off its own comments).
// No FOV tween exists here or ever will (motion §10).
export function heroFraming(width: number, height: number) {
  const aspect = width / Math.max(1, height);
  const { portrait, frac, cx, cy } = compFor(width, height);
  const az = portrait ? HERO_AZ_PORTRAIT : HERO_AZ;
  const hfov = 2 * Math.atan(Math.tan((HERO_FOV * DEG) / 2) * aspect);
  // seed distance from the rim ellipse's analytic projected half-width, then refine
  const halfW = Math.hypot(ISLAND_RX * Math.cos(az), ISLAND_RZ * Math.sin(az));
  let d = halfW / (frac * Math.tan(hfov / 2));
  const look = new THREE.Vector3();
  const cam = new THREE.PerspectiveCamera(HERO_FOV, aspect, 0.1, 200);
  const place = () => {
    cam.position
      .set(
        d * Math.cos(HERO_ELEV) * Math.sin(az),
        d * Math.sin(HERO_ELEV),
        -d * Math.cos(HERO_ELEV) * Math.cos(az),
      )
      .add(look);
    cam.lookAt(look);
    cam.updateMatrixWorld();
  };
  const pr = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z).project(cam);
  for (let i = 0; i < 6; i++) {
    place();
    // measured island width: the projected rim's screen extent
    let lo = Infinity;
    let hi = -Infinity;
    for (let a = 0; a < 48; a++) {
      const t = (a / 48) * Math.PI * 2;
      const v = pr(Math.cos(t) * ISLAND_RX, 0, Math.sin(t) * ISLAND_RZ);
      lo = Math.min(lo, v.x);
      hi = Math.max(hi, v.x);
    }
    d *= (hi - lo) / 2 / frac;
    place();
    // walk the look (camera rides along) until the island origin projects to (cx, cy)
    const c = pr(0, 0, 0);
    const right = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0);
    const up = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
    const viewH = 2 * cam.position.distanceTo(look) * Math.tan((HERO_FOV * DEG) / 2);
    const ex = (c.x + 1) / 2 - cx; // + = origin sits too far right
    const ey = (1 - c.y) / 2 - cy; // + = origin sits too low
    look.addScaledVector(right, ex * viewH * aspect).addScaledVector(up, -ey * viewH);
  }
  place();
  return { position: cam.position.clone(), look, d, portrait };
}
