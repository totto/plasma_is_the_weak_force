const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
        Header, Footer, AlignmentType, LevelFormat, ExternalHyperlink,
        HeadingLevel, BorderStyle, WidthType, ShadingType,
        PageNumber } = require("docx");

const NAVY = "1A3A5C";
const RED = "C62828";
const GREEN = "2E7D32";
const GRAY = "888888";
const font = "Arial";

function t(text, opts = {}) { return new TextRun({ text, font, size: 22, ...opts }); }
function tB(text, opts = {}) { return new TextRun({ text, font, size: 22, bold: true, ...opts }); }
function bodyP(text) { return new Paragraph({ spacing: { before: 80, after: 100 }, children: [t(text)] }); }
function spacer() { return new Paragraph({ spacing: { before: 40, after: 40 }, children: [t("")] }); }

const hBdr = { style: BorderStyle.SINGLE, color: NAVY, size: 1 };
const hBdrs = { top: hBdr, bottom: hBdr, left: hBdr, right: hBdr };
const hMar = { top: 60, left: 100, bottom: 60, right: 100 };

function hCell(text, w) {
  return new TableCell({ width: { size: w, type: WidthType.DXA }, borders: hBdrs,
    shading: { fill: NAVY, type: ShadingType.CLEAR }, margins: hMar,
    children: [new Paragraph({ children: [new TextRun({ text, font, bold: true, color: "FFFFFF", size: 20 })] })] });
}
function dCell(text, w, shade=false, bold=false) {
  return new TableCell({ width: { size: w, type: WidthType.DXA }, borders: hBdrs,
    shading: { fill: shade ? "F2F6FA" : "FFFFFF", type: ShadingType.CLEAR }, margins: hMar,
    children: [new Paragraph({ children: [new TextRun({ text, font, size: 20, bold })] })] });
}

const doc = new Document({
  styles: {
    default: { document: { run: { font, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 32, bold: true, font, color: NAVY },
        paragraph: { spacing: { before: 300, after: 160 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 26, bold: true, font, color: NAVY },
        paragraph: { spacing: { before: 220, after: 120 }, outlineLevel: 1 } },
    ]
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u2022",
        alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.",
        alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    ]
  },
  sections: [{
    properties: {
      page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 } }
    },
    footers: {
      default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
        children: [t("Page ", { size: 16 }), new TextRun({ children: [PageNumber.CURRENT], font, size: 16 })] })] })
    },
    children: [
      // ===== HEADER =====
      new Paragraph({ spacing: { before: 200, after: 60 }, alignment: AlignmentType.CENTER,
        children: [t("OPEN SCIENCE \u2022 NO RESTRICTIONS \u2022 ALL NATIONS WELCOME", { size: 18, color: GREEN, bold: true })] }),

      new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, color: NAVY, size: 6, space: 1 } },
        spacing: { before: 0, after: 200 }, children: [t("")] }),

      // ===== TITLE =====
      new Paragraph({ spacing: { before: 200, after: 80 }, alignment: AlignmentType.CENTER,
        children: [tB("Fano-Cycling RMP Protocol", { size: 44, color: NAVY })] }),
      new Paragraph({ spacing: { before: 0, after: 80 }, alignment: AlignmentType.CENTER,
        children: [tB("A Testable Prediction for Enhanced Tokamak Pedestal Pressure", { size: 26, color: NAVY })] }),
      new Paragraph({ spacing: { before: 0, after: 40 }, alignment: AlignmentType.CENTER,
        children: [t("Derived from algebraic geometry. Zero free parameters. One afternoon to test.", { size: 22, italics: true })] }),

      spacer(),
      new Paragraph({ spacing: { before: 80, after: 80 }, alignment: AlignmentType.CENTER,
        children: [t("Selina Stenberg \u2022 Merkabit Research Program \u2022 March 2026", { size: 20, color: GRAY })] }),
      new Paragraph({ spacing: { before: 40, after: 200 }, alignment: AlignmentType.CENTER,
        children: [t("Contact: github.com/selinaserephina-star", { size: 20, color: GRAY })] }),

      new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, color: NAVY, size: 6, space: 1 } },
        spacing: { before: 0, after: 200 }, children: [t("")] }),

      // ===== OPEN SCIENCE STATEMENT =====
      new Paragraph({
        border: {
          top: { style: BorderStyle.SINGLE, color: GREEN, size: 4, space: 6 },
          bottom: { style: BorderStyle.SINGLE, color: GREEN, size: 4, space: 6 },
          left: { style: BorderStyle.THICK, color: GREEN, size: 16, space: 6 },
          right: { style: BorderStyle.SINGLE, color: GREEN, size: 4, space: 6 },
        },
        shading: { fill: "F0FFF0", type: ShadingType.CLEAR },
        spacing: { before: 100, after: 200 }, indent: { left: 200, right: 200 },
        children: [tB("This protocol is released as open science with no restrictions. ", { color: GREEN }),
          t("Any research group, in any country, is free to test it, publish results, and build upon it. No permission is required. No licensing applies. The first team to confirm or falsify the prediction is invited to co-author the joint publication. Fusion is humanity\u2019s problem. The solution should belong to everyone.", { color: GREEN })]
      }),

      // ===== SECTION 1: THE PREDICTION =====
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [tB("1. The Prediction", { size: 32, color: NAVY })] }),

      bodyP("A specific RMP (Resonant Magnetic Perturbation) coil configuration, derived from the algebraic geometry of the Fano plane and E\u2086 Coxeter structure, is predicted to produce higher pedestal pressure than any static RMP configuration at the same coil current."),

      bodyP("The configuration has zero free parameters. Every number in the protocol below is derived from group theory, not fitted to data."),

      // ===== SECTION 2: THE PROTOCOL =====
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [tB("2. The 12-Step Coil Programming Protocol", { size: 32, color: NAVY })] }),

      bodyP("Requirements: Any tokamak with 3 rows of RMP coils capable of independent phase control (DIII-D, KSTAR, ASDEX Upgrade, MAST-U, EAST, or ITER)."),

      bodyP("Programme the RMP power supplies according to this lookup table. Each step lasts T_ELM/12, where T_ELM is the natural Type-I ELM period for the chosen discharge."),

      // THE LOOKUP TABLE
      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [1000, 2000, 2000, 1560, 1400, 1400],
        rows: [
          new TableRow({ children: [
            hCell("Step", 1000), hCell("Fano Triple", 2000), hCell("Orientation", 2000),
            hCell("Row 1 Phase", 1560), hCell("Row 2 Phase", 1400), hCell("Row 3 Phase", 1400)] }),
          new TableRow({ children: [dCell("1", 1000), dCell("(e\u2081, e\u2082, e\u2084)", 2000), dCell("Forward", 2000), dCell("0\u00B0", 1560), dCell("120\u00B0", 1400), dCell("240\u00B0", 1400)] }),
          new TableRow({ children: [dCell("2", 1000, true), dCell("(e\u2082, e\u2083, e\u2085)", 2000, true), dCell("Forward", 2000, true), dCell("0\u00B0", 1560, true), dCell("120\u00B0", 1400, true), dCell("240\u00B0", 1400, true)] }),
          new TableRow({ children: [dCell("3", 1000), dCell("(e\u2083, e\u2084, e\u2086)", 2000), dCell("Forward", 2000), dCell("0\u00B0", 1560), dCell("120\u00B0", 1400), dCell("240\u00B0", 1400)] }),
          new TableRow({ children: [dCell("4", 1000, true), dCell("(e\u2084, e\u2085, e\u2087)", 2000, true), dCell("Forward", 2000, true), dCell("0\u00B0", 1560, true), dCell("120\u00B0", 1400, true), dCell("240\u00B0", 1400, true)] }),
          new TableRow({ children: [dCell("5", 1000), dCell("(e\u2085, e\u2086, e\u2081)", 2000), dCell("Forward", 2000), dCell("0\u00B0", 1560), dCell("120\u00B0", 1400), dCell("240\u00B0", 1400)] }),
          new TableRow({ children: [dCell("6", 1000, true), dCell("(e\u2086, e\u2087, e\u2082)", 2000, true), dCell("Forward", 2000, true), dCell("0\u00B0", 1560, true), dCell("120\u00B0", 1400, true), dCell("240\u00B0", 1400, true)] }),
          // INVERSE HALF
          new TableRow({ children: [dCell("7", 1000), dCell("(e\u2082, e\u2081, e\u2084)", 2000), dCell("Inverse", 2000, false, true), dCell("0\u00B0", 1560), dCell("-120\u00B0", 1400), dCell("-240\u00B0", 1400)] }),
          new TableRow({ children: [dCell("8", 1000, true), dCell("(e\u2083, e\u2082, e\u2085)", 2000, true), dCell("Inverse", 2000, true, true), dCell("0\u00B0", 1560, true), dCell("-120\u00B0", 1400, true), dCell("-240\u00B0", 1400, true)] }),
          new TableRow({ children: [dCell("9", 1000), dCell("(e\u2084, e\u2083, e\u2086)", 2000), dCell("Inverse", 2000, false, true), dCell("0\u00B0", 1560), dCell("-120\u00B0", 1400), dCell("-240\u00B0", 1400)] }),
          new TableRow({ children: [dCell("10", 1000, true), dCell("(e\u2085, e\u2084, e\u2087)", 2000, true), dCell("Inverse", 2000, true, true), dCell("0\u00B0", 1560, true), dCell("-120\u00B0", 1400, true), dCell("-240\u00B0", 1400, true)] }),
          new TableRow({ children: [dCell("11", 1000), dCell("(e\u2086, e\u2085, e\u2081)", 2000), dCell("Inverse", 2000, false, true), dCell("0\u00B0", 1560), dCell("-120\u00B0", 1400), dCell("-240\u00B0", 1400)] }),
          new TableRow({ children: [dCell("12", 1000, true), dCell("(e\u2087, e\u2086, e\u2082)", 2000, true), dCell("Inverse", 2000, true, true), dCell("0\u00B0", 1560, true), dCell("-120\u00B0", 1400, true), dCell("-240\u00B0", 1400, true)] }),
        ]
      }),
      spacer(),

      bodyP("The three rows are phase-separated by 120\u00B0 (forward) or -120\u00B0 (inverse). The Fano triple determines which magnetic perturbation direction is active at each step. Steps 1\u20136 cycle through six of the seven Fano lines in forward orientation. Steps 7\u201312 cycle the same six lines in inverse orientation. The seventh line, (e\u2087, e\u2081, e\u2083), is the rest state \u2014 it carries zero energy in the simulation and serves as the geometric ground state between turnovers."),

      // ===== SECTION 3: KEY PARAMETERS =====
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [tB("3. Key Parameters", { size: 32, color: NAVY })] }),

      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [3120, 3120, 3120],
        rows: [
          new TableRow({ children: [hCell("Parameter", 3120), hCell("Value", 3120), hCell("Source", 3120)] }),
          new TableRow({ children: [dCell("Phase between rows", 3120), dCell("120\u00B0 (forward) / -120\u00B0 (inverse)", 3120), dCell("Three imaginary octonion directions at equal angles", 3120)] }),
          new TableRow({ children: [dCell("Step duration", 3120, true), dCell("T_ELM / 12", 3120, true), dCell("Coxeter number h(E\u2086) = 12", 3120, true)] }),
          new TableRow({ children: [dCell("Cycling frequency", 3120), dCell("12 / T_ELM", 3120), dCell("One full cycle per ELM period", 3120)] }),
          new TableRow({ children: [dCell("RMP amplitude", 3120, true), dCell("\u03B4B/B = 1/3 of static ELM suppression threshold", 3120, true), dCell("Level 1 cancellation fraction = 1/3", 3120, true)] }),
          new TableRow({ children: [dCell("Forward/inverse split", 3120), dCell("6 steps forward + 6 steps inverse", 3120), dCell("Charge conjugation symmetry on Fano plane", 3120)] }),
          new TableRow({ children: [dCell("Number of Fano lines", 3120, true), dCell("6 active + 1 rest", 3120, true), dCell("7 lines of Fano plane, 1 geometric ground state", 3120, true)] }),
          new TableRow({ children: [dCell("Free parameters", 3120), dCell("ZERO", 3120, false, true), dCell("Every value derived from E\u2086 Coxeter geometry", 3120)] }),
        ]
      }),

      // ===== SECTION 4: THE TEST =====
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [tB("4. The Test", { size: 32, color: NAVY })] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [tB("4.1 Minimal Test (1 hour)", { size: 26, color: NAVY })] }),

      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Establish a standard Type-I ELMy H-mode discharge")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Record baseline pedestal pressure (p_ped) and ELM frequency (f_ELM) for 50+ ELMs")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Apply static n=3 RMP at 120\u00B0 phase between rows. Record p_ped for 50+ ELMs")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Apply the 12-step Fano-cycling protocol (Table above) at the same total RMP current. Record p_ped for 50+ ELMs")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Compare: (a) baseline p_ped, (b) static 120\u00B0 p_ped, (c) Fano-cycling p_ped")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [tB("4.2 Expected Results", { size: 26, color: NAVY })] }),

      bodyP("The prediction is ordered: p_ped(Fano-cycling) > p_ped(static 120\u00B0) > p_ped(static 0\u00B0 or 180\u00B0) at the same RMP current."),

      bodyP("The static 120\u00B0 test alone is already novel \u2014 no published experiment has tested three-row RMP at exactly 120\u00B0 phase separation. Current practice uses 0\u00B0 (even parity) or 180\u00B0 (odd parity). If 120\u00B0 produces higher pedestal pressure than either, that is a result independent of the full Fano-cycling protocol."),

      // ===== SECTION 5: FALSIFICATION =====
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [tB("5. Falsification Criteria", { size: 32, color: NAVY })] }),

      new Paragraph({
        border: {
          top: { style: BorderStyle.SINGLE, color: RED, size: 4, space: 6 },
          bottom: { style: BorderStyle.SINGLE, color: RED, size: 4, space: 6 },
          left: { style: BorderStyle.THICK, color: RED, size: 16, space: 6 },
          right: { style: BorderStyle.SINGLE, color: RED, size: 4, space: 6 },
        },
        shading: { fill: "FFF5F5", type: ShadingType.CLEAR },
        spacing: { before: 100, after: 100 }, indent: { left: 200, right: 200 },
        children: [tB("Falsified by: ", { color: RED }),
          t("Static RMP at 0\u00B0 or 180\u00B0 producing equal or higher pedestal pressure than static 120\u00B0 at the same current, across 3+ discharges.", { color: RED })]
      }),

      new Paragraph({
        border: {
          top: { style: BorderStyle.SINGLE, color: RED, size: 4, space: 6 },
          bottom: { style: BorderStyle.SINGLE, color: RED, size: 4, space: 6 },
          left: { style: BorderStyle.THICK, color: RED, size: 16, space: 6 },
          right: { style: BorderStyle.SINGLE, color: RED, size: 4, space: 6 },
        },
        shading: { fill: "FFF5F5", type: ShadingType.CLEAR },
        spacing: { before: 100, after: 100 }, indent: { left: 200, right: 200 },
        children: [tB("Falsified by: ", { color: RED }),
          t("Fano-cycling producing equal or lower pedestal pressure than static 120\u00B0 at the same current, across 3+ discharges.", { color: RED })]
      }),

      bodyP("Either falsification kills a specific prediction cleanly. The underlying framework (Papers 17\u201319) makes additional testable predictions (pe_max/pe_min = 3, 12-step Coxeter staircase, 42%/58% transport split) that can be tested independently."),

      // ===== SECTION 6: EXISTING EVIDENCE =====
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [tB("6. Existing Evidence", { size: 32, color: NAVY })] }),

      bodyP("The framework has preliminary experimental contact from existing published data:"),

      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [1800, 1200, 2400, 1560, 2400],
        rows: [
          new TableRow({ children: [hCell("Machine", 1800), hCell("A", 1200), hCell("Signal", 2400), hCell("Ratio", 1560), hCell("Source", 2400)] }),
          new TableRow({ children: [dCell("ASDEX Upgrade", 1800), dCell("3.1", 1200), dCell("I_div transport ratio", 2400), dCell("3.15", 1560, false, true), dCell("This work (digitised)", 2400)] }),
          new TableRow({ children: [dCell("ASDEX Upgrade", 1800, true), dCell("3.1", 1200, true), dCell("q_out/q_in (IR therm.)", 2400, true), dCell("2.9", 1560, true, true), dCell("Silvagni thesis (published)", 2400, true)] }),
          new TableRow({ children: [dCell("DIII-D", 1800), dCell("3.1", 1200), dCell("Tile current ratio", 2400), dCell("~3", 1560, false, true), dCell("Knolker et al. 2018", 2400)] }),
          new TableRow({ children: [dCell("Pegasus", 1800, true), dCell("1.1", 1200, true), dCell("W_pre/W_post", 2400, true), dCell("2.93", 1560, true, true), dCell("This work (public data)", 2400, true)] }),
        ]
      }),
      spacer(),

      bodyP("Four independent measurements on three machines cluster within 5% of the predicted ratio of 3. The Pegasus result at aspect ratio A = 1.1 (the most extreme geometry in the world fleet) suggests the ratio is algebraic, not geometric."),

      // ===== SECTION 7: MATHEMATICAL BASIS =====
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [tB("7. Mathematical Basis (Summary)", { size: 32, color: NAVY })] }),

      bodyP("The protocol derives from:"),

      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [tB("The Fano plane: "), t("7 points, 7 lines, each line a triple. The automorphism group is PSL(2,7) = GL(3,2), the same group that governs the merkabit ternary architecture.")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [tB("Octonion multiplication: "), t("Each Fano line defines a quaternionic subalgebra where associativity holds. Crossing between lines generates the associator \u2014 the non-associative surplus.")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [tB("E\u2086 Coxeter structure: "), t("Coxeter number h = 12 determines the cycling period. The 24-cell spectral gap (1/3) determines the amplitude fraction.")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [tB("Charge conjugation: "), t("Forward and inverse Fano orientations correspond to matter and antimatter channels. The 6+6 split ensures both are activated equally.")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [tB("1000-cycle simulation: "), t("Perfect catalytic stability. Reservoir unchanged to machine precision. Gain = 62.7x at epsilon = 0.05. The geometry is never consumed.")] }),

      bodyP("Full derivation: Papers 17\u201319, Merkabit Research Series (preprints, March 2026). Code and simulation scripts are publicly available."),

      // ===== SECTION 8: APPLICABLE MACHINES =====
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [tB("8. Applicable Machines", { size: 32, color: NAVY })] }),

      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [1800, 1400, 1700, 1700, 2760],
        rows: [
          new TableRow({ children: [hCell("Machine", 1800), hCell("Country", 1400), hCell("RMP Rows", 1700), hCell("n=3 Capable", 1700), hCell("Contact", 2760)] }),
          new TableRow({ children: [dCell("KSTAR", 1800), dCell("South Korea", 1400), dCell("3 rows", 1700), dCell("Yes", 1700), dCell("Y.-S. Na, J.-K. Park", 2760)] }),
          new TableRow({ children: [dCell("DIII-D", 1800, true), dCell("USA", 1400, true), dCell("3 rows", 1700, true), dCell("Yes", 1700, true), dCell("T. Evans, E. Kolemen", 2760, true)] }),
          new TableRow({ children: [dCell("ASDEX Upgrade", 1800), dCell("Germany", 1400), dCell("2 rows (B-coils)", 1700), dCell("Partial", 1700), dCell("IPP Garching", 2760)] }),
          new TableRow({ children: [dCell("MAST-U", 1800, true), dCell("UK", 1400, true), dCell("3 rows", 1700, true), dCell("Yes", 1700, true), dCell("CCFE Culham", 2760, true)] }),
          new TableRow({ children: [dCell("EAST", 1800), dCell("China", 1400), dCell("2 rows", 1700), dCell("Partial", 1700), dCell("ASIPP Hefei", 2760)] }),
          new TableRow({ children: [dCell("HL-2M", 1800, true), dCell("China", 1400, true), dCell("In commissioning", 1700, true), dCell("TBD", 1700, true), dCell("SWIP Chengdu", 2760, true)] }),
          new TableRow({ children: [dCell("JT-60SA", 1800), dCell("Japan/EU", 1400), dCell("In commissioning", 1700), dCell("TBD", 1700), dCell("QST Naka", 2760)] }),
          new TableRow({ children: [dCell("ITER", 1800, true), dCell("International", 1400, true), dCell("27 ELM coils", 1700, true), dCell("Yes", 1700, true), dCell("ITER Organization", 2760, true)] }),
        ]
      }),

      // ===== SECTION 9: INVITATION =====
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [tB("9. Open Invitation", { size: 32, color: NAVY })] }),

      new Paragraph({
        border: {
          top: { style: BorderStyle.SINGLE, color: GREEN, size: 4, space: 6 },
          bottom: { style: BorderStyle.SINGLE, color: GREEN, size: 4, space: 6 },
          left: { style: BorderStyle.THICK, color: GREEN, size: 16, space: 6 },
          right: { style: BorderStyle.SINGLE, color: GREEN, size: 4, space: 6 },
        },
        shading: { fill: "F0FFF0", type: ShadingType.CLEAR },
        spacing: { before: 160, after: 160 }, indent: { left: 200, right: 200 },
        children: [
          tB("To every fusion research group in the world:\n\n", { color: GREEN, size: 24 }),
          t("This protocol is yours. Test it. Publish the results. If it works, publish that. If it fails, publish that too \u2014 a clean falsification is as valuable as a confirmation.\n\n", { color: GREEN }),
          t("The first team to run the test is invited to co-author the joint publication with full credit for the experimental work. Multiple teams testing independently on different machines strengthens the result for everyone.\n\n", { color: GREEN }),
          t("Fusion has been 30 years away for 70 years. Perhaps it is time to try something that has never been tried: a specific algebraic prediction with zero free parameters, tested openly across every machine that can run it.\n\n", { color: GREEN }),
          t("The lookup table is 12 rows long. The test takes one afternoon. The coil hardware already exists.\n\n", { color: GREEN }),
          tB("The fuel was always there. The geometry just tells the plasma how to burn it.", { color: GREEN, size: 24 }),
        ]
      }),

      spacer(),
      new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, color: NAVY, size: 6, space: 1 } },
        spacing: { before: 100, after: 100 }, children: [t("")] }),

      new Paragraph({ spacing: { before: 100 }, alignment: AlignmentType.CENTER,
        children: [t("Merkabit Research Program \u2022 Open Science \u2022 March 2026", { size: 18, color: GRAY })] }),
      new Paragraph({ spacing: { before: 40 }, alignment: AlignmentType.CENTER,
        children: [t("Papers 17\u201319: github.com/selinaserephina-star/fusion__algebraic_constraints", { size: 18, color: GRAY })] }),
    ]
  }]
});

const outPath = "C:\\Users\\selin\\OneDrive\\Desktop\\fusion 17 & 18\\Fano_Cycling_RMP_Protocol_Open.docx";
Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync(outPath, buffer);
  console.log("Protocol document created: " + outPath);
  console.log("Size: " + (buffer.length / 1024).toFixed(1) + " KB");
});
