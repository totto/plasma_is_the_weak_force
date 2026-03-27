const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
        HeadingLevel, BorderStyle, WidthType, ShadingType, AlignmentType,
        Header, Footer, PageNumber, PageBreak } = require("docx");

const border = { style: BorderStyle.SINGLE, size: 1, color: "999999" };
const borders = { top: border, bottom: border, left: border, right: border };
const headerShading = { fill: "1B3A5C", type: ShadingType.CLEAR };
const altShading = { fill: "F2F7FB", type: ShadingType.CLEAR };
const noShading = { fill: "FFFFFF", type: ShadingType.CLEAR };
const margins = { top: 60, bottom: 60, left: 100, right: 100 };

function headerCell(text, width) {
    return new TableCell({
        borders, width: { size: width, type: WidthType.DXA },
        shading: headerShading, margins,
        verticalAlign: "center",
        children: [new Paragraph({ alignment: AlignmentType.LEFT,
            children: [new TextRun({ text, bold: true, font: "Arial", size: 18, color: "FFFFFF" })] })]
    });
}

function cell(text, width, shade, opts = {}) {
    const runs = [];
    if (opts.bold) {
        runs.push(new TextRun({ text, bold: true, font: "Arial", size: 17 }));
    } else if (opts.mono) {
        runs.push(new TextRun({ text, font: "Consolas", size: 16 }));
    } else {
        runs.push(new TextRun({ text, font: "Arial", size: 17 }));
    }
    return new TableCell({
        borders, width: { size: width, type: WidthType.DXA },
        shading: shade ? altShading : noShading, margins,
        children: [new Paragraph({ children: runs })]
    });
}

// Column widths: # | Script | Section | Description
// Total = 9360 (US Letter 1" margins)
const W = [500, 3200, 1200, 4460];

function dataRow(num, script, section, desc, alt) {
    return new TableRow({ children: [
        cell(num, W[0], alt), cell(script, W[1], alt, { mono: true }),
        cell(section, W[2], alt), cell(desc, W[3], alt)
    ]});
}

function headerRow() {
    return new TableRow({ children: [
        headerCell("#", W[0]), headerCell("Script / File", W[1]),
        headerCell("Section", W[2]), headerCell("Description", W[3])
    ]});
}

function sectionHeading(text) {
    return new Paragraph({
        spacing: { before: 300, after: 120 },
        children: [new TextRun({ text, bold: true, font: "Arial", size: 24, color: "1B3A5C" })]
    });
}

function subNote(text) {
    return new Paragraph({
        spacing: { before: 60, after: 200 },
        children: [new TextRun({ text, font: "Arial", size: 17, italics: true, color: "555555" })]
    });
}

// ─── DATA TABLES ───

const table1rows = [
    ["1", "paper17_weak_fusion_simulation.py", "Sec. 3", "Z\u2086\u2082 weak coupling, g_A, Lawson criterion, Fano cross-sections (Q1\u2013Q5)"],
    ["2", "paper17_gA_verification.py", "Sec. 3.2", "Axial coupling g_A = \u221A(13/8) from PSL(2,7) character table"],
    ["3", "paper17_gA_experimental_landscape.py", "Sec. 3.2", "PERKEO III vs aCORN tension, PDG values, Nab projection"],
    ["4", "paper17_z62_tunnel.py", "Sec. 3.3", "Z\u2086\u2082 tunnel dynamics: B\u2083\u2081/Z\u2086\u2082/T\u2087\u2085 strata, pe oscillation"],
    ["5", "paper17_alpha_ratio_test.py", "Sec. 3.4", "\u03B1_ELM/\u03B1_LH = 3 test protocol across machines"],
    ["6", "paper17_fusion_intervention_test.py", "Sec. 3.5", "IPB98 exponents, ELM floor 1/72, Q threshold test"],
    ["7", "paper17_fgate_control_protocol.py", "Sec. 6", "F-gate engineering spec: frequency, tolerance, waveform shape"],
    ["8", "paper17_fgate_stress_test.py", "Sec. 6.1", "0D plasma model stress test under F-gate modulation"],
    ["9", "paper17_delivery_channel.py", "Sec. 6.3", "Edge delivery analysis: RMP coil geometry + ECRH coupling"],
    ["10", "paper17_cavedon_z62_test.py", "Sec. 3.6", "Real ASDEX-Upgrade data test (Cavedon et al. 2019, shot #34430)"],
    ["11", "paper17_pegasus_z62_test.py", "Sec. 3.6", "Real Pegasus-III data test (Thome et al. 2016, Thomson scattering)"],
];

const table2rows = [
    ["12", "paper18/fano_cycling_protocol.py", "Sec. 4.2", "12-step alternating-phase RMP protocol over 7 Fano lines"],
    ["13", "paper18/octonionic_nonassociativity.py", "Sec. 4.1", "Full octonionic algebra: associator computation, Fano structure"],
    ["14", "paper18/counter_rotating_plasma_sim.py", "Sec. 4.3", "Counter-rotating plasma: Regime C baseline, Q enhancement factor"],
    ["15", "paper18/energy_accounting_closure.py", "Sec. 4.4", "Energy accounting closure: input = output + stored (to machine precision)"],
    ["16", "paper18/Q_factor_test.py", "Sec. 4.5", "Q-factor comparison: octonionic boundary vs classical quaternionic"],
    ["17", "paper18/reservoir_stability_test.py", "Sec. 5.2", "1000-cycle enzyme endurance test (Fig. 6)"],
];

const table3rows = [
    ["18", "paper19/elm_42_58_split_test.py", "Sec. 5.1", "Transport/stability 42%/58% phase split from Fano plane geometry"],
    ["19", "paper19/elm_floor_theorem_test.py", "Sec. 5.3", "ELM floor theorem: W_ELM(min)/W_stored \u2265 1/72"],
    ["20", "paper19/q95_dependence_analysis.py", "Sec. 5.4", "q95 dependence: safety factor scaling across machines"],
];

const table4rows = [
    ["21", "fusion_ignition_simulation.py", "Sec. 6", "Paper 5 foundation: breathing window, ignition threshold derivation"],
    ["22", "fusion_modules/module6_breathing_window.py", "Sec. 6.2", "Breathing window [D_th, D_ign], ratio = 4/3 (algebraic proof)"],
    ["23", "fusion_modules/module7_lawson_gap.py", "Sec. 6.4", "Lawson gap: L_eff vs L_classical (4.7% residual = plasma physics)"],
    ["24", "fusion_modules/module9_universal_confinement.py", "Sec. 6.5", "Universal confinement ratio r = 311/100 from E\u2086 dimensions"],
    ["25", "fusion_modules/counter_rotating_plasma_original.py", "Sec. 4.3", "Original counter-rotating baseline (pre-Fano cycling)"],
    ["26", "shared/module7_iter_frequency.py", "Sec. 6.3", "ITER physical frequency recommendation for F-gate drive"],
];

const table5rows = [
    ["27", "unified_fano_fgate_simulation.py", "Sec. 7", "5-regime unified simulation: A(baseline), B(static RMP), C(F-gate), D(Fano), E(combined)"],
    ["28", "generate_unified_paper_figures.py", "All", "Generates Figs. 1\u20138 for the unified paper"],
    ["29", "create_unified_fusion_paper.js", "\u2014", "Document generation script (this paper)"],
    ["30", "create_protocol_v2.js", "Sec. 9", "Fano-cycling RMP protocol v2 (standalone engineering document)"],
];

const table6rows = [
    ["31", "foundations/octonionic_nonassociativity.py", "Sec. 4.1", "Octonionic algebra fundamentals: multiplication table, associator"],
    ["32", "foundations/cswap_coupling_simulation.py", "Sec. 3.3", "C-SWAP tunnel operator: inter-merkabit coupling, trit selectivity"],
    ["33", "foundations/standing_wave_breaking.py", "Sec. 3.1", "Standing wave breaking mechanics on S\u00B3\u00D7S\u00B3"],
    ["34", "foundations/zero_point_energy_harvest.py", "Sec. 5.2", "Zero-point energy harvest: enzyme catalytic extraction protocol"],
];

const table7rows = [
    ["35", "data_exploration/pegasus_extract.py", "Sec. 3.6", "Pegasus-III Thomson scattering data extraction"],
    ["36", "data_exploration/pegasus_ratio_test.py", "Sec. 3.6", "Pegasus pe_ped ratio test (Fig. in outputs)"],
    ["37", "data_exploration/mast_level2_elm.py", "Sec. 3.6", "MAST Level 2 ELM database analysis"],
    ["38", "data_exploration/mast_elm_analysis.py", "Sec. 3.6", "MAST comprehensive ELM analysis (multi-shot)"],
    ["39", "data_exploration/loarte_multimachine_elm.py", "Sec. 3.6", "Loarte multi-machine ELM database (\u03C4_E/T_ELM across 6 machines)"],
    ["40", "elm_cavedon/kww_elm_final.py", "Sec. 3.6", "KWW stretched-exponential fit to ELM recovery (Cavedon ASDEX data)"],
    ["41", "elm_cavedon/kww_tail_analysis.py", "Sec. 3.6", "KWW tail behaviour: late-time pedestal recovery dynamics"],
];

function makeTable(rows) {
    return new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: W,
        rows: [
            headerRow(),
            ...rows.map((r, i) => dataRow(r[0], r[1], r[2], r[3], i % 2 === 1))
        ]
    });
}

// ─── EXTERNAL DATA TABLE ───
const DW = [500, 2800, 2200, 3860];

function dataHeaderRow2() {
    return new TableRow({ children: [
        headerCell("#", DW[0]), headerCell("Source", DW[1]),
        headerCell("Reference", DW[2]), headerCell("What It Provides", DW[3])
    ]});
}

function dataRow2(num, source, ref, desc, alt) {
    return new TableRow({ children: [
        cell(num, DW[0], alt), cell(source, DW[1], alt, { bold: true }),
        cell(ref, DW[2], alt), cell(desc, DW[3], alt)
    ]});
}

const extDataRows = [
    ["D1", "ASDEX-Upgrade #34430", "Cavedon et al. 2019 (Rev. Sci. Instrum.)", "Edge pe profiles, ELM-resolved Thomson scattering, \u03C4_E/T_ELM"],
    ["D2", "Pegasus-III Thomson", "Thome et al. 2016", "Low-A tokamak pe_ped profiles, ratio-of-3 test at extreme geometry"],
    ["D3", "MAST ELM database", "MAST public Level 2 data", "Multi-shot ELM statistics, pedestal heights, crash fractions"],
    ["D4", "Loarte multi-machine", "Loarte et al. 2003 (PPCF)", "\u03C4_E/T_ELM = 4 across JET, ASDEX-U, DIII-D, MAST, NSTX, Alcator C-Mod"],
    ["D5", "IPB98(y,2) scaling", "ITER Physics Basis 1999", "Confinement scaling exponents for IPB98 comparison"],
    ["D6", "PDG g_A values", "Particle Data Group 2024", "Axial coupling constant: 1.2754(13) vs PSL(2,7) prediction \u221A(13/8)"],
    ["D7", "PERKEO III / aCORN", "M\u00E4rkisch et al. 2019 / Hassan et al. 2020", "g_A tension: 1.27641(56) vs 1.2764(11), bracket \u221A(13/8) = 1.2748"],
];

const extDataTable = new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: DW,
    rows: [
        dataHeaderRow2(),
        ...extDataRows.map((r, i) => dataRow2(r[0], r[1], r[2], r[3], i % 2 === 1))
    ]
});

// ─── OUTPUT FILES TABLE ───
const OW = [500, 3800, 5060];

function outHeaderRow() {
    return new TableRow({ children: [
        headerCell("#", OW[0]), headerCell("Output File", OW[1]),
        headerCell("Contents", OW[2])
    ]});
}

function outRow(num, file, desc, alt) {
    return new TableRow({ children: [
        cell(num, OW[0], alt), cell(file, OW[1], alt, { mono: true }),
        cell(desc, OW[2], alt)
    ]});
}

const outputRows = [
    ["O1", "paper17_weak_fusion_output.txt", "Q1\u2013Q5 results: weak coupling, g_A, Lawson, Fano, cross-sections"],
    ["O2", "paper17_gA_verification_output.txt", "g_A = \u221A(13/8) = 1.27475 vs PDG 1.2754(13)"],
    ["O3", "paper17_gA_landscape_output.txt", "PERKEO III, aCORN, Nab experimental landscape"],
    ["O4", "paper17_fusion_intervention_output.txt", "IPB98 exponent test, ELM floor, Q threshold"],
    ["O5", "paper17_fgate_protocol_output.txt", "F-gate engineering parameters: f, \u0394f, waveform"],
    ["O6", "paper17_fgate_stress_test_output.txt", "0D plasma model: 5-regime comparison results"],
    ["O7", "paper17_delivery_channel_output.txt", "RMP + ECRH delivery channel analysis"],
    ["O8", "paper17_z62_tunnel_output.txt", "Z\u2086\u2082 tunnel dynamics: oscillation, strata boundaries"],
    ["O9", "paper17_alpha_ratio_test_output.txt", "\u03B1_ELM/\u03B1_LH = 3 test across machines"],
    ["O10", "paper17_cavedon_z62_test_output.txt", "ASDEX #34430 pe_ped ratio and ELM statistics"],
    ["O11", "paper17_pegasus_z62_test_output.txt", "Pegasus pe_ped ratio at low aspect ratio"],
];

const outputTable = new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: OW,
    rows: [
        outHeaderRow(),
        ...outputRows.map((r, i) => outRow(r[0], r[1], r[2], i % 2 === 1))
    ]
});

// ─── FIGURES TABLE ───
const FW = [500, 2600, 1400, 4860];

function figHeaderRow() {
    return new TableRow({ children: [
        headerCell("Fig.", FW[0]), headerCell("File", FW[1]),
        headerCell("Placement", FW[2]), headerCell("Caption Summary", FW[3])
    ]});
}

function figRow(num, file, place, desc, alt) {
    return new TableRow({ children: [
        cell(num, FW[0], alt, { bold: true }), cell(file, FW[1], alt, { mono: true }),
        cell(place, FW[2], alt), cell(desc, FW[3], alt)
    ]});
}

const figRows = [
    ["1", "fig1_z62_tunnel.png", "Sec. 3", "Z\u2086\u2082 tunnel: B\u2083\u2081/Z\u2086\u2082/T\u2087\u2085 strata with pe ratio = 93/31 = 3"],
    ["2", "fig2_fano_plane.png", "Sec. 4.1", "Fano plane PG(2,2): flags/anti-flags, forward (W\u207A) and inverse (W\u207B) orientations"],
    ["3", "fig3_breathing_window.png", "Sec. 6.2", "F-gate breathing window [D_th, D_ign] with 4/3 ratio; ouroboros orbit closure"],
    ["4", "fig4_regime_comparison.png", "Sec. 7", "5-regime bar charts: Q, W_ped, window occupancy (E \u2265 D \u2265 C)"],
    ["5", "fig5_three_number_cycle.png", "Sec. 8.2", "Catalytic cycle: 1/3 \u2192 4/3 \u2192 3. Product = dim(\u210D) = 4"],
    ["6", "fig6_enzyme_closure.png", "Sec. 5.2", "Reservoir stability over 1000 cycles; gain vs extraction rate"],
    ["7", "fig7_rmp_coil_phases.png", "Sec. 6.3", "12-step Fano-cycling coil phases: 120\u00B0 separation, forward/inverse switch"],
    ["8", "fig8_flags_antiflags.png", "Sec. 8", "21 flags (matter) vs 28 anti-flags (antimatter), ratio = 4/3"],
];

const figTable = new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: FW,
    rows: [
        figHeaderRow(),
        ...figRows.map((r, i) => figRow(r[0], r[1], r[2], r[3], i % 2 === 1))
    ]
});

// ─── DOCUMENT ───
const doc = new Document({
    styles: {
        default: { document: { run: { font: "Arial", size: 22 } } },
        paragraphStyles: [
            { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
                run: { size: 32, bold: true, font: "Arial", color: "1B3A5C" },
                paragraph: { spacing: { before: 360, after: 200 }, outlineLevel: 0 } },
            { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
                run: { size: 26, bold: true, font: "Arial", color: "2E75B6" },
                paragraph: { spacing: { before: 240, after: 160 }, outlineLevel: 1 } },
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
                children: [new TextRun({ text: "Unified Fusion Paper \u2014 Data & Scripts Reference", font: "Arial", size: 16, color: "888888", italics: true })]
            })] })
        },
        footers: {
            default: new Footer({ children: [new Paragraph({
                alignment: AlignmentType.CENTER,
                children: [new TextRun({ text: "Page ", font: "Arial", size: 16, color: "888888" }), new TextRun({ children: [PageNumber.CURRENT], font: "Arial", size: 16, color: "888888" })]
            })] })
        },
        children: [
            // TITLE
            new Paragraph({
                alignment: AlignmentType.CENTER, spacing: { after: 100 },
                children: [new TextRun({ text: "Data Sources, Scripts & Figures", bold: true, font: "Arial", size: 36, color: "1B3A5C" })]
            }),
            new Paragraph({
                alignment: AlignmentType.CENTER, spacing: { after: 60 },
                children: [new TextRun({ text: "The Plasma Is the Weak Force Boundary State: A Unified Protocol for Fusion Ignition", font: "Arial", size: 22, italics: true, color: "444444" })]
            }),
            new Paragraph({
                alignment: AlignmentType.CENTER, spacing: { after: 300 },
                children: [new TextRun({ text: "Repository: github.com/selinaserephina-star/plasma_is_the_weak_force", font: "Consolas", size: 18, color: "2E75B6" })]
            }),
            new Paragraph({
                spacing: { after: 200 },
                children: [new TextRun({ text: "All simulations are deterministic (seed = 42) and reproduce exactly from the repository. Every script, dataset, and output file used in the unified paper is catalogued below with its section mapping.", font: "Arial", size: 20 })]
            }),

            // TABLE 1: Z62 TUNNEL (Paper 17)
            new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Table A1. The Z\u2086\u2082 Tunnel (Section 3)")] }),
            subNote("Scripts deriving the PSL(2,7) three-stratum decomposition, pe ratio = 3, g_A, and real tokamak data validation."),
            makeTable(table1rows),

            new Paragraph({ children: [new PageBreak()] }),

            // TABLE 2: OCTONIONIC SURPLUS (Paper 18)
            new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Table A2. The Octonionic Surplus (Section 4)")] }),
            subNote("Scripts computing the associator, Fano-cycling protocol, and Q-factor enhancement from subalgebra crossing."),
            makeTable(table2rows),

            // TABLE 3: TOKAMAK AS ENZYME (Paper 19)
            new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Table A3. The Tokamak as Enzyme (Section 5)")] }),
            subNote("Scripts for the 42%/58% transport split, ELM floor theorem, and q95 dependence."),
            makeTable(table3rows),

            // TABLE 4: F-GATE & BREATHING WINDOW (Paper 5)
            new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Table A4. F-Gate & Breathing Window (Section 6)")] }),
            subNote("Scripts from Paper 5 foundation: breathing window ratio = 4/3 (algebraic), Lawson gap, universal confinement ratio."),
            makeTable(table4rows),

            new Paragraph({ children: [new PageBreak()] }),

            // TABLE 5: UNIFIED SIMULATION
            new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Table A5. Unified Simulation & Generation (Section 7)")] }),
            subNote("Scripts for the 5-regime comparison, figure generation, and document creation."),
            makeTable(table5rows),

            // TABLE 6: MERKABIT FOUNDATIONS
            new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Table A6. Merkabit Foundations")] }),
            subNote("Architectural scripts: octonionic algebra, C-SWAP tunnel operator, standing wave mechanics, zero-point harvest."),
            makeTable(table6rows),

            // TABLE 7: REAL DATA EXPLORATION
            new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Table A7. Real Tokamak Data Exploration")] }),
            subNote("Scripts analysing published experimental data from ASDEX-Upgrade, Pegasus-III, MAST, and multi-machine databases."),
            makeTable(table7rows),

            new Paragraph({ children: [new PageBreak()] }),

            // TABLE 8: EXTERNAL DATA SOURCES
            new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Table A8. External Data Sources")] }),
            subNote("Published experimental datasets and reference values used for validation. No proprietary data; all sources are publicly accessible."),
            extDataTable,

            // TABLE 9: OUTPUT FILES
            new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Table A9. Deterministic Output Files")] }),
            subNote("All outputs in outputs/ are generated with seed = 42 and are byte-reproducible from the repository scripts."),
            outputTable,

            new Paragraph({ children: [new PageBreak()] }),

            // TABLE 10: FIGURES
            new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Table A10. Figures")] }),
            subNote("All figures are generated by generate_unified_paper_figures.py and placed in figures/."),
            figTable,

            // SUMMARY
            new Paragraph({ heading: HeadingLevel.HEADING_1, spacing: { before: 400 }, children: [new TextRun("Summary Statistics")] }),
            new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: "Total scripts: 41", font: "Arial", size: 20 })] }),
            new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: "External data sources: 7", font: "Arial", size: 20 })] }),
            new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: "Deterministic output files: 11", font: "Arial", size: 20 })] }),
            new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: "Figures: 8", font: "Arial", size: 20 })] }),
            new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: "Free parameters: 0", font: "Arial", size: 20, bold: true })] }),
            new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: "Random seed: 42 (all simulations deterministic and reproducible)", font: "Arial", size: 20 })] }),
        ]
    }]
});

Packer.toBuffer(doc).then(buffer => {
    fs.writeFileSync("C:/Users/selin/Downloads/Unified_Paper_Data_Scripts_Table.docx", buffer);
    console.log("Created: C:/Users/selin/Downloads/Unified_Paper_Data_Scripts_Table.docx");
});
