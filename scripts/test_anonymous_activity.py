import tempfile
import unittest
from math import log1p
from pathlib import Path
from xml.etree import ElementTree as ET

from anonymous_activity import validate_activity
from test_update_profile import pr
from update_profile import render
from visuals import build_visuals


def activity():
    return {
        'schemaVersion': 1,
        'asOf': '2026-11-04',
        'lifetimeContributions': 13123,
        'lastYearContributions': 9853,
        'anonymousPrivateLastYear': 9795,
        'days': [['2026-10-01', 12], ['2026-11-04', 36]],
    }


class AnonymousActivityTests(unittest.TestCase):
    def test_private_identifiers_cannot_enter_published_activity(self):
        data = activity()
        data['repositoryNames'] = ['private-customer-project']
        with self.assertRaises(ValueError):
            validate_activity(data)

    def test_private_details_cannot_be_hidden_inside_calendar_entries(self):
        data = activity()
        data['days'][0].append('private commit message')
        with self.assertRaises(ValueError):
            validate_activity(data)

    def test_inconsistent_private_totals_are_rejected(self):
        data = activity()
        data['anonymousPrivateLastYear'] = 10000
        with self.assertRaises(ValueError):
            validate_activity(data)

    def test_private_pr_cannot_enter_artwork(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                build_visuals([pr(private=True)], activity(), Path(directory))

    def test_private_activity_is_counted_but_no_private_identifiers_are_added(self):
        output = render([pr()], activity())
        self.assertIn('13,123 lifetime contributions', output)
        self.assertIn('9,795 anonymous private contributions', output)
        self.assertNotIn('private-customer-project', output)
        self.assertNotIn('github-profile-summary-cards', output)

    def test_hero_plots_real_days_in_order_at_both_widths(self):
        data = activity()
        data['days'] = [['2026-01-15', 100], ['2026-01-01', 0], ['2026-01-08', 10]]
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            build_visuals([pr()], data, target)
            for filename in ('hero.svg', 'hero-mobile.svg', 'hero-static.svg', 'hero-static-mobile.svg'):
                root = ET.parse(target / filename).getroot()
                bars = root.findall('.//{http://www.w3.org/2000/svg}rect[@data-date]')
                dates_and_counts = [[bar.attrib['data-date'], int(bar.attrib['data-count'])] for bar in bars]
                self.assertEqual(dates_and_counts, sorted(data['days']))
                labels = [label.text for label in root.findall('.//{http://www.w3.org/2000/svg}text')]
                self.assertIn('9,853', labels)
                zero, ten, peak = (float(bar.attrib['height']) for bar in bars)
                self.assertEqual(zero, 1)
                self.assertAlmostEqual(ten / peak, log1p(10) / log1p(100), places=3)
        self.assertIn('I build SaaS, iOS apps, and tools.', render([pr()], data))
        self.assertIn('covers 2026-01-01 through 2026-01-15, with 2 active days', render([pr()], data))

    def test_responsive_artwork_handles_empty_single_and_large_counts(self):
        states = [activity(), activity(), activity()]
        for key in ('lifetimeContributions', 'lastYearContributions', 'anonymousPrivateLastYear'):
            states[0][key] = 0
        states[0]['days'] = []
        states[1]['lifetimeContributions'] = 1
        states[1]['lastYearContributions'] = 1
        states[1]['anonymousPrivateLastYear'] = 1
        states[1]['days'] = [['2026-11-04', 1]]
        states[2]['lifetimeContributions'] = 1234567
        states[2]['lastYearContributions'] = 123456
        states[2]['anonymousPrivateLastYear'] = 123000
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            for data in states:
                build_visuals([] if data['lifetimeContributions'] == 0 else [pr()], data, target)
                self.assertEqual(
                    {path.name for path in target.glob('*.svg')},
                    {'hero.svg', 'hero-mobile.svg', 'hero-static.svg', 'hero-static-mobile.svg'},
                )
                for path in target.glob('*.svg'):
                    root = ET.parse(path).getroot()
                    self.assertEqual(root.tag, '{http://www.w3.org/2000/svg}svg')
                    self.assertNotIn('NaN', path.read_text())


if __name__ == '__main__':
    unittest.main()
