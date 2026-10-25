"""Fenced examples cannot create document structure or split real answers."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from content_integrity import anchors, anchor_section, markdown_links, mask_fenced_code
from editorial_validation import validate_editorial


class FenceStructureTests(unittest.TestCase):
    def test_mask_preserves_length_unicode_and_crlf_offsets(self):
        text = '한글🙂\r\n```html\r\n<a id="fake"></a>\r\n```\r\n<a id="real"></a>\r\n'
        masked = mask_fenced_code(text)
        self.assertEqual(len(text), len(masked))
        self.assertEqual([i for i, c in enumerate(text) if c in '\r\n'],
                         [i for i, c in enumerate(masked) if c in '\r\n'])
        self.assertEqual(text.index('<a id="real">'), masked.index('<a id="real">'))
        self.assertNotIn('fake', anchors(text))
        self.assertIn('real', anchors(text))

    def test_lone_cr_line_endings_preserved(self):
        text = '```html\r<a id="fake"></a>\r```\r<a id="real"></a>'
        self.assertEqual(anchors(text), ['real'])
        self.assertEqual(len(mask_fenced_code(text)), len(text))

    def test_empty_and_plain_text_are_unchanged(self):
        for text in ('', 'plain 한글🙂', 'one\ntwo\r\nthree\rfour'):
            self.assertEqual(mask_fenced_code(text), text)

    def test_no_final_newline_still_closes_fence(self):
        self.assertNotIn('fake', anchors('```html\n<a id="fake"></a>\n```'))

    def test_invalid_backtick_info_does_not_open_fence(self):
        text = '```not`valid\n<a id="real"></a>\n'
        self.assertEqual(mask_fenced_code(text), text)

    def test_tilde_info_can_contain_backtick(self):
        self.assertNotIn('fake', anchors('~~~not`code\n<a id="fake"></a>\n~~~\n'))

    def test_inline_delimiters_do_not_open_root_fence(self):
        text = 'some ```literal``` text\n<a id="real"></a>\n'
        self.assertEqual(mask_fenced_code(text), text)

    def test_two_markers_do_not_open_fence(self):
        text = '``\n<a id="real"></a>\n'
        self.assertEqual(mask_fenced_code(text), text)

    def test_four_space_indented_blocks_are_outside_this_helper_scope(self):
        text = '    ```\n    example\n    ```\n'
        self.assertEqual(mask_fenced_code(text), text)

    def test_sequential_fences_do_not_hide_intervening_structure(self):
        text = '```html\n<a id="fake1"></a>\n```\n<a id="real"></a>\n~~~html\n<a id="fake2"></a>\n~~~\n'
        self.assertEqual(anchors(text), ['real'])

    def test_example_heading_does_not_change_real_slug_numbering(self):
        text = '# Same\n```markdown\n# Same\n```\n# Same\n'
        self.assertEqual(anchors(text), ['same', 'same-1'])

    def test_real_links_outside_fence_are_preserved(self):
        text = '[real](real.md)\n```markdown\n[fake](missing.md)\n```\n![image](image.svg)\n'
        self.assertEqual(markdown_links(text), ['real.md', 'image.svg'])

    def test_fake_start_cannot_supply_answer_section(self):
        self.assertEqual(anchor_section('```html\n<a id="q1"></a>\nfake answer\n', 'q1'), '')

    def test_code_text_is_preserved_as_real_answer_content(self):
        text = '<a id="q1"></a>\n\n```python\nprint("answer")\n```\nexplanation\n<a id="q2"></a>next'
        section = anchor_section(text, 'q1')
        self.assertIn('print("answer")', section)
        self.assertIn('explanation', section)
        self.assertNotIn('next', section)

    def test_literal_anchor_does_not_end_real_answer_section(self):
        text = '<a id="q1"></a>\n\n```html\n<a id="q2"></a>\n```\nreal answer\n<a id="q3"></a>next'
        self.assertIn('real answer', anchor_section(text, 'q1'))
        self.assertNotIn('next', anchor_section(text, 'q1'))

    def test_fenced_fake_start_before_real_start_is_ignored(self):
        text = '```html\n<a id="q1"></a>\nwrong\n```\n<a id="q1"></a>\nright\n<a id="q2"></a>next'
        section = anchor_section(text, 'q1')
        self.assertIn('right', section)
        self.assertNotIn('wrong', section)


def fence_case(marker, indent, ending):
    def test(self):
        opening = ' ' * indent + marker * 3 + 'html\n'
        closers = {'closed': ' ' * indent + marker * 3 + '\n',
                   'unclosed': '', 'longer': marker * 5 + ' \t\n',
                   'wrong_marker': ('~' if marker == '`' else '`') * 3 + '\n',
                   'shorter': marker * 2 + '\n', 'trailing_text': marker * 3 + 'not-close\n'}
        text = opening + '<a id="fake"></a>\n# fake-heading\n[example](missing.md)\n' + closers[ending]
        if ending in ('closed', 'longer'):
            text += '<a id="real"></a>\n'
        self.assertNotIn('fake', anchors(text))
        self.assertNotIn('fake-heading', anchors(text))
        self.assertEqual(markdown_links(text), [])
        if ending in ('closed', 'longer'):
            self.assertIn('real', anchors(text))
    return test

for marker, label in [('`', 'backtick'), ('~', 'tilde')]:
    for indent in range(4):
        setattr(FenceStructureTests, 'test_' + label + '_indent_' + str(indent), fence_case(marker, indent, 'closed'))
    for ending in ('unclosed', 'longer', 'wrong_marker', 'shorter', 'trailing_text'):
        setattr(FenceStructureTests, 'test_' + label + '_' + ending, fence_case(marker, 0, ending))


@unittest.skipUnless(importlib.util.find_spec('jsonschema'), 'NOT_RUN: pinned full engine unavailable')
class FenceRepositoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree(ROOT / 'content', self.root / 'content')
        self.base = self.root / 'content/drafts/info-process-engineer/c12'

    def check_case(self, case):
        path = self.base / 'answers.ko.md'
        text = path.read_text()
        q1 = json.loads((self.base / 'practice.ko.json').read_text())['questions'][0]
        first, second = text.index('<a id="q1">'), text.index('<a id="q2">')
        fake = '<a id="q1"></a>\n' + q1['modelAnswer'] + '\n' + q1['rationale'] + '\n'
        if case.startswith('literal_'):
            if case == 'literal_boundary_in_answer':
                text = text[:first] + text[first:].replace('<a id="q1"></a>',
                    '<a id="q1"></a>\n\n```html\n<a id="example-only"></a>\n```\n', 1)
            elif case == 'literal_duplicate_anchor':
                text += '\n```html\n<a id="q1"></a>\n```\n'
            else:
                text += '\n  ```markdown\n[example](nonexistent-example-file.md)\n  ```\n'
        else:
            text = text[:first] + '## Removed answer section\n\nMissing.\n\n' + text[second:]
            wrappers = {'unclosed_backticks': ('```html\n', ''), 'unclosed_tildes': ('~~~html\n', ''),
                        'indented_backticks': ('  ```html\n', '  ```\n'),
                        'indented_tildes': ('   ~~~html\n', '   ~~~\n'),
                        'mismatched_closer': ('```html\n~~~\n', ''),
                        'text_after_closer': ('```html\n```not-a-closing-fence\n', '')}
            before, after = wrappers[case]
            text += '\n' + before + fake + after
        path.write_text(text)
        ip = self.root / 'content/CANDIDATE_MODULE_INDEX.json'
        index = json.loads(ip.read_text())
        row = next(r for r in index['modules'] if r['candidateId'] == 'C12')
        raw = path.read_bytes()
        row['files']['answers']['blobSha'] = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        ip.write_text(json.dumps(index, ensure_ascii=False, indent=2) + '\n')
        result = validate_editorial(self.root)
        expected = 'PASS' if case.startswith('literal_') else 'FAIL'
        self.assertEqual(result['status'], expected, result)
        self.assertEqual(result['gates']['fullSchema']['fullSchemaEngine'], 'PASS')
        self.assertEqual(result['gates']['fullSchema']['documents'], 71)
        self.assertEqual(result['gates']['inputStability']['status'], 'PASS')
        self.assertFalse(any('HASH_MISMATCH' in c for g in result['gates'].values() for c in g.get('errorCodes', [])))
        if expected == 'FAIL':
            self.assertIn('LOCAL_REFERENCE_INVALID', result['gates']['editorial']['errorCodes'])


def repository_case(case):
    def test(self):
        self.check_case(case)
    return test

for case in ('unclosed_backticks', 'unclosed_tildes', 'indented_backticks', 'indented_tildes',
             'mismatched_closer', 'text_after_closer', 'literal_boundary_in_answer',
             'literal_duplicate_anchor', 'literal_missing_link'):
    setattr(FenceRepositoryTests, 'test_' + case, repository_case(case))

if __name__ == '__main__':
    unittest.main()
