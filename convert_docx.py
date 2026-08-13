import os
import re
import zipfile
from xml.etree import ElementTree as ET

W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
A_NS = 'http://schemas.openxmlformats.org/drawingml/2006/main'
PIC_NS = 'http://schemas.openxmlformats.org/drawingml/2006/picture'
WP_NS = 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
REL_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'


def w(tag):
    return '{%s}%s' % (W_NS, tag)


def a(tag):
    return '{%s}%s' % (A_NS, tag)


def pic(tag):
    return '{%s}%s' % (PIC_NS, tag)


def rel_attr(name):
    return '{%s}%s' % (REL_NS, name)


NS = {
    'w': W_NS,
    'a': A_NS,
    'pic': PIC_NS,
    'wp': WP_NS,
    'r': REL_NS,
}


def flag_true(node):
    if node is None:
        return False
    val = node.get(w('val'))
    if val is None:
        return True
    return val.lower() not in ('0', 'false', 'off', 'no', 'none')


def get_run_styles(r):
    rPr = r.find(w('rPr'))
    if rPr is None:
        return False, False, False
    bold = flag_true(rPr.find(w('b'))) or flag_true(rPr.find(w('bCs')))
    italic = flag_true(rPr.find(w('i'))) or flag_true(rPr.find(w('iCs')))
    underline_node = rPr.find(w('u'))
    underline = underline_node is not None and (underline_node.get(w('val')) or '').lower() not in ('none', '0', 'false')
    return bold, italic, underline


def get_heading_level(p):
    pPr = p.find(w('pPr'))
    if pPr is None:
        return None
    pStyle = pPr.find(w('pStyle'))
    if pStyle is None:
        return None
    val = pStyle.get(w('val')) or ''
    m = re.match(r'Heading(\d+)', val, re.I)
    if m:
        return int(m.group(1))
    m = re.match(r'[Tt]itle(\d*)', val)
    if m is not None:
        return 1 if m.group(1) == '' else (int(m.group(1)) if m.group(1).isdigit() else 1)
    return None


def is_list_paragraph(p):
    pPr = p.find(w('pPr'))
    if pPr is None:
        return None
    numPr = pPr.find(w('numPr'))
    if numPr is None:
        return None
    ilvl = numPr.find(w('ilvl'))
    level = 0
    if ilvl is not None:
        try:
            level = int(ilvl.get(w('val'), '0'))
        except Exception:
            level = 0
    numId = numPr.find(w('numId'))
    num_id = numId.get(w('val')) if numId is not None else '0'
    return level, num_id


def extract_rels(z):
    rels = {}
    try:
        raw = z.read('word/_rels/document.xml.rels')
    except KeyError:
        return rels
    root = ET.fromstring(raw)
    for rel in root:
        rid = rel.get('Id')
        target = rel.get('Target')
        if rid and target:
            rels[rid] = target
    return rels


def render_run(r, rels, image_refs, z, out_images_dir, out_images_web):
    parts = []
    for child in r.iter():
        tag = child.tag
        if tag == w('t'):
            parts.append(child.text or '')
        elif tag == w('tab'):
            parts.append('    ')
        elif tag == w('br'):
            parts.append('\n')
        elif tag == a('blip'):
            rid = child.get(rel_attr('embed'))
            if rid and rid not in image_refs:
                target = rels.get(rid)
                if target:
                    src = 'word/' + target.replace('\\', '/').lstrip('/')
                    try:
                        img_bytes = z.read(src)
                        filename = os.path.basename(src)
                        os.makedirs(out_images_dir, exist_ok=True)
                        dest = os.path.join(out_images_dir, filename)
                        with open(dest, 'wb') as f:
                            f.write(img_bytes)
                        image_refs[rid] = '%s/%s' % (out_images_web, filename)
                    except KeyError:
                        image_refs[rid] = None
            if rid and image_refs.get(rid):
                parts.append('![图片](%s)' % image_refs[rid])
    return ''.join(parts)


def render_paragraph(p, rels, image_refs, z, out_images_dir, out_images_web):
    out = []
    for child in p:
        tag = child.tag
        if tag == w('r'):
            bold, italic, underline = get_run_styles(child)
            text = render_run(child, rels, image_refs, z, out_images_dir, out_images_web)
            if not text:
                continue
            if bold and italic:
                out.append('***%s***' % text)
            elif bold:
                out.append('**%s**' % text)
            elif italic:
                out.append('*%s*' % text)
            elif underline:
                out.append('<u>%s</u>' % text)
            else:
                out.append(text)
        elif tag == w('hyperlink'):
            anchor = child.get(rel_attr('anchor'))
            link_text = ''
            for r in child.findall(w('r')):
                link_text += render_run(r, rels, image_refs, z, out_images_dir, out_images_web)
            if link_text:
                if anchor:
                    out.append('[%s](#%s)' % (link_text, anchor))
                else:
                    out.append(link_text)
    return ''.join(out)


def plain_text(p):
    s = []
    for t in p.iter(w('t')):
        s.append(t.text or '')
    return ''.join(s).strip()


def parse_table(tbl, rels, image_refs, z, out_images_dir, out_images_web):
    rows = []
    for tr in tbl.findall(w('tr')):
        cells = []
        for tc in tr.findall(w('tc')):
            cell_md = []
            for p in tc.findall(w('p')):
                s = render_paragraph(p, rels, image_refs, z, out_images_dir, out_images_web)
                if s:
                    cell_md.append(s)
            cells.append(' '.join(cell_md).replace('|', '\\|'))
        rows.append(cells)
    if not rows:
        return ''
    col_count = max(len(r) for r in rows)
    norm = [r + [''] * (col_count - len(r)) for r in rows]
    lines = []
    lines.append('| ' + ' | '.join(norm[0]) + ' |')
    lines.append('| ' + ' | '.join(['---'] * col_count) + ' |')
    for r in norm[1:]:
        lines.append('| ' + ' | '.join(r) + ' |')
    return '\n'.join(lines) + '\n'


def docx_to_markdown(docx_path, out_md_path, out_images_dir, out_images_web):
    md_lines = []
    list_stack = []

    with zipfile.ZipFile(docx_path, 'r') as z:
        rels = extract_rels(z)
        xml_content = z.read('word/document.xml')
        root = ET.fromstring(xml_content)
        body = root.find(w('body'))
        if body is None:
            return ''
        image_refs = {}

        for child in body:
            tag = child.tag
            if tag == w('p'):
                text_inline = render_paragraph(child, rels, image_refs, z, out_images_dir, out_images_web)
                text_plain = plain_text(child)

                h_level = get_heading_level(child)
                if h_level is not None:
                    list_stack.clear()
                    if text_plain or text_inline.strip():
                        md_lines.append('%s %s' % ('#' * min(h_level, 6), text_plain or text_inline.strip()))
                        md_lines.append('')
                    continue

                list_info = is_list_paragraph(child)
                if list_info is not None and (text_plain or text_inline.strip()):
                    level, num_id = list_info
                    indent = '  ' * level
                    bullet = '-'
                    try:
                        nid = int(num_id)
                    except Exception:
                        nid = 0
                    if nid and nid % 2 == 0:
                        bullet = '1.'
                    md_lines.append('%s%s %s' % (indent, bullet, (text_inline or text_plain).strip()))
                    continue

                if not text_plain and not text_inline.strip():
                    md_lines.append('')
                    continue

                list_stack.clear()
                md_lines.append((text_inline or text_plain).strip())
                md_lines.append('')
            elif tag == w('tbl'):
                list_stack.clear()
                tbl_md = parse_table(child, rels, image_refs, z, out_images_dir, out_images_web)
                if tbl_md:
                    md_lines.append(tbl_md)
                    md_lines.append('')

    output = '\n'.join(md_lines)
    output = re.sub(r'\n{3,}', '\n\n', output).strip() + '\n'
    return output


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, 'docs', '笔记1.docx')
    category_dir = os.path.join(here, 'docs', 'AIOPS')
    os.makedirs(category_dir, exist_ok=True)
    out_images_dir = os.path.join(category_dir, 'images')
    out_images_web = 'images'
    out_md = os.path.join(category_dir, '2026-08-13-笔记1.md')
    md = docx_to_markdown(src, out_md, out_images_dir, out_images_web)
    with open(out_md, 'w', encoding='utf-8') as f:
        f.write(md)
    print('generated:', out_md, 'bytes:', len(md.encode('utf-8')))
    print('images:', os.listdir(out_images_dir) if os.path.isdir(out_images_dir) else [])
    print('---- preview ----')
    print(md[:4000])
