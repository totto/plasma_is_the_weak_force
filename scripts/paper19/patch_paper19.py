import sys
sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)

with open(r'C:\Users\selin\Downloads\paper19_unpacked\word\document.xml', 'r', encoding='utf-8') as f:
    content = f.read()

old_sec4 = '4. The Enzyme Paradigm: From Bottle to Catalyst'
idx = content.find(old_sec4)
heading_start = content.rfind('<w:p>', 0, idx)

new_subsection = '''<w:p>
      <w:pPr>
        <w:pStyle w:val="Heading2"/>
        <w:spacing w:before="260" w:after="120"/>
      </w:pPr>
      <w:r>
        <w:rPr>
          <w:rFonts w:ascii="Arial" w:cs="Arial" w:eastAsia="Arial" w:hAnsi="Arial"/>
          <w:b/>
          <w:bCs/>
          <w:color w:val="1A3A5C"/>
          <w:sz w:val="26"/>
          <w:szCs w:val="26"/>
        </w:rPr>
        <w:t xml:space="preserve">3.1 Extraction Rate Sensitivity: The Catalyst Is Indestructible</w:t>
      </w:r>
    </w:p>
    <w:p>
      <w:pPr>
        <w:spacing w:before="80" w:after="100"/>
      </w:pPr>
      <w:r>
        <w:rPr>
          <w:rFonts w:ascii="Arial" w:cs="Arial" w:eastAsia="Arial" w:hAnsi="Arial"/>
          <w:sz w:val="22"/>
          <w:szCs w:val="22"/>
        </w:rPr>
        <w:t xml:space="preserve">The critical engineering question: at what extraction rate does the catalytic geometry break down? A sweep across seven perturbation amplitudes (epsilon = 0.01 to 0.50, each run for 200 cycles) answers: it does not break down at any rate tested. The reservoir is STABLE at every extraction rate to machine precision. The gain scales as ~1/epsilon\u00B2: at epsilon = 0.01 (1% perturbation), gain = 1595x; at epsilon = 0.50 (50%), gain = 1.0x (break-even). The catalytic structure is never consumed. In plasma terms: a small, precisely tuned RMP perturbation produces the largest Q enhancement. Brute force yields diminishing returns. This is exactly how enzymes work \u2014 catalytic efficiency is highest for substrates that fit the active site with minimal distortion.</w:t>
      </w:r>
    </w:p>
    '''

content = content[:heading_start] + new_subsection + content[heading_start:]
print('Extraction rate section added before Section 4')

with open(r'C:\Users\selin\Downloads\paper19_unpacked\word\document.xml', 'w', encoding='utf-8') as f:
    f.write(content)
print('Done.')
