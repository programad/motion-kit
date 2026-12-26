"""The demo site's check (tools/build_site.py): a demo filed in the wrong list is caught."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import build_site  # noqa: E402


class TestSiteCheck(unittest.TestCase):
    def demos(self, extra):
        return {'extra_styles': extra, 'situations': [{'id': 'craft', 'name': 'Craft'}], 'demos': []}

    def test_a_demo_under_extra_styles_is_an_error(self):
        """On 25 Dec four sheets sat under extra_styles: they showed as blank style chips and not as demos."""
        sheet = {'id': 'x-sheet', 'title': 'X', 'kind': 'still', 'style': 'plain', 'situations': ['craft']}
        errs = build_site.check(self.demos([{'id': 'plain', 'name': 'Plain'}, sheet]), [], '/nonexistent')
        self.assertTrue(any('x-sheet' in e and 'extra_styles' in e for e in errs), errs)

    def test_a_real_extra_style_passes(self):
        errs = build_site.check(self.demos([{'id': 'plain', 'name': 'Plain', 'status': 'ready'}]), [], '/nonexistent')
        self.assertEqual(errs, [])

    def test_the_repo_site_passes(self):
        import json
        with open(os.path.join(build_site.ROOT, 'site', 'demos.json'), encoding='utf-8') as f:
            demos = json.load(f)
        errs = [e for e in build_site.check(demos, build_site.read_styles(), os.path.join(build_site.ROOT, 'site'))
                if 'is missing' not in e]   # pictures under img/docs/ exist only in the built site
        self.assertEqual(errs, [])


if __name__ == '__main__':
    unittest.main()
