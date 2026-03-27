const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
        HeadingLevel, BorderStyle, WidthType, ShadingType, AlignmentType,
        Header, Footer, PageNumber, PageBreak } = require("docx");

// Helper functions
function p(text, opts = {}) {
    const runs = [];
    // Parse text for italic markers *text*
    const parts = text.split(/(\*[^*]+\*)/g);
    for (const part of parts) {
        if (part.startsWith("*") && part.endsWith("*")) {
            runs.push(new TextRun({ text: part.slice(1, -1), font: "Arial", size: 20, italics: true, ...opts }));
        } else {
            runs.push(new TextRun({ text: part, font: "Arial", size: 20, ...opts }));
        }
    }
    return new Paragraph({ spacing: { after: opts.after || 160 }, indent: opts.hanging ? { left: 480, hanging: 480 } : undefined, children: runs });
}

function refEntry(tag, text) {
    // Build runs with formatting: [tag] then text with italics
    const runs = [new TextRun({ text: `[${tag}]  `, font: "Arial", size: 20, bold: true, color: "1B3A5C" })];
    // Parse for *italic* sections
    const parts = text.split(/(\*[^*]+\*)/g);
    for (const part of parts) {
        if (part.startsWith("*") && part.endsWith("*")) {
            runs.push(new TextRun({ text: part.slice(1, -1), font: "Arial", size: 20, italics: true }));
        } else {
            runs.push(new TextRun({ text: part, font: "Arial", size: 20 }));
        }
    }
    return new Paragraph({
        spacing: { after: 180 },
        indent: { left: 480, hanging: 480 },
        children: runs
    });
}

function sectionTitle(text) {
    return new Paragraph({
        heading: HeadingLevel.HEADING_1,
        children: [new TextRun({ text, bold: true, font: "Arial", size: 28, color: "1B3A5C" })]
    });
}

function subTitle(text) {
    return new Paragraph({
        heading: HeadingLevel.HEADING_2,
        children: [new TextRun({ text, bold: true, font: "Arial", size: 24, color: "2E75B6" })]
    });
}

const doc = new Document({
    styles: {
        default: { document: { run: { font: "Arial", size: 22 } } },
        paragraphStyles: [
            { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
                run: { size: 28, bold: true, font: "Arial", color: "1B3A5C" },
                paragraph: { spacing: { before: 360, after: 200 }, outlineLevel: 0 } },
            { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
                run: { size: 24, bold: true, font: "Arial", color: "2E75B6" },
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
                children: [new TextRun({ text: "Unified Fusion Paper \u2014 References", font: "Arial", size: 16, color: "888888", italics: true })]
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
                children: [new TextRun({ text: "References", bold: true, font: "Arial", size: 36, color: "1B3A5C" })]
            }),
            new Paragraph({
                alignment: AlignmentType.CENTER, spacing: { after: 300 },
                children: [new TextRun({ text: "The Plasma Is the Weak Force Boundary State: A Unified Protocol for Fusion Ignition", font: "Arial", size: 22, italics: true, color: "444444" })]
            }),

            // ═══════════════════════════════════════════
            // SECTION A: MERKABIT PAPER SERIES
            // ═══════════════════════════════════════════
            sectionTitle("A. Merkabit Paper Series (Stenberg 2026)"),
            new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: "The derivation chain from ternary computation to the plasma boundary protocol. All papers available on Zenodo.", font: "Arial", size: 18, italics: true, color: "666666" })] }),

            refEntry("0", "Stenberg, S. The Merkabit \u2014 A Ternary Computational Unit on the Eisenstein Lattice. Zenodo, 2026. DOI: 10.5281/zenodo.18925475 (v4)."),

            refEntry("1", "Stenberg, S. \u03B1 = 4/3 in Driven Coherent Systems Near Cooperative Threshold. Zenodo, 2026. DOI: 10.5281/zenodo.18980026."),

            refEntry("2", "Stenberg, S. A Single Geometric Constant Generates the Fine Structure Hierarchy. Zenodo, 2026. DOI: 10.5281/zenodo.18981288."),

            refEntry("5", "Stenberg, S. Fusion Ignition from E\u2086 Geometry: The Lawson Criterion, the F-gate Mechanism, and the Universal Confinement Ratio. Zenodo, 2026. DOI: 10.5281/zenodo.18984593."),

            refEntry("6", "Stenberg, S. Geometric Operator on the Eisenstein Lattice: GUE Classification, Bounded Spectrum, and the Merkabit as Irreducible Unit. Zenodo, 2026. DOI: 10.5281/zenodo.19075162."),

            refEntry("7", "Stenberg, S. The Riemann Zeros as Collapse Events of the Binary Architecture. Zenodo, 2026. DOI: 10.5281/zenodo.19053965."),

            refEntry("8", "Stenberg, S. The Merkabit Architecture and the Klein Quartic: Cyclotomic Unification of the Fine Structure Constant, the Riemann Zeros, and the Most Symmetric Riemann Surface. Zenodo, 2026. DOI: 10.5281/zenodo.19066587."),

            refEntry("9", "Stenberg, S. The Yang\u2013Mills Mass Gap as Orbit-Stabiliser Invariant of PSL(2,7) Holonomy, the Klein Quartic, and the Fano Plane. Zenodo, 2026. DOI: 10.5281/zenodo.19144885."),

            refEntry("10", "Stenberg, S. One Group, Four Faces: PSL(2,7) as the Unifying Invariant of the Fine Structure Constant, the Riemann Zeros, the Klein Quartic, and the Yang\u2013Mills Mass Gap. Zenodo, 2026. DOI: 10.5281/zenodo.19147064."),

            refEntry("11", "Stenberg, S. The Standard Model as S\u2083-Invariant Decomposition of PSL(2,7): Force Sectors, Confinement, and the Weinberg Angle from a Single Finite Group. Zenodo, 2026. DOI: 10.5281/zenodo.19150963."),

            refEntry("12", "Stenberg, S. The W Boson as Algebraic Inversion: Charge Conjugation, the Z\u2082-Bundle Structure of the Weinberg Sector, and the Decomposition m_W/v = [N_c(h+4) \u2212 1]/h\u00B2. Zenodo, 2026. DOI: 10.5281/zenodo.19153206."),

            refEntry("13", "Stenberg, S. The Standard Model Gauge Group from PSL(2,7): SU(3)\u00D7SU(2)\u00D7U(1) as Representation Theory of the Three-Stratum Decomposition of GL(3,\uD835\uDD3D\u2082). Zenodo, 2026. DOI: 10.5281/zenodo.19159718."),

            refEntry("14", "Stenberg, S. Matter Is Fano Incidence Geometry: The Gauge Algebra of the Standard Model as the Commutator Structure of B\u2083\u2081 in PSL(2,7). Zenodo, 2026. DOI: 10.5281/zenodo.19167413."),

            new Paragraph({ children: [new PageBreak()] }),

            // ═══════════════════════════════════════════
            // SECTION B: TOKAMAK / FUSION
            // ═══════════════════════════════════════════
            sectionTitle("B. Tokamak Physics and Fusion Data"),

            subTitle("B.1 ELM and Pedestal Physics"),

            refEntry("Cav19", "Cavedon, M. et al. A fast edge charge exchange recombination spectroscopy system at the ASDEX Upgrade tokamak. *Rev. Sci. Instrum.* 90, 063102 (2019). Shot #34430."),

            refEntry("Loa03", "Loarte, A. et al. Characteristics of type I ELM energy and particle losses in existing devices and their extrapolation to ITER. *Plasma Phys. Control. Fusion* 45, 1549\u20131569 (2003). IAEA IT/P1-14."),

            refEntry("Sny04", "Snyder, P. B. et al. ELMs and constraints on the H-mode pedestal: peeling\u2013ballooning stability calculation and comparison with experiment. *Nucl. Fusion* 44, 320\u2013328 (2004)."),

            refEntry("Tho16", "Thome, K. E. et al. Pedestal structure and stability in low-aspect-ratio H-mode Pegasus plasmas. *Phys. Rev. Lett.* 116, 175001 (2016). Dataset DS2016-1."),

            refEntry("MAST", "MAST Experiment Team. MAST public Level 2 ELM database. Culham Centre for Fusion Energy. https://ccfe.ukaea.uk/"),

            subTitle("B.2 Confinement Scaling and L\u2013H Transition"),

            refEntry("IPB99", "ITER Physics Basis Editors. Chapter 2: Plasma confinement and transport. *Nucl. Fusion* 39, 2175\u20132249 (1999). IPB98(y,2) scaling law."),

            refEntry("Mar08", "Martin, Y. R. et al. Power requirement for accessing the H-mode in ITER. *J. Phys.: Conf. Ser.* 123, 012033 (2008). Also *Nucl. Fusion* 48, 065002."),

            new Paragraph({ children: [new PageBreak()] }),

            // ═══════════════════════════════════════════
            // SECTION C: NUCLEAR / PARTICLE PHYSICS
            // ═══════════════════════════════════════════
            sectionTitle("C. Nuclear and Particle Physics"),

            subTitle("C.1 Neutron Beta Decay (\u03B2-Asymmetry Experiments)"),

            refEntry("M\u00E4r19", "M\u00E4rkisch, B. et al. Measurement of the weak axial-vector coupling constant in the decay of free neutrons using a pulsed cold neutron beam. *Phys. Rev. Lett.* 122, 242501 (2019). PERKEO III: g_A = 1.27641 \u00B1 0.00056."),

            refEntry("Mun13", "Mund, D. et al. Determination of the weak axial vector coupling \u03BB = g_A/g_V from a measurement of the \u03B2-asymmetry parameter A in neutron beta decay. *Phys. Rev. Lett.* 110, 172502 (2013). PERKEO II: g_A = 1.2761 \u00B1 0.0014."),

            refEntry("Bro18", "Brown, M. A. P. et al. New result for the neutron \u03B2-asymmetry parameter A\u2080 from UCNA. *Phys. Rev. C* 97, 035505 (2018). UCNA: g_A = 1.2772 \u00B1 0.0020."),

            refEntry("Men13", "Mendenhall, M. P. et al. Precision measurement of the neutron \u03B2-decay asymmetry. *Phys. Rev. C* 87, 032501 (2013). UCNA: g_A = 1.2756 \u00B1 0.0030."),

            subTitle("C.2 Neutron Beta Decay (a-Coefficient Experiments)"),

            refEntry("Has20", "Hassan, O. et al. Measurement of the neutron decay electron-neutrino angular correlation by the aCORN experiment. *Phys. Rev. C* 101, 055506 (2020). aCORN: g_A = 1.2686 \u00B1 0.0025."),

            refEntry("Bec20", "Beck, M. et al. Improved determination of the \u03B2\u2013\u03BD_e angular correlation coefficient a from the aSPECT experiment. *Phys. Rev. C* 101, 055506 (2020). aSPECT: g_A = 1.2677 \u00B1 0.0028."),

            subTitle("C.3 Reference Compilations"),

            refEntry("PDG24", "Particle Data Group. Review of Particle Physics 2024. *Phys. Rev. D* 110, 030001 (2024). g_A = 1.2754 \u00B1 0.0013 (recommended)."),

            refEntry("FLAG24", "Flavour Lattice Averaging Group (FLAG). FLAG Review 2024. *Eur. Phys. J. C* (2024). Lattice QCD: g_A = 1.246 \u00B1 0.028 (N_f = 2+1+1 average)."),

            new Paragraph({ children: [new PageBreak()] }),

            // ═══════════════════════════════════════════
            // SECTION D: MATHEMATICAL / GROUP THEORY
            // ═══════════════════════════════════════════
            sectionTitle("D. Mathematical Foundations"),

            refEntry("Kle78", "Klein, F. \u00DCber die Transformation siebenter Ordnung der elliptischen Functionen. *Math. Ann.* 14, 428\u2013471 (1878). The Klein quartic and PSL(2,7)."),

            refEntry("McK80", "McKay, J. Graphs, singularities, and finite groups. *Proc. Sympos. Pure Math.* 37, 183\u2013186 (1980). The McKay correspondence: binary polyhedral groups \u2194 ADE Dynkin diagrams."),

            refEntry("Cox34", "Coxeter, H. S. M. Discrete groups generated by reflections. *Ann. Math.* 35, 588\u2013621 (1934). Coxeter groups, Coxeter number h."),

            refEntry("Bae02", "Baez, J. C. The octonions. *Bull. Amer. Math. Soc.* 39, 145\u2013205 (2002). Comprehensive review of octonionic algebra, Fano plane, and non-associativity."),

            // ═══════════════════════════════════════════
            // SECTION E: KWW / COOPERATIVE DYNAMICS
            // ═══════════════════════════════════════════
            sectionTitle("E. Stretched-Exponential and Cooperative Dynamics"),

            refEntry("KWW", "Kohlrausch, R. Theorie des elektrischen R\u00FCckstandes in der Leidener Flasche. *Ann. Phys.* 167, 179\u2013214 (1854). Williams, G. & Watts, D. C. Non-symmetrical dielectric relaxation behaviour arising from a simple empirical decay function. *Trans. Faraday Soc.* 66, 80\u201385 (1970). The stretched exponential \u03A6(t) = exp[\u2212(t/\u03C4)^\u03B2]."),

            refEntry("Pal84", "Palmer, R. G. et al. Models of hierarchically constrained dynamics for glassy relaxation. *Phys. Rev. Lett.* 53, 958\u2013961 (1984). Hierarchical relaxation and cooperative threshold."),

            new Paragraph({ children: [new PageBreak()] }),

            // ═══════════════════════════════════════════
            // SECTION F: CROSS-REFERENCE TABLE
            // ═══════════════════════════════════════════
            sectionTitle("F. Reference\u2013Section Cross-Map"),

            new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: "Which references are cited in which sections of the unified paper.", font: "Arial", size: 18, italics: true, color: "666666" })] }),

            (() => {
                const border = { style: BorderStyle.SINGLE, size: 1, color: "999999" };
                const borders = { top: border, bottom: border, left: border, right: border };
                const hShade = { fill: "1B3A5C", type: ShadingType.CLEAR };
                const alt = { fill: "F2F7FB", type: ShadingType.CLEAR };
                const no = { fill: "FFFFFF", type: ShadingType.CLEAR };
                const m = { top: 60, bottom: 60, left: 100, right: 100 };
                const W = [1800, 3000, 4560];

                function hc(text, w) {
                    return new TableCell({ borders, width: { size: w, type: WidthType.DXA }, shading: hShade, margins: m,
                        children: [new Paragraph({ children: [new TextRun({ text, bold: true, font: "Arial", size: 18, color: "FFFFFF" })] })] });
                }
                function rc(text, w, isAlt, opts = {}) {
                    return new TableCell({ borders, width: { size: w, type: WidthType.DXA }, shading: isAlt ? alt : no, margins: m,
                        children: [new Paragraph({ children: [new TextRun({ text, font: "Arial", size: 17, ...opts })] })] });
                }

                const rows = [
                    ["Sec. 2 (Introduction)", "[0]\u2013[14]", "Full derivation chain from Eisenstein lattice to PSL(2,7)"],
                    ["Sec. 3 (Z\u2086\u2082 Tunnel)", "[Cav19] [Tho16] [Loa03] [Sny04] [IPB99]", "pe ratio, \u03C4_E/T_ELM, real data validation"],
                    ["Sec. 3.2 (g_A)", "[M\u00E4r19] [Mun13] [Bro18] [Men13] [Has20] [Bec20] [PDG24] [FLAG24]", "Axial coupling constant: all experiments + theory"],
                    ["Sec. 4 (Octonionic Surplus)", "[Bae02] [9] [14]", "Fano plane, associator, non-associativity"],
                    ["Sec. 5 (Tokamak as Enzyme)", "[14] [KWW]", "Catalytic framework, flags/anti-flags"],
                    ["Sec. 6 (F-Gate Protocol)", "[5] [Mar08] [IPB99]", "Breathing window, L\u2013H threshold, confinement scaling"],
                    ["Sec. 7 (Simulation)", "[5] [IPB99]", "0D plasma model, 5-regime comparison"],
                    ["Sec. 8 (Threshold = Ratio)", "[14] [1] [Bae02]", "28/21 = 4/3, baryogenesis analogy"],
                    ["Sec. 9 (The Test)", "[Cav19] [Loa03] [MAST]", "Experimental protocol, machine requirements"],
                    ["Sec. 10 (Honest Assessment)", "[IPB99] [Sny04]", "What we don\u2019t know, MHD stability gap"],
                ];

                return new Table({
                    width: { size: 9360, type: WidthType.DXA },
                    columnWidths: W,
                    rows: [
                        new TableRow({ children: [hc("Section", W[0]), hc("References", W[1]), hc("What They Provide", W[2])] }),
                        ...rows.map((r, i) => new TableRow({ children: [
                            rc(r[0], W[0], i % 2 === 1, { bold: true }),
                            rc(r[1], W[1], i % 2 === 1),
                            rc(r[2], W[2], i % 2 === 1)
                        ]}))
                    ]
                });
            })(),

            // SUMMARY
            new Paragraph({ spacing: { before: 400, after: 100 }, children: [new TextRun({ text: "Summary", bold: true, font: "Arial", size: 24, color: "1B3A5C" })] }),
            new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: "Merkabit series (this work): 13 papers [0]\u2013[14]", font: "Arial", size: 20 })] }),
            new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: "Tokamak / fusion experiments: 7 references", font: "Arial", size: 20 })] }),
            new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: "Nuclear / particle physics: 8 references", font: "Arial", size: 20 })] }),
            new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: "Mathematical foundations: 4 references", font: "Arial", size: 20 })] }),
            new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: "Cooperative dynamics: 2 references", font: "Arial", size: 20 })] }),
            new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: "Total: 34 references", font: "Arial", size: 20, bold: true })] }),
        ]
    }]
});

Packer.toBuffer(doc).then(buffer => {
    fs.writeFileSync("C:/Users/selin/Downloads/Unified_Paper_References.docx", buffer);
    console.log("Created: C:/Users/selin/Downloads/Unified_Paper_References.docx");
});
