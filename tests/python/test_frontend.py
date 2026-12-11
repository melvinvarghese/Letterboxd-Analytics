import unittest
from html.parser import HTMLParser
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
class MarkupCheck(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids=[]; self.duplicates=[]; self.local_refs=[]; self.image_alts=[]
    def handle_starttag(self,tag,attrs):
        values=dict(attrs)
        if 'id' in values:
            if values['id'] in self.ids:self.duplicates.append(values['id'])
            self.ids.append(values['id'])
        if tag=='a' and values.get('href','').startswith('#'):self.local_refs.append(values['href'][1:])
        if tag=='img':self.image_alts.append(values.get('alt'))
class FrontendTests(unittest.TestCase):
    def setUp(self):
        self.html=(ROOT/'index.html').read_text(encoding='utf-8')
        self.css=(ROOT/'assets/css/styles.css').read_text(encoding='utf-8')
        self.parser=MarkupCheck();self.parser.feed(self.html)
    def test_page_has_unique_ids_and_valid_anchor_targets(self):
        self.assertEqual(self.parser.duplicates,[])
        self.assertEqual([ref for ref in self.parser.local_refs if ref not in self.parser.ids],[])
    def test_local_assets_and_setup_guide_exist(self):
        for path in ('assets/css/styles.css','assets/js/app.js','assets/og-image.svg','favicon.svg','docs/SETUP.md'):self.assertTrue((ROOT/path).is_file(),path)
    def test_navigation_and_controls_have_accessible_labels(self):
        self.assertIn('aria-label="Main navigation"',self.html);self.assertIn('aria-live="polite"',self.html)
        self.assertIn('class="sr-only">Search films, directors and genres',self.html);self.assertTrue(all(alt for alt in self.parser.image_alts))
    def test_responsive_and_reduced_motion_rules_exist(self):
        self.assertIn('@media (max-width: 760px)',self.css);self.assertIn('@media (max-width: 380px)',self.css)
        self.assertIn('@media (prefers-reduced-motion: reduce)',self.css);self.assertIn(':focus-visible',self.css)
if __name__=='__main__':unittest.main()
