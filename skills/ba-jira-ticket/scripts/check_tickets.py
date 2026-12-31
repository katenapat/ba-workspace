#!/usr/bin/env python3
"""Check a file of draft tickets for everything that can be counted. What needs reading (is the source right, is it business or
solution, is anything invented) stays with the quality gate in SKILL.md.

  check_tickets.py DRAFT.md

The draft has one "## ใบ #1" section per ticket, with **Summary** `...` and the description in a ```markdown block.
  problem   breaks the template or the rules: headings, order, sources, Given/When/Then, title, more than five tickets
  look at   may be fine: fewer AC than requirements, technical words, a team not known yet
Ends with exit code 1 when there is a problem.
"""
import re
import signal
import sys

FEATURE = ['# [BA] Task Description', '# [BA] Business Problem', '# [BA] Current Behavior', '# [BA] Expected Behavior', '# [BA] Spec',
           '## Requirements (plain language)', '## Edge Cases', '## Out of Scope', '## Acceptance Criteria', '## Screenshot or Figma link', '## Open Question']
BUG = ['# [BA] Task Description', '# [BA] Business Problem', '# [BA] Current Behavior', '# [BA] Expected Behavior',
       '# [BA] Acceptance Criteria', '# [BA] Screenshot or Figma link', '# [BA] Open Question']
TECH = re.compile(r'\b(API|endpoint|database|framework|component|backend|frontend|webhook|SQL|JSON|React|microservice)\b', re.I)


def sections(text):
    """{heading: text under it}, '### AC' lines stay inside their section."""
    out, now = {}, None
    for line in text.split('\n'):
        if re.match(r'#{1,2} ', line):
            now = line.strip()
            out[now] = ''
        elif now:
            out[now] += line + '\n'
    return {k: v.strip() for k, v in out.items()}


def look(summary, body):
    bad, see = [], []
    m = re.match(r'\[(FE|BE|BUG|TBC|Figma)\] (.+)$', summary)
    if not m:
        bad.append('Summary must start with [FE], [BE], [BUG] or, while the team is unknown, [TBC]')
    elif m.group(1) == 'TBC':
        see.append('the team is not known yet: this one cannot be created in Jira')
    if len(summary) > 80:
        bad.append(f'Summary has {len(summary)} characters, 80 at most')
    if not 1 <= summary.count(' > ') <= 2:
        bad.append('Summary needs 2 or 3 levels: <ระบบ> > <หน้า/ฟีเจอร์> > <งาน>')
    want = BUG if summary.startswith('[BUG]') or '# [BA] Spec' not in body else FEATURE
    got = [h.strip() for h in re.findall(r'^#{1,2} .*$', body, re.M)]
    if got != want:
        gone, extra = [h for h in want if h not in got], [h for h in got if h not in want]
        bad.append('headings: ' + '; '.join(x for x in (gone and 'missing ' + ', '.join(gone), extra and 'not in the template ' + ', '.join(extra), not gone and not extra and 'not in the order of the template') if x))
    s = sections(body)
    pick = lambda name: next((v for k, v in s.items() if name in k), '')
    reqs = re.findall(r'^\d+\.\s+(.*(?:\n(?!\d+\.).*)*)', pick('Requirements'), re.M)
    if want is FEATURE:
        if not reqs:
            bad.append('no numbered requirement')
        for i, r in enumerate(reqs, 1):
            if '(ที่มา:' not in r:
                bad.append(f'requirement {i} has no (ที่มา: ...)')
        edge = [x for x in pick('Edge Cases').split('\n') if x.strip()]
        for x in edge:
            if not x.strip().startswith('ถ้า'):
                bad.append(f'edge case must start with ถ้า, without a bullet: {x.strip()[:50]}')
        if edge and any(not x.endswith('  ') for x in edge[:-1]):
            see.append('edge cases: end each line with two spaces, or the draft shows them as one paragraph')
    acs = re.split(r'^### ', pick('Acceptance Criteria'), flags=re.M)[1:]
    if not acs:
        bad.append('no acceptance criteria (### AC1: ...)')
    for a in acs:
        lost = [w for w in ('Given', 'When', 'Then') if f'**{w}**' not in a]
        if lost:
            bad.append(f"{a.splitlines()[0][:40]}: no {', '.join(lost)}")
    if len(acs) < len(reqs):
        see.append(f'{len(reqs)} requirements and {len(acs)} AC: is every requirement covered?')
    asked = [x for x in re.findall(r'^- (.+)$', pick('Open Question'), re.M) if x.strip() != 'ไม่มี']
    if not re.findall(r'^- \S', pick('Open Question'), re.M):
        bad.append('Open Question is empty: write - ไม่มี when there is none')
    if 'ต้องยืนยัน' in pick('Edge Cases') and not asked:
        bad.append('an edge case waits for an answer, but Open Question has none')
    if '<!--' in body:
        bad.append('a template comment is still in it')
    left = [x for x in re.findall(r'<[^<>\n]{2,60}>', body) if not x.startswith(('<http', '<!--'))]
    if left:
        bad.append('not filled in: ' + ', '.join(left[:4]))
    links = [u for u in re.findall(r'https?://[^\s)>\]]+', body) if 'figma.com' not in u]
    if links:
        bad.append('only Figma and screenshot links belong in the description: ' + ', '.join(links[:3]))
    if len(body) > 32000:
        bad.append(f'{len(body):,} characters: over 32,000 means it should be more than one ticket')
    for name in ('Business Problem', 'Expected Behavior', 'Requirements'):
        words = sorted({w.group(0) for w in TECH.finditer(pick(name))})
        if words:
            see.append(f"{name} says {', '.join(words)}: behaviour or a way to build it?")
    return bad, see, asked


def main(path):
    text = open(path, encoding='utf-8').read()
    parts = re.split(r'^## ใบ #?(\d+).*$', text, flags=re.M)
    tickets = []
    for no, part in zip(parts[1::2], parts[2::2]):
        name, body = re.search(r'\*\*Summary\*\*\s*`([^`]+)`', part), re.search(r'```markdown\n(.*?)\n```', part, re.S)
        tickets.append((no, name.group(1).strip() if name else '', body.group(1) if body else '', part))
    if not tickets:
        sys.exit('no "## ใบ #1" section found')
    any_bad = False
    if len(tickets) > 5:
        any_bad = True
        print(f'problem  {len(tickets)} tickets written out: five per round at most, FE and BE count as two')
    twin = {}
    for no, name, body, part in tickets:
        bad, see, asked = look(name, body) if name and body else (['no **Summary** `...` or no ```markdown block'], [], [])
        pair = twin.setdefault(re.sub(r'^\[\w+\] ', '', name).rsplit(' > ', 1)[0], {})
        pair[name[:4]] = (no, part)
        if len(name) and asked and 'ba-draft' not in part:
            bad.append('has open questions, so it needs the label ba-draft')
        print(f'ใบ #{no}  {name}  ({len(name)} ตัวอักษร, {len(asked)} open questions)')
        for x in bad:
            print('   problem ', x)
        for x in see:
            print('   look at ', x)
        any_bad |= bool(bad)
    for pair in twin.values():
        if '[FE]' in pair and '[BE]' in pair:
            (a, pa), (b, pb) = pair['[FE]'], pair['[BE]']
            if f'Relates #{b}' not in pa or f'Relates #{a}' not in pb:
                any_bad = True
                print(f'problem  ใบ #{a} and #{b} are one job for two teams: both need Relates')
    sys.exit(1 if any_bad else 0)


if __name__ == '__main__':
    if hasattr(signal, 'SIGPIPE'):                # `| head` may close the output early
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
