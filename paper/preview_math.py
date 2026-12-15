"""Adapt Word equation alignment to the local LibreOffice Math PDF renderer."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as e
from math_layout import M,glyph

def preview(docx,cache):
    with ZipFile(docx) as z,ZipFile(cache,'w',compression=ZIP_DEFLATED) as out:
        part='word/document.xml'
        root=e.fromstring(z.read(part))
        for matrix in root.iter(M+'m'):
            # The import filter drops m:mcJc. Pass the same column alignment
            # through to the StarMath parser, for the preview only.
            align=[c.get(M+'val') for c in matrix.iter(M+'mcJc')]
            for row in matrix.iter(M+'mr'):
                for cell,fmt in zip(row,align,strict=True):
                    if fmt in ('right','left'):cell.insert(0,glyph('align'+fmt[0]))
        for d in list(root.iter(M+'d')):
            # Ordinary delimiters should retain the typeface's stroke weight.
            a=d.find(M+'dPr/'+M+'begChr').get(M+'val')
            b=d.find(M+'dPr/'+M+'endChr').get(M+'val')
            if a in ('(','[') and d.find('.//'+M+'f') is None:
                parent=d.getparent()
                i=parent.index(d)
                parent[i:i+1]=[glyph(a),*list(d.find(M+'e')),glyph(b)]
        for n in z.namelist():
            out.writestr(n,e.tostring(root,encoding='UTF-8',xml_declaration=True) if n==part else z.read(n))

if __name__=='__main__':
    preview('main.docx',Path('cache')/'preview.docx')
