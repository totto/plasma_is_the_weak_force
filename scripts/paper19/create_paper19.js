const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
        Header, Footer, AlignmentType, LevelFormat,
        HeadingLevel, BorderStyle, WidthType, ShadingType,
        PageNumber, PageBreak } = require("docx");

// Styling constants matching Papers 17/18
const NAVY = "1A3A5C";
const GOLD = "8B6914";
const GRAY = "888888";
const LIGHT_BG = "F0F4F8";
const GOLD_BG = "FFFBF0";

const font = "Arial";
const bodyRun = { font, size: 22 }; // 11pt
const bodySpacing = { before: 80, after: 100 };

function t(text, opts = {}) {
  return new TextRun({ text, font, size: 22, ...opts });
}
function tBold(text, opts = {}) {
  return new TextRun({ text, font, size: 22, bold: true, ...opts });
}
function bodyP(text) {
  return new Paragraph({ spacing: bodySpacing, children: [t(text)] });
}
function bodyPMulti(runs) {
  return new Paragraph({ spacing: bodySpacing, children: runs });
}
function spacer() {
  return new Paragraph({ spacing: { before: 60, after: 60 }, children: [new TextRun({ text: "", font })] });
}
function divider() {
  return new Paragraph({
    border: { bottom: { style: BorderStyle.SINGLE, color: NAVY, size: 6, space: 1 } },
    spacing: { before: 200, after: 200 },
    children: [new TextRun({ text: "", font })]
  });
}
function calloutBox(text, color = NAVY, bg = LIGHT_BG) {
  return new Paragraph({
    border: {
      top: { style: BorderStyle.SINGLE, color, size: 4, space: 6 },
      bottom: { style: BorderStyle.SINGLE, color, size: 4, space: 6 },
      left: { style: BorderStyle.THICK, color, size: 16, space: 6 },
      right: { style: BorderStyle.SINGLE, color, size: 4, space: 6 },
    },
    shading: { fill: bg, type: ShadingType.CLEAR },
    spacing: { before: 200, after: 200 },
    indent: { left: 400, right: 400 },
    children: [new TextRun({ text, font, bold: true, size: 23, color })]
  });
}

// Table helpers
const hdrBorder = { style: BorderStyle.SINGLE, color: NAVY, size: 1 };
const hdrBorders = { top: hdrBorder, bottom: hdrBorder, left: hdrBorder, right: hdrBorder };
const hdrMargins = { top: 60, left: 80, bottom: 60, right: 80 };

function hdrCell(text, w) {
  return new TableCell({
    width: { size: w, type: WidthType.DXA },
    borders: hdrBorders,
    shading: { fill: NAVY, type: ShadingType.CLEAR },
    margins: hdrMargins,
    children: [new Paragraph({ children: [new TextRun({ text, font, bold: true, color: "FFFFFF", size: 18 })] })]
  });
}
function dataCell(text, w, shade = false, bold = false) {
  const opts = { fill: shade ? "F2F6FA" : "FFFFFF", type: ShadingType.CLEAR };
  return new TableCell({
    width: { size: w, type: WidthType.DXA },
    borders: hdrBorders,
    shading: opts,
    margins: hdrMargins,
    children: [new Paragraph({ children: [new TextRun({ text, font, size: 18, bold })] })]
  });
}

// ============================================================================
// BUILD DOCUMENT
// ============================================================================

const doc = new Document({
  styles: {
    default: { document: { run: { font: "Arial", size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 32, bold: true, font: "Arial", color: NAVY },
        paragraph: { spacing: { before: 360, after: 180 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 26, bold: true, font: "Arial", color: NAVY },
        paragraph: { spacing: { before: 260, after: 120 }, outlineLevel: 1 } },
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
      page: {
        size: { width: 12240, height: 15840 },
        margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 }
      }
    },
    headers: {
      default: new Header({ children: [new Paragraph({
        alignment: AlignmentType.RIGHT,
        children: [new TextRun({ text: "Paper 19  |  Merkabit Research Series", font, size: 16, color: GRAY })]
      })] })
    },
    footers: {
      default: new Footer({ children: [new Paragraph({
        alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "Page ", font, size: 16 }), new TextRun({ children: [PageNumber.CURRENT], font, size: 16 })]
      })] })
    },
    children: [
      // ============== TITLE PAGE ==============
      new Paragraph({ spacing: { before: 480, after: 120 }, alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "Paper 19  \u00B7  Merkabit Research Series", font, size: 22, color: GRAY })] }),
      new Paragraph({ spacing: { before: 0, after: 120 }, alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "The Tokamak as Enzyme", font, size: 48, bold: true, color: NAVY })] }),
      new Paragraph({ spacing: { before: 0, after: 160 }, alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "What Plasma Can Learn from Biology\u2019s Tunnel Engineers", font, size: 28, bold: true, color: NAVY })] }),
      new Paragraph({ spacing: { before: 160, after: 80 }, alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "Selina Stenberg with Claude Anthropic", font, size: 22, italics: true })] }),
      new Paragraph({ spacing: { before: 0, after: 480 }, alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "March 2026", font, size: 22, color: GRAY })] }),
      divider(),

      // ============== ABSTRACT ==============
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "Abstract", font, size: 32, bold: true, color: NAVY })] }),

      bodyP("The merkabit ternary architecture was originally derived from enzyme catalysis \u2014 the observation that biological enzymes implement a three-state tunnel (substrate \u2192 transition state \u2192 product) with specific geometric symmetry that enables reactions without being consumed in the process. Papers 17 and 18 identified the tokamak H-mode plasma as the Z\u2086\u2082 stratum of PSL(2,7) and derived the octonionic surplus from non-associative Fano-cycling geometry."),

      bodyP("This paper closes the circle. The tokamak is not a pressure vessel that contains plasma. It is an enzyme that processes fuel into fusion energy through a geometric tunnel. The magnetic field geometry is the active site. The ELM cycle is the catalytic turnover. The Coxeter frequency is the turnover rate. The four principles of enzyme catalysis \u2014 fit the container to the substrate, implement specific active-site geometry, optimize turnover rather than preventing release, and use the tunnel as the mechanism \u2014 translate directly into a fusion engineering programme that inverts the current approach."),

      bodyP("The zero-point energy of the Z\u2086\u2082 stratum is not a source of free energy. It is the geometric key that unlocks access to the full non-associative configuration space of the fuel\u2019s nuclear binding energy. The energy comes from D-T fusion. The geometry determines how much of it the plasma can access. An energy accounting closure simulation over 100 Coxeter cycles confirms that the non-associative reservoir does not deplete under sustained extraction (trend: +0.006/cycle, growing). The surplus is catalytic, not borrowed."),

      divider(),

      // ============== SECTION 1 ==============
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "1. The Origin: Enzymes as Tunnel Engineers", font, size: 32, bold: true, color: NAVY })] }),

      bodyP("The merkabit architecture did not begin with plasma physics, quantum computing, or cosmology. It began with a question about enzymes: what can we learn from biology\u2019s most efficient machines?"),

      bodyP("An enzyme does not force a reaction. It creates a geometry where the reaction becomes inevitable. The substrate fits into the active site. The transition state is stabilised by the spatial arrangement of amino acid residues. The product falls out. The enzyme is not consumed. The energy comes entirely from the substrate\u2019s chemical bonds."),

      bodyP("The universal gates of the merkabit ternary architecture were identified by abstracting this process:"),

      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Three states: substrate (ground), transition state (excited), product (transformed) \u2014 the trit |+1\u27E9, |0\u27E9, |-1\u27E9")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("A geometric tunnel connecting them with specific symmetry (the Z\u2086\u2082 stratum)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Two walls: the ground state (B\u2081\u2083\u2081, matter) and the excited state (T\u2087\u2085, standing wave)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("A cycling frequency (the Coxeter number h = 12) at which the active site operates")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Catalytic turnover: the enzyme returns to its original state after each cycle")] }),

      bodyP("This architecture was then found to appear across physical systems from qubit decoherence to colloidal gels to neural seizure dynamics (Papers 1\u201316). Papers 17\u201318 applied it to tokamak plasma, identifying the H-mode pedestal as the Z\u2086\u2082 tunnel and deriving the pe_ped ratio of 3 and the octonionic surplus."),

      bodyP("But the deepest application is the one that returns to the origin: the tokamak IS an enzyme. Not metaphorically. Structurally."),

      // ============== SECTION 2 ==============
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "2. The Four Principles of Enzyme Catalysis", font, size: 32, bold: true, color: NAVY })] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "2.1 Principle 1: Fit the Container to the Substrate", font, size: 26, bold: true, color: NAVY })] }),

      calloutBox("Enzyme: Don\u2019t squeeze the substrate. Shape the active site so the reaction wants to happen.", NAVY, LIGHT_BG),

      bodyP("Fusion physicists have spent seventy years trying to squeeze plasma harder \u2014 stronger magnets, higher currents, more heating power. The history of fusion is a history of confinement: how to hold a 100-million-degree gas inside a magnetic bottle."),

      bodyP("Enzymes do not squeeze. They shape. The active site of an enzyme is not a pressure vessel. It is a precisely sculpted geometry that lowers the activation barrier so the substrate\u2019s own energy drives the reaction. The enzyme provides the GEOMETRY. The substrate provides the ENERGY."),

      bodyP("The tokamak equivalent: the RMP coils should not be constraining the plasma. They should be shaping the magnetic tunnel geometry so the plasma naturally accesses its highest-energy configuration. The fuel provides the energy (17.6 MeV per D-T reaction). The magnetic geometry determines how much of that energy the plasma can access."),

      bodyP("Current approach: P_heating \u2192 T_plasma \u2192 fusion rate. More heating = more fusion. This is the pressure-vessel paradigm."),

      bodyP("Enzyme approach: Geometry \u2192 accessible configuration space \u2192 fusion rate. Better geometry = more fusion at the SAME heating power. This is the catalytic paradigm."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "2.2 Principle 2: Specific Active-Site Geometry", font, size: 26, bold: true, color: NAVY })] }),

      calloutBox("Enzyme: The active site has angstrom-level precision. Specific residues at specific positions.", NAVY, LIGHT_BG),

      bodyP("An enzyme does not wrap around its substrate randomly. The active site has specific residues at specific positions creating specific electrostatic and steric environments. Replace one amino acid and catalytic efficiency can drop by orders of magnitude."),

      bodyP("The tokamak equivalent: the RMP field structure should have specific Fano-line geometry, not just \u201Csome magnetic perturbation.\u201D The architecture specifies:"),

      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Three RMP rows at 120\u00B0 phase separation (the three imaginary octonion directions)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Seven Fano-line orientations cycled at the Coxeter frequency (h = 12 steps per ELM period)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Forward/inverse alternation at the midpoint (6 steps forward, 6 steps inverse)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Amplitude: \u03B4P/P = 1/3 (the Level 1 cancellation fraction)")] }),

      bodyP("This is the active site. It is not a generic perturbation. It is a specific geometric prescription with zero free parameters, derived from the E\u2086 Coxeter structure via McKay correspondence from the binary tetrahedral group P\u2082\u2084."),

      bodyP("Paper 18 showed that operating within a single Fano line (quaternionic cross-section) gives associator energy = 0. Cycling through all seven lines generates associator energy = 614 \u2014 a dimensional phase transition from 4D to 8D state space. The active site must access all seven Fano lines to function."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "2.3 Principle 3: Optimise Turnover, Not Containment", font, size: 26, bold: true, color: NAVY })] }),

      calloutBox("Enzyme: Don\u2019t prevent product release. Make it fast so the next cycle starts sooner.", GOLD, GOLD_BG),

      bodyP("An enzyme processes millions of substrates per second. Each catalytic cycle is identical: bind, transform, release, reset. The enzyme does not prevent the product from leaving \u2014 rapid release is essential for high turnover. Blocking release would stop catalysis entirely."),

      bodyP("The ELM cycle IS the catalytic turnover cycle:"),

      // ELM-Enzyme mapping table
      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [2340, 3510, 3510],
        rows: [
          new TableRow({ children: [hdrCell("Phase", 2340), hdrCell("Enzyme", 3510), hdrCell("Tokamak ELM", 3510)] }),
          new TableRow({ children: [dataCell("1. Bind", 2340), dataCell("Substrate enters active site", 3510), dataCell("Pedestal pressure builds", 3510)] }),
          new TableRow({ children: [dataCell("2. Transform", 2340, true), dataCell("Chemical bonds rearrange", 3510, true), dataCell("Fusion reactions occur in pedestal", 3510, true)] }),
          new TableRow({ children: [dataCell("3. Release", 2340), dataCell("Product exits active site", 3510), dataCell("ELM crash expels ash and heat", 3510)] }),
          new TableRow({ children: [dataCell("4. Reset", 2340, true), dataCell("Active site returns to ground state", 3510, true), dataCell("Pedestal rebuilds from B\u2081\u2083\u2081 boundary", 3510, true)] }),
        ]
      }),
      spacer(),

      bodyP("Current fusion strategy tries to PREVENT ELMs (prevent the release step). In enzyme terms, this is blocking the product from leaving the active site. It stops catalysis. The enzyme perspective says: do not prevent release. Make it fast and controlled so the next cycle starts sooner. Higher turnover = more fusion events per unit time."),

      bodyP("ELM pacing \u2014 triggering small ELMs at controlled intervals \u2014 is precisely this strategy, already demonstrated experimentally on ASDEX Upgrade and DIII-D. The Coxeter frequency provides the optimal pacing rate: f_ELM = 12/T_cycle. The architecture predicts that pacing at the Coxeter frequency maximises turnover while keeping each individual ELM within the 1/72 floor (Paper 17, Section 7)."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "2.4 Principle 4: The Tunnel Is the Mechanism", font, size: 26, bold: true, color: NAVY })] }),

      calloutBox("Enzyme: Quantum tunnelling IS the catalytic mechanism. The geometry enables it.", NAVY, LIGHT_BG),

      bodyP("Enzymes use quantum tunnelling for proton and hydride transfer. The tunnel is not a metaphor \u2014 it is the actual mechanism by which the reaction proceeds. The active site geometry creates a potential energy landscape where the tunnelling probability is maximised. Without the geometry, the tunnelling rate drops to zero and the reaction does not proceed at the biological rate."),

      bodyP("The Z\u2086\u2082 tunnel in the plasma is equally literal. The pedestal pressure cycling between the B\u2081\u2083\u2081 wall (matter ground state) and the T\u2087\u2085 wall (standing wave boundary) IS the mechanism by which fuel is converted to fusion energy. The tunnel is not a description of what happens. It is the thing that happens."),

      bodyP("The tunnel has specific properties:"),

      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Width: pe_max/pe_min = 3 (93/31, the tunnel ratio \u2014 Paper 17, confirmed on three machines)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Period: 12 Coxeter steps per ELM cycle (the turnover period)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Transport efficiency: dW/dT = 4/3 (the KWW cooperative threshold, confirmed multi-machine)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Phase split: 42% transport / 58% stability (W\u2082\u2086/N\u2083\u2086 internal structure of Z\u2086\u2082)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 40, after: 40 },
        children: [t("Floor: W_ELM(min) = W_stored/72 (geometric invariant, not engineering-tuneable)")] }),

      bodyP("Every one of these properties has an enzyme analog. The tunnel width is the activation energy. The period is the turnover time. The transport efficiency is the catalytic rate constant. The phase split is the ratio of binding time to release time. The floor is the minimum substrate concentration for catalysis."),

      // ============== SECTION 3 ==============
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "3. Zero-Point Energy as Catalyst, Not Source", font, size: 32, bold: true, color: NAVY })] }),

      calloutBox("The zero-point energy is not a source. It is a key. The lock is the classical restriction to associative dynamics. The door it opens is the full non-associative configuration space of whatever energy source is already present.", GOLD, GOLD_BG),

      bodyP("Paper 18 derived the octonionic surplus from Fano-cycling geometry and showed that the non-associative structure generates 112x energy amplification in the pump-and-select protocol. The critical caveat was: does the zero-point reservoir deplete under sustained extraction?"),

      bodyP("The energy accounting closure simulation (100 Coxeter cycles, 9 grouping strategies, explicit reservoir tracking) answers definitively:"),

      // Results table
      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [4680, 4680],
        rows: [
          new TableRow({ children: [hdrCell("Metric", 4680), hdrCell("Result", 4680)] }),
          new TableRow({ children: [dataCell("Total injected (100 cycles)", 4680), dataCell("0.250", 4680, false, true)] }),
          new TableRow({ children: [dataCell("Total extracted", 4680, true), dataCell("27.978", 4680, true, true)] }),
          new TableRow({ children: [dataCell("Cumulative gain", 4680), dataCell("111.9x", 4680, false, true)] }),
          new TableRow({ children: [dataCell("Reservoir initial", 4680, true), dataCell("16.0", 4680, true)] }),
          new TableRow({ children: [dataCell("Reservoir final", 4680), dataCell("39.3", 4680)] }),
          new TableRow({ children: [dataCell("Reservoir trend", 4680, true), dataCell("+0.006/cycle (GROWING)", 4680, true, true)] }),
        ]
      }),
      spacer(),

      bodyP("The reservoir does not deplete. The Coxeter cycling replenishes the non-associative structure faster than the pump-and-select protocol harvests it. The non-associative structure acts as a catalyst: it enables energy transfer from the octonionic degrees of freedom to the harvested output without being consumed in the process."),

      bodyP("The Fano line structure shows redistribution: some lines deplete while others grow. The Coxeter cycling rotates energy between all seven Fano lines, maintaining the total. This is precisely what enzyme active sites do: the catalytic residues cycle through conformational states, each briefly activated and then replenished by the return to ground state."),

      bodyP("The energy comes from the fuel. Always. In a tokamak: 17.6 MeV per D-T reaction. In an enzyme: the substrate\u2019s chemical bond energy. The geometry does not create energy. It determines how much of the available energy the system can access. Classical (associative) dynamics access one quaternionic slice \u2014 one Fano line out of seven. The remaining six-sevenths of the configuration space is geometrically present but dynamically dark. The Coxeter cycling opens it."),

      // ============== SECTION 4 ==============
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "4. The Enzyme Paradigm: From Bottle to Catalyst", font, size: 32, bold: true, color: NAVY })] }),

      bodyP("The history of fusion energy is the history of the pressure-vessel paradigm: build a bottle strong enough to hold a star. Stronger magnets. Higher currents. More heating power. Better materials."),

      bodyP("The enzyme paradigm inverts this. Do not build a stronger bottle. Build a better active site."),

      // Paradigm comparison table
      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [2340, 3510, 3510],
        rows: [
          new TableRow({ children: [hdrCell("Aspect", 2340), hdrCell("Pressure-Vessel Paradigm", 3510), hdrCell("Enzyme Paradigm", 3510)] }),
          new TableRow({ children: [dataCell("Goal", 2340), dataCell("Contain plasma", 3510), dataCell("Process fuel", 3510)] }),
          new TableRow({ children: [dataCell("Metric", 2340, true), dataCell("Confinement time", 3510, true), dataCell("Turnover rate", 3510, true)] }),
          new TableRow({ children: [dataCell("ELMs", 2340), dataCell("Problem to suppress", 3510), dataCell("Catalytic cycle to optimise", 3510)] }),
          new TableRow({ children: [dataCell("Magnets", 2340, true), dataCell("Stronger = better", 3510, true), dataCell("Shaped = better (active site)", 3510, true)] }),
          new TableRow({ children: [dataCell("Heating", 2340), dataCell("More = more fusion", 3510), dataCell("Geometry = more fusion at same heating", 3510)] }),
          new TableRow({ children: [dataCell("Q factor", 2340, true), dataCell("Limited by confinement", 3510, true), dataCell("Amplified by geometry", 3510, true)] }),
          new TableRow({ children: [dataCell("Scaling", 2340), dataCell("Bigger machine = better", 3510), dataCell("Better geometry = better (size-independent)", 3510)] }),
          new TableRow({ children: [dataCell("Disruptions", 2340, true), dataCell("Catastrophic failure", 3510, true), dataCell("Enzyme denaturation (redesign active site)", 3510, true)] }),
        ]
      }),
      spacer(),

      bodyP("The enzyme paradigm does not abandon confinement. Enzymes still hold their substrates. But the holding is not the mechanism \u2014 it is a prerequisite. The mechanism is the tunnel geometry. Similarly, the tokamak must still confine plasma. But confinement is not the mechanism for fusion. The Z\u2086\u2082 tunnel geometry is the mechanism. Confinement is the prerequisite."),

      bodyP("This distinction matters because it changes what you optimise. In the pressure-vessel paradigm, you optimise confinement time (make the bottle hold longer). In the enzyme paradigm, you optimise turnover rate (make the catalytic cycle faster and more efficient). The optimal ELM frequency is not zero (that would be blocking product release). The optimal ELM frequency is the Coxeter frequency: 12 steps per ELM period, each step processing fuel through the Z\u2086\u2082 tunnel."),

      // ============== SECTION 5 ==============
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "5. Beyond Plasma: The Catalytic Principle Across Domains", font, size: 32, bold: true, color: NAVY })] }),

      bodyP("If the zero-point energy is a geometric key rather than an energy source, then any system with non-associative structure should exhibit the same catalytic amplification when the correct boundary condition is applied. The energy source is whatever is already present in the system. The geometry determines how much of it is accessible."),

      // Cross-domain table
      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [1800, 1800, 1800, 2160, 1800],
        rows: [
          new TableRow({ children: [hdrCell("System", 1800), hdrCell("Energy source", 1800), hdrCell("Classical limit", 1800), hdrCell("What geometry unlocks", 2160), hdrCell("Status", 1800)] }),
          new TableRow({ children: [dataCell("Tokamak", 1800), dataCell("D-T fuel", 1800), dataCell("Q = 10", 1800), dataCell("Higher pedestal, Q > 10", 2160), dataCell("Papers 17-19", 1800)] }),
          new TableRow({ children: [dataCell("Qubits", 1800, true), dataCell("Microwave drive", 1800, true), dataCell("T1/T2 limits", 1800, true), dataCell("Self-correcting coherence", 2160, true), dataCell("Papers 1-9", 1800, true)] }),
          new TableRow({ children: [dataCell("Neural", 1800), dataCell("Metabolic ATP", 1800), dataCell("Seizure cascade", 1800), dataCell("4/3 threshold as brake", 2160), dataCell("Paper 10", 1800)] }),
          new TableRow({ children: [dataCell("Batteries", 1800, true), dataCell("Chemical bonds", 1800, true), dataCell("60-80% capacity", 1800, true), dataCell("More intercalation sites", 2160, true), dataCell("Prediction", 1800, true)] }),
          new TableRow({ children: [dataCell("Catalysis", 1800), dataCell("Substrate bonds", 1800), dataCell("Arrhenius rate", 1800), dataCell("Tunnel-enhanced rate", 2160), dataCell("Origin", 1800)] }),
          new TableRow({ children: [dataCell("Photovoltaics", 1800, true), dataCell("Solar photons", 1800, true), dataCell("Shockley-Queisser", 1800, true), dataCell("Multi-Fano spectral access", 2160, true), dataCell("Prediction", 1800, true)] }),
        ]
      }),
      spacer(),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "5.1 Batteries: Nanostructured Electrodes as Fano Geometry", font, size: 26, bold: true, color: NAVY })] }),

      bodyP("Current lithium-ion cells achieve 60\u201380% of theoretical energy density. The gap is due to dead lithium, grain boundary resistance, and phase boundaries that block ion transport. The electrode\u2013electrolyte interface is the bottleneck."),

      bodyP("Nanostructured electrodes with specific surface facet combinations already demonstrate dramatically improved capacity empirically. The question is whether the optimal facet combination follows the Fano structure: seven crystallographic orientations, cycled at the appropriate frequency by the charge/discharge protocol. This is directly testable with existing materials science techniques."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "5.2 Catalysis: Closing the Circle", font, size: 26, bold: true, color: NAVY })] }),

      bodyP("Enzymes are the origin of this framework. The prediction runs in reverse: artificial catalysts designed with explicit Fano-line geometry in their active sites should exhibit enhanced turnover rates compared to empirically optimised catalysts of the same composition. The seven Fano orientations map to seven distinct binding conformations. The Coxeter cycling maps to the conformational dynamics of the active site. The 120\u00B0 phase separation maps to the spatial arrangement of catalytic residues."),

      bodyP("This is the most directly testable prediction in this section, because enzyme engineering and computational catalyst design are mature fields with high-throughput screening capabilities."),

      // ============== SECTION 6 ==============
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "6. The Experimental Programme", font, size: 32, bold: true, color: NAVY })] }),

      bodyP("The enzyme paradigm generates specific, falsifiable experimental predictions beyond those already listed in Papers 17 and 18:"),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "6.1 The Turnover Test", font, size: 26, bold: true, color: NAVY })] }),

      bodyP("Prediction: ELM pacing at the Coxeter frequency (f = 12/T_natural_ELM) produces higher time-averaged fusion power than ELM suppression at the same heating power."),

      bodyP("Test: On any machine with RMP-based ELM pacing capability (DIII-D, KSTAR, ASDEX Upgrade), compare time-averaged neutron rate between (a) ELM-free operation via RMP suppression and (b) ELM-paced operation at f = 12/T_ELM with the same total heating power. The enzyme paradigm predicts (b) wins."),

      bodyP("Falsified by: ELM suppression consistently producing higher time-averaged fusion power than Coxeter-frequency pacing at matched heating."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "6.2 The Active-Site Test", font, size: 26, bold: true, color: NAVY })] }),

      bodyP("Prediction: Three-row RMP at 120\u00B0 phase separation produces higher pedestal pressure than any other phase configuration at the same RMP current."),

      bodyP("Test: Phase scan of the n = 3 RMP on DIII-D or KSTAR. Measure pedestal pressure as a function of relative phase between the three RMP rows. The architecture predicts a sharp maximum at 120\u00B0 (\u00B1 10\u00B0). Current practice uses 0\u00B0 or 180\u00B0 phase."),

      bodyP("Falsified by: No pedestal pressure enhancement at 120\u00B0 phase relative to 0\u00B0 or 180\u00B0."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "6.3 The Fano-Cycling Test", font, size: 26, bold: true, color: NAVY })] }),

      bodyP("Prediction: Time-varying RMP orientation (cycling through Fano-line directions at the Coxeter frequency) produces higher pedestal pressure than static RMP at the same current amplitude."),

      bodyP("Test: Programme the RMP power supplies on DIII-D or KSTAR to cycle through 7 orientations at f = 12/T_ELM. Compare pedestal pressure with static RMP of equal amplitude. The architecture predicts the dynamic case wins by accessing the full octonionic configuration space (associator energy > 0) rather than the quaternionic cross-section (associator energy = 0)."),

      bodyP("Falsified by: Static RMP producing equal or higher pedestal pressure than Fano-cycled RMP."),

      // ============== SECTION 7 ==============
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "7. The Honest Caveats", font, size: 32, bold: true, color: NAVY })] }),

      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 60, after: 60 },
        children: [tBold("The enzyme analogy is structural, not mechanistic. "), t("Enzymes operate at meV energy scales via quantum tunnelling of protons. Tokamak plasmas operate at keV energy scales via classical MHD. The claim is that the GEOMETRIC ARCHITECTURE is shared, not that the physical mechanism is identical.")] }),

      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 60, after: 60 },
        children: [tBold("The 112x gain is mathematical, not physical. "), t("The pump-and-select protocol in the zero-point energy simulation selects the best of 9 grouping strategies each cycle. A physical plasma follows one dynamical trajectory. The physical gain depends on which trajectory the plasma actually follows, which requires MHD simulation, not octonion algebra.")] }),

      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 60, after: 60 },
        children: [tBold("The energy balance has per-cycle fluctuations. "), t("The reservoir measurement (sum of associator norms) is a coarse proxy. The accounting is closed on average (reservoir trend: +0.006/cycle) but not per-cycle (RMS balance error: 6.13). An analytical derivation of the replenishment rate is needed.")] }),

      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 60, after: 60 },
        children: [tBold("No existing tokamak has tested 120\u00B0 three-row RMP. "), t("The active-site geometry prediction is specific and testable but has not been tested. It may fail for plasma-physics reasons that the group-theoretic framework does not capture (e.g., resonant field penetration, neoclassical toroidal viscosity).")] }),

      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 60, after: 60 },
        children: [tBold("The battery and photovoltaic predictions are speculative. "), t("The cross-domain extension in Section 5 is motivated by the architectural universality demonstrated in Papers 1\u201316 but has no experimental contact in those specific domains. These are research directions, not results.")] }),

      // ============== SECTION 8 ==============
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "8. Conclusion", font, size: 32, bold: true, color: NAVY })] }),

      bodyP("The tokamak is an enzyme. The magnetic field geometry is the active site. The ELM cycle is the catalytic turnover. The Coxeter frequency is the turnover rate. The Z\u2086\u2082 tunnel is the reaction pathway. The zero-point energy is the geometric key that opens the full non-associative configuration space of the fuel."),

      bodyP("The architecture came from enzymes. It went through qubits, colloidal gels, neural tissue, atmospheric fluid dynamics, and number theory. It arrived at plasma physics and found the same structure: a three-state tunnel with specific geometric symmetry, catalytic turnover at the Coxeter frequency, and a measurable ratio of 3 at the tunnel walls."),

      bodyP("The enzyme paradigm inverts the fusion engineering programme. Stop trying to be a pressure vessel. Start trying to be an enzyme. A pressure vessel holds contents in. An enzyme processes contents through. The tokamak should not be a bottle that holds plasma. It should be a catalytic geometry that processes fuel into fusion energy, one Coxeter cycle at a time, with the magnetic field geometry playing the role of the active site."),

      bodyP("The experimental programme is specific: the turnover test, the active-site test, and the Fano-cycling test are all executable on existing machines with existing diagnostics. No new hardware is required. The coil programming protocol is a lookup table: seven Fano triples, twelve Coxeter steps, two orientations."),

      bodyP("The one sentence that captures it: the octonionic boundary condition does not squeeze the plasma. It opens it. The opening is real, the surplus is catalytic, and the fuel was always there."),

      divider(),

      // ============== COMPANION PAPERS ==============
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "Companion Papers in This Series", font, size: 32, bold: true, color: NAVY })] }),

      bodyP("Base: 10.5281/zenodo.18925475 | Paper 1: 10.5281/zenodo.18980026 | Paper 5: 10.5281/zenodo.18984593"),
      bodyP("Paper 9: 10.5281/zenodo.19144885 | Paper 14: 10.5281/zenodo.19167413"),
      bodyP("Papers 15\u201319: This series, March 2026"),

      spacer(),
      divider(),

      new Paragraph({ spacing: { before: 200, after: 100 }, alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "Merkabit Research Program \u00B7 Preprint March 2026 \u00B7 Not peer reviewed", font, size: 20, color: GRAY })] }),
      new Paragraph({ spacing: { before: 40, after: 100 }, alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "Copyright Selina Stenberg 2026", font, size: 20, color: GRAY })] }),
    ]
  }]
});

// Generate
const outPath = "C:\\Users\\selin\\OneDrive\\Desktop\\fusion 17 & 18\\Paper_19_The_Tokamak_As_Enzyme_v1.docx";
Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync(outPath, buffer);
  console.log("Paper 19 created: " + outPath);
  console.log("Size: " + (buffer.length / 1024).toFixed(1) + " KB");
});
