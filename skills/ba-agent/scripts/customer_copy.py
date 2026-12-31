#!/usr/bin/env python3
"""The copy of a PowerPoint deck that goes to the customer.

  customer_copy.py DECK.pptx OUT.pptx

Leaves out what only the team should see: hidden slides, speaker notes, comments, panels of Office add-ins, and the small cover
picture that file lists show (it can still be the cover of the deck this one was copied from). DECK itself stays as it is. The
hidden slides are named, so that you can tell the BA; to send one, show it in DECK first. Then run check_copy.py on the result.
Word files: book.py has for_customer(). Needs python-pptx.
"""
import os
import re
import sys

from pptx import Presentation
from pptx.oxml.ns import qn

P14 = '{http://schemas.microsoft.com/office/powerpoint/2010/main}'


def drop(part, *kinds):
    gone = [i for i, r in part.rels.items() if r.reltype.endswith(kinds)]
    for i in gone:
        part.drop_rel(i) if hasattr(part, 'drop_rel') else part.rels.pop(i)
        if i in part.rels:  # python-pptx keeps a link that the slide text still names
            part.rels.pop(i)
    return len(gone)


def take_out(p, slide):
    """One slide, with all that points at it: its place in a section or a custom show, and links on other slides."""
    deck, entry = p.part, next(e for e in p.slides._sldIdLst if p.part.related_part(e.rId) is slide.part)
    at = entry.rId
    for e in [e for e in deck._element.iter() if e.tag == P14 + 'sldId' and e.get('id') == entry.get('id') or e.get(qn('r:id')) == at]:
        e.getparent().remove(e)
    deck.rels.pop(at)
    for s in p.slides:
        for i in [i for i, r in s.part.rels.items() if not r.is_external and r.target_part is slide.part]:
            for e in [e for e in s._element.iter() if e.get(qn('r:id')) == i]:
                e.getparent().remove(e)
            s.part.rels.pop(i)


def main(src, out):
    if os.path.exists(out):
        sys.exit(f'{out} is already there: give this one its own name')
    p = Presentation(src)
    hidden = [(n, s) for n, s in enumerate(p.slides, 1) if s._element.get('show') in ('0', 'false')]
    if len(hidden) == len(p.slides):
        sys.exit('every slide in this deck is hidden')
    notes = sum(drop(s.part, '/notesSlide') for s in p.slides)
    comments = sum(drop(s.part, '/comments') for s in p.slides)
    for s in p.slides:          # the pointer to a comment that is gone, or PowerPoint calls the file damaged
        for e in [e.getparent() for e in s._element.iter() if isinstance(e.tag, str) and e.tag.endswith('}commentRel')]:
            box = e.getparent()
            box.remove(e)
            if not len(box):
                box.getparent().remove(box)
    drop(p.part, '/commentAuthors', '/authors')
    for _, s in hidden:
        take_out(p, s)
    top = p.part.package._rels
    for i in [i for i, r in top.items() if r.reltype.endswith(('/metadata/thumbnail', '/webextensiontaskpanes'))]:
        top.pop(i)
    for r in top.values():      # the file's own list of slide titles still has the hidden ones; PowerPoint writes a new one
        if r.reltype.endswith('/extended-properties'):
            r.target_part._blob = re.sub(rb'<(TitlesOfParts|HeadingPairs|HiddenSlides|Slides|Notes)>.*?</\1>', b'', r.target_part.blob, flags=re.S)
    if p.core_properties.subject == 'Template':
        p.core_properties.subject = ''
    p.save(out)
    print(f'saved {out}: {notes} slides without their notes, {comments} without comments')
    if hidden:
        print('  hidden slides left out:', ', '.join(str(n) for n, _ in hidden))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
