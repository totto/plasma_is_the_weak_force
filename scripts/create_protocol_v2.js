const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
        Header, Footer, AlignmentType, HeadingLevel, BorderStyle, WidthType,
        ShadingType, PageNumber, PageBreak, LevelFormat } = require('docx');
const fs = require('fs');

// ============================================================================
// ARCHITECTURAL CONSTANTS
// ============================================================================
const H = 12;
const F = 1/3;
const ALPHA = 4/3;
const PE_RATIO = 3;
const DIM_Q = 4;

// Colors
const GOLD = "CC8800";
const DARK = "1A1A2E";
const BLUE = "2E75B6";
const LIGHT_BLUE = "D5E8F0";
const LIGHT_GOLD = "FFF3D6";
const LIGHT_GREEN = "D6F0D6";
const LIGHT_RED = "F0D6D6";
const GRAY = "F2F2F2";
const WHITE = "FFFFFF";

// Table helpers
const border = { style: BorderStyle.SINGLE, size: 1, color: "CCCCCC" };
const borders = { top: border, bottom: border, left: border, right: border };
const thickBorder = { style: BorderStyle.SINGLE, size: 2, color: "333333" };
const thickBorders = { top: thickBorder, bottom: thickBorder, left: thickBorder, right: thickBorder };
const margins = { top: 80, bottom: 80, left: 120, right: 120 };

const PAGE_W = 12240;
const MARGIN = 1440;
const CONTENT_W = PAGE_W - 2 * MARGIN; // 9360

function cell(text, opts = {}) {
    const runs = Array.isArray(text) ? text : [new TextRun({ text, font: "Arial", size: opts.size || 20, bold: opts.bold, color: opts.color || "000000" })];
    return new TableCell({
        borders: opts.borders || borders,
        width: { size: opts.width || 1000, type: WidthType.DXA },
        shading: opts.shading ? { fill: opts.shading, type: ShadingType.CLEAR } : undefined,
        margins,
        verticalAlign: opts.vAlign || "center",
        children: [new Paragraph({ alignment: opts.align || AlignmentType.LEFT, children: runs })],
    });
}

function headerCell(text, width, shading = DARK) {
    return cell(text, { width, shading, bold: true, color: "FFFFFF", size: 20, borders: thickBorders, align: AlignmentType.CENTER });
}

function p(text, opts = {}) {
    const runs = Array.isArray(text) ? text : [new TextRun({ text, font: "Arial", size: opts.size || 22, bold: opts.bold, italic: opts.italic, color: opts.color })];
    return new Paragraph({
        alignment: opts.align || AlignmentType.LEFT,
        spacing: { before: opts.before || 120, after: opts.after || 120 },
        indent: opts.indent ? { left: opts.indent } : undefined,
        children: runs,
    });
}

function heading(text, level = HeadingLevel.HEADING_1) {
    return new Paragraph({ heading: level, spacing: { before: 360, after: 200 }, children: [new TextRun({ text, font: "Arial", bold: true, size: level === HeadingLevel.HEADING_1 ? 32 : level === HeadingLevel.HEADING_2 ? 28 : 24 })] });
}

// ============================================================================
// FANO SCHEDULE DATA
// ============================================================================
const FANO_LINES = [
    [1,2,4], [2,3,5], [3,4,6], [4,5,7], [5,6,1], [6,7,2], [7,1,3]
];

const schedule = [];
for (let s = 0; s < H; s++) {
    const fi = s % 7;
    const line = FANO_LINES[fi];
    const fwd = s < 6;
    const triple = fwd ? line : [line[2], line[1], line[0]];
    const phase = s * 360 / H;
    schedule.push({ step: s, fanoLine: fi, triple, orientation: fwd ? "Forward" : "Inverse", phase });
}

// ============================================================================
// BUILD DOCUMENT
// ============================================================================
const doc = new Document({
    styles: {
        default: { document: { run: { font: "Arial", size: 22 } } },
        paragraphStyles: [
            { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
              run: { size: 32, bold: true, font: "Arial", color: DARK },
              paragraph: { spacing: { before: 360, after: 200 }, outlineLevel: 0 } },
            { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
              run: { size: 28, bold: true, font: "Arial", color: BLUE },
              paragraph: { spacing: { before: 280, after: 160 }, outlineLevel: 1 } },
            { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
              run: { size: 24, bold: true, font: "Arial", color: "333333" },
              paragraph: { spacing: { before: 200, after: 120 }, outlineLevel: 2 } },
        ],
    },
    numbering: {
        config: [
            { reference: "bullets", levels: [
                { level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT,
                  style: { paragraph: { indent: { left: 720, hanging: 360 } } } },
                { level: 1, format: LevelFormat.BULLET, text: "\u25E6", alignment: AlignmentType.LEFT,
                  style: { paragraph: { indent: { left: 1440, hanging: 360 } } } },
            ]},
            { reference: "numbers", levels: [
                { level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
                  style: { paragraph: { indent: { left: 720, hanging: 360 } } } },
            ]},
        ],
    },
    sections: [{
        properties: {
            page: {
                size: { width: PAGE_W, height: 15840 },
                margin: { top: MARGIN, right: MARGIN, bottom: MARGIN, left: MARGIN },
            },
        },
        headers: {
            default: new Header({ children: [
                new Paragraph({
                    alignment: AlignmentType.CENTER,
                    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: GOLD, space: 1 } },
                    children: [new TextRun({ text: "OPEN SCIENCE \u2022 NO RESTRICTIONS \u2022 ALL NATIONS WELCOME", font: "Arial", size: 16, color: GOLD, bold: true })],
                }),
            ]}),
        },
        footers: {
            default: new Footer({ children: [
                new Paragraph({
                    alignment: AlignmentType.CENTER,
                    border: { top: { style: BorderStyle.SINGLE, size: 4, color: "CCCCCC", space: 1 } },
                    children: [
                        new TextRun({ text: "Merkabit Research Program \u2022 Open Science \u2022 March 2026 \u2022 Page ", font: "Arial", size: 16, color: "888888" }),
                        new TextRun({ children: [PageNumber.CURRENT], font: "Arial", size: 16, color: "888888" }),
                    ],
                }),
            ]}),
        },
        children: [
            // ================================================================
            // TITLE BLOCK
            // ================================================================
            p("", { before: 400 }),
            p("Combined Ignition Protocol", { align: AlignmentType.CENTER, size: 40, bold: true, color: DARK, before: 200, after: 80 }),
            p("Fano-Cycling RMP + F-Gate Frequency Locking + P-Gate Phase Feedback", { align: AlignmentType.CENTER, size: 24, bold: true, color: BLUE, before: 0, after: 200 }),
            new Paragraph({
                alignment: AlignmentType.CENTER,
                border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: GOLD, space: 1 } },
                spacing: { after: 200 },
                children: [],
            }),
            p([
                new TextRun({ text: "A Testable Engineering Protocol for Tokamak Ignition", font: "Arial", size: 22, italic: true, color: "555555" }),
            ], { align: AlignmentType.CENTER, before: 200, after: 40 }),
            p([
                new TextRun({ text: "Derived from algebraic geometry. Zero free parameters. Three independent actuators.", font: "Arial", size: 22, italic: true, color: "555555" }),
            ], { align: AlignmentType.CENTER, before: 0, after: 200 }),
            p("Selina Stenberg \u2022 Merkabit Research Program \u2022 March 2026", { align: AlignmentType.CENTER, size: 20, color: "666666", after: 40 }),
            p("Contact: github.com/selinaserephina-star", { align: AlignmentType.CENTER, size: 20, color: "666666", after: 40 }),
            p("Companion simulation: unified_fano_fgate_simulation.py", { align: AlignmentType.CENTER, size: 20, color: "666666", italic: true, after: 300 }),

            // Open science statement
            new Paragraph({
                spacing: { before: 200, after: 200 },
                children: [new TextRun({ text: "This protocol is released as open science with no restrictions. Any research group, in any country, is free to test it, publish results, and build upon it. No permission is required. No licensing applies. The first team to confirm or falsify the prediction is invited to co-author the joint publication. Fusion is humanity\u2019s problem. The solution should belong to everyone.", font: "Arial", size: 20, italic: true, color: "444444" })],
            }),

            // ================================================================
            // 1. THE PREDICTION
            // ================================================================
            heading("1. The Prediction"),
            p("A combined protocol using three independent actuators \u2014 derived from E\u2086 algebraic geometry, octonionic non-associativity, and the Fano plane \u2014 is predicted to achieve higher pedestal pressure, better confinement, and a wider ignition operating window than any single control strategy at the same total power and coil current."),
            p("This protocol upgrades the original Fano-Cycling RMP Protocol (v1) by incorporating the F-gate frequency-locked heating mechanism and P-gate phase feedback from Paper 5 (Fusion Ignition from E\u2086 Geometry). The three actuators operate on independent hardware channels and produce synergistic effects that no single actuator can achieve alone."),
            p([
                new TextRun({ text: "The configuration has zero free parameters. ", font: "Arial", size: 22, bold: true }),
                new TextRun({ text: "Every number in the protocol below is derived from group theory, not fitted to data.", font: "Arial", size: 22 }),
            ]),

            // ================================================================
            // 2. THE THREE ACTUATORS
            // ================================================================
            heading("2. The Three Independent Actuators"),

            // Actuator 1: F-gate
            heading("2.1 Actuator 1: F-Gate Frequency-Locked Heating (Paper 5)", HeadingLevel.HEADING_2),
            p("The F-gate modulates auxiliary heating power at the Coxeter frequency, locking the plasma\u2019s cooperative cascade to the natural oscillation period of the E\u2086 architecture."),

            new Table({
                width: { size: CONTENT_W, type: WidthType.DXA },
                columnWidths: [3000, 6360],
                rows: [
                    new TableRow({ children: [
                        headerCell("Parameter", 3000, BLUE),
                        headerCell("Value", 6360, BLUE),
                    ]}),
                    new TableRow({ children: [
                        cell("Frequency", { width: 3000, shading: LIGHT_BLUE, bold: true }),
                        cell("f = 1/T_ELM (ITER: 1.05 Hz, ASDEX: 40 Hz, DIII-D: 67 Hz)", { width: 6360 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Amplitude", { width: 3000, shading: LIGHT_BLUE, bold: true }),
                        cell("\u0394P = P_base / 3  (ITER: 16.7 MW around 50 MW baseline)", { width: 6360 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Power range", { width: 3000, shading: LIGHT_BLUE, bold: true }),
                        cell("P oscillates between P_base and P_base \u00D7 4/3", { width: 6360 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Waveform", { width: 3000, shading: LIGHT_BLUE, bold: true }),
                        cell("Cosine: P(t) = P_base \u00D7 (1 + (1/3) \u00D7 cos(\u03C9t + \u03C6))", { width: 6360 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Source", { width: 3000, shading: LIGHT_BLUE, bold: true }),
                        cell("\u03C9 = 2\u03C0/h, h = 12 = Coxeter number of E\u2086", { width: 6360 }),
                    ]}),
                ],
            }),

            p("The F-gate ensures the plasma\u2019s drive oscillates within the breathing window [D_threshold, D_ignition] where the ignition-to-threshold ratio is exactly 4/3 \u2014 an algebraic consequence of the 24-cell spectral gap fraction f = 1/3.", { before: 200 }),

            // Actuator 2: P-gate
            heading("2.2 Actuator 2: P-Gate Phase Feedback (Paper 5)", HeadingLevel.HEADING_2),
            p("The P-gate is a slow phase correction that tracks the plasma edge pressure gradient and adjusts the F-gate\u2019s oscillation phase to maintain synchronization with the cooperative cascade."),

            new Table({
                width: { size: CONTENT_W, type: WidthType.DXA },
                columnWidths: [3000, 6360],
                rows: [
                    new TableRow({ children: [
                        headerCell("Parameter", 3000, BLUE),
                        headerCell("Value", 6360, BLUE),
                    ]}),
                    new TableRow({ children: [
                        cell("Feedback signal", { width: 3000, shading: LIGHT_BLUE, bold: true }),
                        cell("Edge pressure gradient \u03C6 (from edge Thomson scattering or I_div)", { width: 6360 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Gain", { width: 3000, shading: LIGHT_BLUE, bold: true }),
                        cell("f = 1/3 = cascade fraction (24-cell spectral gap)", { width: 6360 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Update rule", { width: 3000, shading: LIGHT_BLUE, bold: true }),
                        cell("d\u03C6/dt = (1/3) \u00D7 (\u03C6_measured \u2212 \u03C6_target)", { width: 6360 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Purpose", { width: 3000, shading: LIGHT_BLUE, bold: true }),
                        cell("Closes the feedback loop; prevents phase drift between drive and cascade", { width: 6360 }),
                    ]}),
                ],
            }),

            p("Without the P-gate, the F-gate operates open-loop and can drift out of phase with the plasma over many ELM cycles. The P-gate ensures long-term synchronization.", { before: 200 }),

            // Actuator 3: Fano cycling
            heading("2.3 Actuator 3: Fano-Cycling RMP (Papers 18\u201319)", HeadingLevel.HEADING_2),
            p("The Fano-cycling protocol programmes the RMP coils through a 12-step sequence derived from the Fano plane and E\u2086 Coxeter structure. This provides the geometric alignment that preserves the torsion tunnel \u2014 the inter-cell coupling required for ignition."),
            p([
                new TextRun({ text: "Requirements: ", font: "Arial", size: 22, bold: true }),
                new TextRun({ text: "Any tokamak with 3 rows of RMP coils capable of independent phase control (DIII-D, KSTAR, ASDEX Upgrade, MAST-U, EAST, or ITER).", font: "Arial", size: 22 }),
            ]),
            p("Programme the RMP power supplies according to this lookup table. Each step lasts T_ELM/12. The three rows are phase-separated by 120\u00B0 (forward) or \u2212120\u00B0 (inverse). Steps 1\u20136 cycle through six Fano lines in forward orientation. Steps 7\u201312 cycle the same six lines in inverse orientation."),

            // The 12-step table
            new Table({
                width: { size: CONTENT_W, type: WidthType.DXA },
                columnWidths: [800, 900, 1400, 1200, 1200, 1200, 1200, 1360],
                rows: [
                    new TableRow({ children: [
                        headerCell("Step", 800),
                        headerCell("Fano", 900),
                        headerCell("Triple", 1400),
                        headerCell("Orient", 1200),
                        headerCell("Phase", 1200),
                        headerCell("Row 1", 1200),
                        headerCell("Row 2", 1200),
                        headerCell("Row 3", 1360),
                    ]}),
                    ...schedule.map((s, i) => {
                        const bg = s.orientation === "Forward" ? LIGHT_BLUE : LIGHT_GOLD;
                        return new TableRow({ children: [
                            cell(`${s.step}`, { width: 800, shading: bg, align: AlignmentType.CENTER }),
                            cell(`L${s.fanoLine}`, { width: 900, shading: bg, align: AlignmentType.CENTER }),
                            cell(`(${s.triple.join(",")})`, { width: 1400, shading: bg, align: AlignmentType.CENTER }),
                            cell(s.orientation, { width: 1200, shading: bg, align: AlignmentType.CENTER, bold: true }),
                            cell(`${s.phase}\u00B0`, { width: 1200, shading: bg, align: AlignmentType.CENTER }),
                            cell(`${s.phase}\u00B0`, { width: 1200, shading: bg, align: AlignmentType.CENTER }),
                            cell(`${s.phase + 120}\u00B0`, { width: 1200, shading: bg, align: AlignmentType.CENTER }),
                            cell(`${s.phase + 240}\u00B0`, { width: 1360, shading: bg, align: AlignmentType.CENTER }),
                        ]});
                    }),
                ],
            }),

            p([
                new TextRun({ text: "Table 1. ", font: "Arial", size: 20, bold: true, italic: true }),
                new TextRun({ text: "The 12-step Fano-cycling RMP protocol. Blue rows = forward orientation (matter channel). Gold rows = inverse orientation (antimatter channel). The seventh Fano line (7,1,3) is the rest state \u2014 it carries zero energy and serves as the geometric ground state between turnovers.", font: "Arial", size: 20, italic: true }),
            ], { before: 80 }),

            // ================================================================
            // 3. WHY THREE ACTUATORS (NOT ONE)
            // ================================================================
            new Paragraph({ children: [new PageBreak()] }),
            heading("3. Why Three Actuators (Not One)"),
            p("Each actuator controls a distinct physical degree of freedom. No single actuator can replace the other two:"),

            new Table({
                width: { size: CONTENT_W, type: WidthType.DXA },
                columnWidths: [1800, 2500, 2500, 2560],
                rows: [
                    new TableRow({ children: [
                        headerCell("", 1800, BLUE),
                        headerCell("F-Gate", 2500, BLUE),
                        headerCell("P-Gate", 2500, BLUE),
                        headerCell("Fano RMP", 2560, BLUE),
                    ]}),
                    new TableRow({ children: [
                        cell("Controls", { width: 1800, shading: LIGHT_BLUE, bold: true }),
                        cell("Drive amplitude", { width: 2500 }),
                        cell("Drive phase", { width: 2500 }),
                        cell("Magnetic geometry", { width: 2560 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Hardware", { width: 1800, shading: LIGHT_BLUE, bold: true }),
                        cell("Aux. heating (ECRH/NBI)", { width: 2500 }),
                        cell("Same (phase of modulation)", { width: 2500 }),
                        cell("RMP coils (3 rows)", { width: 2560 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Frequency", { width: 1800, shading: LIGHT_BLUE, bold: true }),
                        cell("\u03C9 = 2\u03C0/T_ELM", { width: 2500 }),
                        cell("Slow (< \u03C9/10)", { width: 2500 }),
                        cell("T_ELM/12 per step", { width: 2560 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Preserves tunnel?", { width: 1800, shading: LIGHT_BLUE, bold: true }),
                        cell("Neutral (no RMP)", { width: 2500 }),
                        cell("Neutral", { width: 2500 }),
                        cell("Yes (dynamic cycling)", { width: 2560 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Paper", { width: 1800, shading: LIGHT_BLUE, bold: true }),
                        cell("Paper 5, Sec. 5", { width: 2500 }),
                        cell("Paper 5, Sec. 5.3", { width: 2500 }),
                        cell("Papers 18\u201319", { width: 2560 }),
                    ]}),
                ],
            }),

            p([
                new TextRun({ text: "Critical insight from Paper 5 (Sec. 6.5): ", font: "Arial", size: 22, bold: true }),
                new TextRun({ text: "Static RMP (the current ITER baseline) severs the torsion tunnel \u2014 the inter-cell coupling that propagates the cooperative cascade to ignition. The Fano-cycling protocol preserves the tunnel because it is dynamic: the alternating forward/inverse orientation maintains the bipartite resonance condition \u03C9_A + \u03C9_B = 0 at every step.", font: "Arial", size: 22 }),
            ], { before: 200 }),

            // ================================================================
            // 4. THE BREATHING WINDOW
            // ================================================================
            heading("4. The Breathing Window"),
            p("The combined protocol operates within a precisely defined ignition window (Paper 5, Sec. 2):"),

            new Table({
                width: { size: CONTENT_W, type: WidthType.DXA },
                columnWidths: [3000, 3000, 3360],
                rows: [
                    new TableRow({ children: [
                        headerCell("Quantity", 3000, GOLD),
                        headerCell("Value", 3000, GOLD),
                        headerCell("Source", 3360, GOLD),
                    ]}),
                    new TableRow({ children: [
                        cell("D_threshold", { width: 3000, shading: LIGHT_GOLD, bold: true }),
                        cell("f \u00D7 r = 1.037", { width: 3000 }),
                        cell("f = 1/3, r = 311/100", { width: 3360 }),
                    ]}),
                    new TableRow({ children: [
                        cell("D_ignition", { width: 3000, shading: LIGHT_GOLD, bold: true }),
                        cell("f \u00D7 r \u00D7 (1+f) = 1.382", { width: 3000 }),
                        cell("(1+f) = 4/3 = breathing ratio", { width: 3360 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Window ratio", { width: 3000, shading: LIGHT_GOLD, bold: true }),
                        cell("D_ign / D_th = 4/3 exactly", { width: 3000 }),
                        cell("Algebraic identity: all r cancels", { width: 3360 }),
                    ]}),
                    new TableRow({ children: [
                        cell("Window width", { width: 3000, shading: LIGHT_GOLD, bold: true }),
                        cell("\u0394D = f\u00B2 \u00D7 r = 0.346", { width: 3000 }),
                        cell("f\u00B2 = 1/9, r = 3.11", { width: 3360 }),
                    ]}),
                ],
            }),

            p("Ignition is not a point. It is a window. The plasma must oscillate within [1.037, 1.382] in normalized drive units \u2014 breathing, not over-locked. The F-gate keeps the drive within this window; the P-gate keeps it synchronized; the Fano cycling keeps the tunnel open so the cascade can propagate.", { before: 200 }),

            // ================================================================
            // 5. KEY PARAMETERS
            // ================================================================
            heading("5. Key Parameters (Zero Free Parameters)"),

            new Table({
                width: { size: CONTENT_W, type: WidthType.DXA },
                columnWidths: [2200, 1800, 2200, 3160],
                rows: [
                    new TableRow({ children: [
                        headerCell("Parameter", 2200),
                        headerCell("Value", 1800),
                        headerCell("Physical Meaning", 2200),
                        headerCell("E\u2086 Origin", 3160),
                    ]}),
                    ...[
                        ["\u03B1 = 4/3", "1.3333...", "KWW threshold exponent", "4 spinor dims / 3 Z\u2083 states"],
                        ["f = 1/3", "0.3333...", "Cascade fraction / modulation depth", "24-cell gap/bandwidth = 4/12"],
                        ["h = 12", "12", "Coxeter number / cycle period", "E\u2086 Coxeter number"],
                        ["r = 311/100", "3.11", "Cooperative parameter", "(4\u00D7dim(E\u2086)\u22121) / (4(2h+1))"],
                        ["\u03C4_E / T_ELM", "4", "Universal confinement ratio", "Quaternionic spinor dimension"],
                        ["pe_max / pe_min", "3", "Pedestal pressure ratio", "(B31+Z62)/B31 = 93/31"],
                        ["ELM floor", "1/72", "Minimum ELM size / W_stored", "f \u00D7 \u0394 = (1/3)(1/24)"],
                        ["Transport split", "42%/58%", "Transport / stability channels", "W26/Z62 : N36/Z62"],
                        ["F (Floquet)", "0.69678", "Ouroboros fixed point", "Route C eigenvalue"],
                    ].map(([param, val, meaning, origin]) =>
                        new TableRow({ children: [
                            cell(param, { width: 2200, bold: true, shading: GRAY }),
                            cell(val, { width: 1800, align: AlignmentType.CENTER }),
                            cell(meaning, { width: 2200 }),
                            cell(origin, { width: 3160 }),
                        ]})
                    ),
                ],
            }),
            p([
                new TextRun({ text: "Table 3. ", font: "Arial", size: 20, bold: true, italic: true }),
                new TextRun({ text: "No fitting is performed. Every number traces to the E\u2086 root system, the 24-cell spectral gap, or the quaternionic Hopf fibration.", font: "Arial", size: 20, italic: true }),
            ], { before: 80 }),

            // ================================================================
            // 6. THE TEST
            // ================================================================
            new Paragraph({ children: [new PageBreak()] }),
            heading("6. The Test"),

            heading("6.1 Minimal Test (1 afternoon)", HeadingLevel.HEADING_2),
            p("This test can be performed on any tokamak with 3-row RMP coils and modulatable auxiliary heating."),

            new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 120, after: 80 }, children: [
                new TextRun({ text: "Establish a standard Type-I ELMy H-mode discharge.", font: "Arial", size: 22 }),
            ]}),
            new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "Record baseline pedestal pressure (p_ped) and ELM frequency (f_ELM) for 50+ ELMs.", font: "Arial", size: 22 }),
            ]}),
            new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "Apply static n=3 RMP at 120\u00B0 phase between rows. Record p_ped for 50+ ELMs.", font: "Arial", size: 22 }),
            ]}),
            new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "Apply F-gate only: modulate heating at f = 1/T_ELM with \u0394P = P/3. No RMP. Record p_ped.", font: "Arial", size: 22, bold: true }),
            ]}),
            new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "Apply Fano-cycling RMP only (Table 1) at constant heating. Record p_ped.", font: "Arial", size: 22, bold: true }),
            ]}),
            new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "Apply COMBINED protocol: Fano-cycling RMP + F-gate heating modulation + P-gate feedback. Record p_ped.", font: "Arial", size: 22, bold: true }),
            ]}),
            new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 80, after: 120 }, children: [
                new TextRun({ text: "Compare all five conditions at the same total RMP current and total heating power.", font: "Arial", size: 22 }),
            ]}),

            heading("6.2 Expected Results", HeadingLevel.HEADING_2),
            p([
                new TextRun({ text: "The prediction is strictly ordered:", font: "Arial", size: 22, bold: true }),
            ]),
            p("p_ped(Combined) > p_ped(Fano-cycling) > p_ped(F-gate) > p_ped(Baseline) > p_ped(Static RMP)", { align: AlignmentType.CENTER, bold: true, size: 24, before: 160, after: 160 }),

            p("Additionally:"),
            new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "Static 120\u00B0 RMP alone produces higher p_ped than static 0\u00B0 or 180\u00B0 (novel prediction)", font: "Arial", size: 22 }),
            ]}),
            new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "Fano-cycling produces higher p_ped than any static RMP at the same current", font: "Arial", size: 22 }),
            ]}),
            new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "The Combined protocol achieves the highest window occupancy (time spent in ignition window)", font: "Arial", size: 22 }),
            ]}),
            new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "The ouroboros orbit (plot \u03C6 vs D_eff in real time) closes for the Combined protocol but not for sub-protocols", font: "Arial", size: 22 }),
            ]}),

            heading("6.3 The Ouroboros Diagnostic (New)", HeadingLevel.HEADING_2),
            p("Paper 5 provides a new real-time diagnostic: plot the edge pressure gradient \u03C6 against the effective drive D_eff during the discharge. For the Combined protocol, this should form a closed orbit \u2014 the ouroboros. If the orbit is open or spiraling outward, the protocol is not locked correctly. This is a falsification diagnostic that the original Fano protocol lacked."),

            // ================================================================
            // 7. FALSIFICATION CRITERIA
            // ================================================================
            heading("7. Falsification Criteria"),
            p([
                new TextRun({ text: "Falsified by: ", font: "Arial", size: 22, bold: true, color: "CC0000" }),
                new TextRun({ text: "Combined protocol producing equal or lower p_ped than Fano-cycling alone at the same total power and RMP current, across 3+ discharges.", font: "Arial", size: 22 }),
            ]),
            p([
                new TextRun({ text: "Falsified by: ", font: "Arial", size: 22, bold: true, color: "CC0000" }),
                new TextRun({ text: "Fano-cycling RMP producing equal or lower p_ped than static 120\u00B0 RMP at the same current, across 3+ discharges.", font: "Arial", size: 22 }),
            ]),
            p([
                new TextRun({ text: "Falsified by: ", font: "Arial", size: 22, bold: true, color: "CC0000" }),
                new TextRun({ text: "Static RMP at 0\u00B0 or 180\u00B0 producing equal or higher p_ped than static 120\u00B0 at the same current, across 3+ discharges.", font: "Arial", size: 22 }),
            ]),
            p([
                new TextRun({ text: "Falsified by: ", font: "Arial", size: 22, bold: true, color: "CC0000" }),
                new TextRun({ text: "The ouroboros orbit failing to close for the Combined protocol after 10+ ELM cycles.", font: "Arial", size: 22 }),
            ]),
            p("Each falsification kills a specific prediction cleanly. The underlying framework makes additional testable predictions (pe_max/pe_min = 3, 12-step Coxeter staircase, 42%/58% transport split, ELM floor = 1/72) that can be tested independently."),

            // ================================================================
            // 8. WHAT NOT TO DO
            // ================================================================
            heading("8. What NOT To Do"),
            p("The following strategies are predicted to be counterproductive, based on the torsion tunnel analysis (Paper 5, Sec. 6.5):"),

            new Table({
                width: { size: CONTENT_W, type: WidthType.DXA },
                columnWidths: [3000, 3000, 3360],
                rows: [
                    new TableRow({ children: [
                        headerCell("Strategy", 3000, "CC0000"),
                        headerCell("Problem", 3000, "CC0000"),
                        headerCell("Mechanism", 3360, "CC0000"),
                    ]}),
                    new TableRow({ children: [
                        cell("Static RMP suppression", { width: 3000, shading: LIGHT_RED, bold: true }),
                        cell("Severs torsion tunnel", { width: 3000, shading: LIGHT_RED }),
                        cell("Breaks \u03C9_A + \u03C9_B = 0 bipartite resonance", { width: 3360, shading: LIGHT_RED }),
                    ]}),
                    new TableRow({ children: [
                        cell("Constant heating", { width: 3000, shading: LIGHT_RED, bold: true }),
                        cell("No frequency structure", { width: 3000, shading: LIGHT_RED }),
                        cell("Cannot lock to Coxeter period", { width: 3360, shading: LIGHT_RED }),
                    ]}),
                    new TableRow({ children: [
                        cell("Drive outside window", { width: 3000, shading: LIGHT_RED, bold: true }),
                        cell("Crash or extinction", { width: 3000, shading: LIGHT_RED }),
                        cell("Above D_ign: crash. Below D_th: no cascade", { width: 3360, shading: LIGHT_RED }),
                    ]}),
                    new TableRow({ children: [
                        cell("Wrong RMP frequency", { width: 3000, shading: LIGHT_RED, bold: true }),
                        cell("Tunnel decoherence", { width: 3000, shading: LIGHT_RED }),
                        cell("Non-Coxeter period destroys cycling closure", { width: 3360, shading: LIGHT_RED }),
                    ]}),
                ],
            }),

            // ================================================================
            // 9. EXISTING EVIDENCE
            // ================================================================
            new Paragraph({ children: [new PageBreak()] }),
            heading("9. Existing Evidence"),
            p("The framework has preliminary experimental contact from published data:"),

            new Table({
                width: { size: CONTENT_W, type: WidthType.DXA },
                columnWidths: [2000, 2000, 2000, 1800, 1560],
                rows: [
                    new TableRow({ children: [
                        headerCell("Machine", 2000, BLUE),
                        headerCell("Measurement", 2000, BLUE),
                        headerCell("Value", 2000, BLUE),
                        headerCell("Predicted", 1800, BLUE),
                        headerCell("Deviation", 1560, BLUE),
                    ]}),
                    ...[
                        ["ASDEX-U", "pe ratio", "2.85\u20133.15", "3.0", "<5%"],
                        ["DIII-D", "pe ratio", "~3.1", "3.0", "~3%"],
                        ["Pegasus (A=1.1)", "pe ratio", "2.9\u20133.2", "3.0", "<7%"],
                        ["ASDEX-U", "\u03C4_E/T_ELM", "4.000", "4.0", "exact"],
                        ["ITER (pred.)", "\u03C4_E/T_ELM", "4.000", "4.0", "exact"],
                        ["JET", "\u03C4_E/T_ELM", "4.167", "4.0", "4%"],
                        ["6 tokamaks", "CV of ratio", "3.3%", "0%", "excellent"],
                    ].map(([machine, meas, val, pred, dev]) =>
                        new TableRow({ children: [
                            cell(machine, { width: 2000, shading: GRAY }),
                            cell(meas, { width: 2000 }),
                            cell(val, { width: 2000, align: AlignmentType.CENTER }),
                            cell(pred, { width: 1800, align: AlignmentType.CENTER, bold: true }),
                            cell(dev, { width: 1560, align: AlignmentType.CENTER }),
                        ]})
                    ),
                ],
            }),

            // ================================================================
            // 10. MACHINE-SPECIFIC PARAMETERS
            // ================================================================
            heading("10. Machine-Specific Parameters"),

            new Table({
                width: { size: CONTENT_W, type: WidthType.DXA },
                columnWidths: [1600, 1100, 1100, 1200, 1200, 1200, 960],
                rows: [
                    new TableRow({ children: [
                        headerCell("Machine", 1600, BLUE),
                        headerCell("\u03C4_E (s)", 1100, BLUE),
                        headerCell("T_ELM (s)", 1100, BLUE),
                        headerCell("f_Fgate (Hz)", 1200, BLUE),
                        headerCell("T_step (ms)", 1200, BLUE),
                        headerCell("\u0394P/P", 1200, BLUE),
                        headerCell("RMP", 960, BLUE),
                    ]}),
                    ...[
                        ["ITER", "3.800", "0.950", "1.05", "79", "1/3", "3 rows"],
                        ["JET", "0.500", "0.120", "8.33", "10", "1/3", "EFCC"],
                        ["ASDEX-U", "0.100", "0.025", "40.0", "2.1", "1/3", "B-coils"],
                        ["DIII-D", "0.060", "0.015", "66.7", "1.3", "1/3", "I-coils"],
                        ["KSTAR", "0.300", "0.075", "13.3", "6.3", "1/3", "3 rows"],
                        ["MAST-U", "0.015", "0.004", "267", "0.3", "1/3", "ELM coils"],
                    ].map(([machine, tau, telm, f, tstep, dp, rmp]) =>
                        new TableRow({ children: [
                            cell(machine, { width: 1600, shading: GRAY, bold: true }),
                            cell(tau, { width: 1100, align: AlignmentType.CENTER }),
                            cell(telm, { width: 1100, align: AlignmentType.CENTER }),
                            cell(f, { width: 1200, align: AlignmentType.CENTER }),
                            cell(tstep, { width: 1200, align: AlignmentType.CENTER }),
                            cell(dp, { width: 1200, align: AlignmentType.CENTER }),
                            cell(rmp, { width: 960, align: AlignmentType.CENTER }),
                        ]})
                    ),
                ],
            }),

            p([
                new TextRun({ text: "Note: ", font: "Arial", size: 20, bold: true, italic: true }),
                new TextRun({ text: "\u0394P/P = 1/3 is universal across all machines \u2014 set by the 24-cell spectral gap, not by device size.", font: "Arial", size: 20, italic: true }),
            ], { before: 80 }),

            // ================================================================
            // 11. MATHEMATICAL BASIS
            // ================================================================
            heading("11. Mathematical Basis"),
            p("The combined protocol derives from:"),

            new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 100, after: 80 }, children: [
                new TextRun({ text: "The Fano plane: ", font: "Arial", size: 22, bold: true }),
                new TextRun({ text: "7 points, 7 lines, each line a triple. Automorphism group PSL(2,7) = GL(3,2), governing the merkabit ternary architecture and the Z62 tunnel.", font: "Arial", size: 22 }),
            ]}),
            new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "Octonion multiplication: ", font: "Arial", size: 22, bold: true }),
                new TextRun({ text: "Each Fano line defines a quaternionic subalgebra. Crossing between lines generates the associator \u2014 the non-associative surplus that enhances confinement.", font: "Arial", size: 22 }),
            ]}),
            new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "E\u2086 Coxeter structure: ", font: "Arial", size: 22, bold: true }),
                new TextRun({ text: "h = 12 determines the cycling period. The 24-cell spectral gap (1/3) determines amplitude. The breathing window ratio 4/3 determines the ignition bounds.", font: "Arial", size: 22 }),
            ]}),
            new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "The F-gate mechanism (Paper 5): ", font: "Arial", size: 22, bold: true }),
                new TextRun({ text: "Frequency-locked heating produces the ouroboros orbit \u2014 a stable limit cycle in (phi, D_eff) phase space. The P-gate closes the loop.", font: "Arial", size: 22 }),
            ]}),
            new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "Torsion tunnel preservation: ", font: "Arial", size: 22, bold: true }),
                new TextRun({ text: "Dynamic Fano cycling maintains \u03C9_A + \u03C9_B = 0 (bipartite resonance). Static RMP breaks it. This is why the combined protocol works and static RMP is counterproductive.", font: "Arial", size: 22 }),
            ]}),
            new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { before: 80, after: 80 }, children: [
                new TextRun({ text: "Enzyme catalytic framework (Paper 19): ", font: "Arial", size: 22, bold: true }),
                new TextRun({ text: "The octonionic reservoir is catalytic \u2014 geometry facilitates the energy transfer without being consumed. 1000-cycle simulation: reservoir unchanged to machine precision.", font: "Arial", size: 22 }),
            ]}),

            p("Full derivation: Papers 5, 17\u201319, Merkabit Research Series (preprints, March 2026)."),
            p("Simulation code: unified_fano_fgate_simulation.py (publicly available)."),

            // ================================================================
            // 12. OPEN INVITATION
            // ================================================================
            new Paragraph({ children: [new PageBreak()] }),
            heading("12. Open Invitation"),
            p([
                new TextRun({ text: "To every fusion research group in the world:", font: "Arial", size: 24, bold: true, italic: true, color: DARK }),
            ], { before: 200 }),

            p("This protocol is yours. Test it. Publish the results. If it works, publish that. If it fails, publish that too \u2014 a clean falsification is as valuable as a confirmation."),
            p("The first team to run the test is invited to co-author the joint publication with full credit for the experimental work. Multiple teams testing independently on different machines strengthens the result for everyone."),
            p("Fusion has been 30 years away for 70 years. Perhaps it is time to try something that has never been tried: a specific algebraic prediction with zero free parameters, tested openly across every machine that can run it."),
            p("The lookup table is 12 rows long. The heating modulation is one sine wave. The phase feedback is one gain knob. The coil hardware already exists. The heating systems already exist. The test takes one afternoon."),

            p("", { before: 200 }),
            new Paragraph({
                alignment: AlignmentType.CENTER,
                border: { top: { style: BorderStyle.SINGLE, size: 8, color: GOLD, space: 1 } },
                spacing: { before: 200, after: 200 },
                children: [new TextRun({ text: "The fuel was always there. The geometry just tells the plasma how to burn it.", font: "Arial", size: 24, bold: true, italic: true, color: DARK })],
            }),

            p("", { before: 100 }),
            p("Merkabit Research Program \u2022 Open Science \u2022 March 2026", { align: AlignmentType.CENTER, size: 20, color: "888888" }),
            p("Papers 5, 17\u201319: github.com/selinaserephina-star/plasma_is_the_weak_force", { align: AlignmentType.CENTER, size: 20, color: "888888" }),
            p("Simulation: scripts/unified_fano_fgate_simulation.py", { align: AlignmentType.CENTER, size: 20, color: "888888", italic: true }),
        ],
    }],
});

// Generate
const outPath = "C:/Users/selin/OneDrive/Desktop/fusion 17 & 18/Fano_Cycling_RMP_Protocol_v2.docx";
Packer.toBuffer(doc).then(buffer => {
    fs.writeFileSync(outPath, buffer);
    console.log(`Protocol v2 saved to: ${outPath}`);
    console.log(`Size: ${(buffer.length / 1024).toFixed(1)} KB`);
});
