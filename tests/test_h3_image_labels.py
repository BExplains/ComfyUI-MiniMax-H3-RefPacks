"""Per-image labels: views stay in the subject's picture list, close-up details get their own sentence."""
from pathlib import Path
import sys
import types
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'ComfyUI-RefPacks' / 'tests'))
import test_refpacks as h
from test_receivers import setUpModule, MiniMaxH3VideoVAE  # noqa: F401  (setUpModule runs the shared setup)
from test_reference_sets import common
from test_guide_format import section

GUIDE = 'MiniMax guide'
EVE = 'front view\nback view\nface\nleft hand\nearrings'


def labelled(name, labels, count=None, role='character', refs=None, alias=None):
    count = count or len(labels.splitlines())
    pack = common.set_labels(h.pack(name=name, count=count), labels)
    return common.add_pack(pack, refs, role, alias=alias or name)


def compile_(refs, prompt='<Eve> waves.', structure=GUIDE, **kwargs):
    return h.core.assemble(refs, prompt, 'h3_video', prompt_structure=structure, **kwargs)[0]


class ImageLabelTests(unittest.TestCase):
    def test_unlabelled_and_blank_labels_compile_as_before(self):
        for structure in (GUIDE, 'legacy'):
            plain = compile_(common.add_pack(h.pack(name='Eve', count=3), None, 'character', alias='Eve'), structure=structure)
            blank = compile_(labelled('Eve', '\n\n', count=3), structure=structure)
            self.assertEqual(plain, blank)
            self.assertIn('are shown in <Picture 1> and <Picture 2> and <Picture 3>. These pictures show the same person.', plain)

    def test_views_stay_in_the_list_and_details_become_close_ups(self):
        text = compile_(labelled('Eve', EVE))
        self.assertEqual(section(text, 'subject_definitions'),
                         '<Subject 1> is one person whose identity, facial features, hairstyle and body proportions are shown in '
                         '<Picture 1> (front view) and <Picture 2> (back view). These pictures show the same person. '
                         '<Picture 3> is a close-up of the face of <Subject 1>. <Picture 4> is a close-up of the left hand of '
                         '<Subject 1>. <Picture 5> is a close-up of the earrings of <Subject 1>.')
        self.assertEqual(section(text, 'retention_analysis'),
                         '<Subject 1> (appears in [Shot 1]): fully_preserved - identity, face, hair and body proportions, '
                         'including the close-up details: face, left hand and earrings.')

    def test_legacy_retention_names_the_details_too(self):
        text = compile_(labelled('Eve', EVE), structure='legacy')
        self.assertIn('<Picture 4> is a close-up of the left hand of <Subject 1>.', text)
        self.assertEqual(section(text, 'retention_analysis'),
                         '<Subject 1>: preserve identity, face, hair and body proportions, including the close-up details: '
                         'face, left hand and earrings; apply an explicitly referenced outfit where requested.')

    def test_prefixes_decide_and_leading_articles_are_dropped(self):
        text = compile_(labelled('Eve', 'view: hands raised\ndetail: profile of the nose\nher mouth\n3/4 front'))
        definition = section(text, 'subject_definitions')
        self.assertIn('shown in <Picture 1> (hands raised) and <Picture 4> (3/4 front).', definition)
        self.assertIn('<Picture 2> is a close-up of the profile of the nose of <Subject 1>.', definition)
        self.assertIn('<Picture 3> is a close-up of the mouth of <Subject 1>.', definition)

    def test_one_view_with_close_ups_drops_the_these_pictures_sentence(self):
        refs = labelled('Eve', 'portrait\nleft hand')
        refs = labelled('Bag', 'front view\nclasp', role='item', refs=refs)
        definitions = section(compile_(refs, '<Eve> carries <Bag>.'), 'subject_definitions').splitlines()
        self.assertEqual(definitions[0], '<Subject 1> is one person whose identity, facial features, hairstyle and body proportions '
                                         'are shown in <Picture 1> (portrait). <Picture 2> is a close-up of the left hand of <Subject 1>.')
        self.assertEqual(definitions[1], '<Subject 2> is one object shown in <Picture 3> (front view). Preserve its shape, proportions, '
                                         'colors, materials and distinctive details. <Picture 4> is a close-up of the clasp of <Subject 2>.')

    def test_a_pack_of_details_only(self):
        text = compile_(labelled('Eve', 'left foot\nright foot'))
        self.assertTrue(section(text, 'subject_definitions').startswith(
            '<Subject 1> is one person, shown in close-up details only. <Picture 1> is a close-up of the left foot'))

    def test_items_and_generic_subjects(self):
        refs = labelled('Eve', 'portrait')
        refs = labelled('Bag', 'front view\nclasp', role='item', refs=refs)
        refs = labelled('Dog', 'muzzle', role='subject', refs=refs)
        text = compile_(refs, '<Eve> carries <Bag> and walks <Dog>.')
        definitions = section(text, 'subject_definitions')
        self.assertIn('<Picture 3> is a close-up of the clasp of <Subject 2>.', definitions)
        self.assertIn('<Subject 3> is one subject, shown in close-up details only; preserve its defining visual features. '
                      '<Picture 4> is a close-up of the muzzle of <Subject 3>.', definitions)
        lines = section(text, 'retention_analysis')
        self.assertIn('materials and distinctive details, including the close-up details: clasp.', lines)
        self.assertIn('defining visual features, including the close-up details: muzzle.', lines)
        self.assertIn('identity, face, hair and body proportions.', lines)

    def test_other_roles_show_labels_in_brackets_but_aliases_stay_plain(self):
        refs = labelled('Eve', 'front view')
        refs = labelled('Stage', 'from the stalls\nfrom the wings', role='location', refs=refs)
        refs = labelled('Tango', 'close embrace', role='pose', refs=refs)
        prompt = '<Eve> dances on <Stage> in the pose of <Tango>.'
        guide = compile_(refs, prompt)
        self.assertIn('<Subject 2> is the location shown in <Picture 2> (from the stalls) and <Picture 3> (from the wings)', guide)
        self.assertIn('<Subject 3> is the body pose shown in <Picture 4> (close embrace):', guide)
        self.assertEqual(section(guide, 'detailed_description'), '<Subject 1> dances on <Subject 2> in the pose of <Subject 3>.')
        legacy = compile_(refs, prompt, structure='legacy')
        self.assertIn('<Picture 2> (from the stalls) and <Picture 3> (from the wings) defines the same location', legacy)
        self.assertEqual(section(legacy, 'detailed_description'),
                         '<Subject 1> dances on the location shown in <Picture 2> and <Picture 3> in the pose of <Picture 4>.')

    def test_inspector_tag_map_and_receiver_use_the_labels(self):
        refs = labelled('Eve', EVE)
        out = h.nodes.BExplainsInspectRefPacks().inspect(refs, prompt='<Eve> waves.', auto_outfit=False,
                                                          prompt_structure=GUIDE)
        self.assertIn('| character 1 | view: front view', out['result'][1])
        self.assertIn('| character 1 | detail: left hand', out['result'][1])
        located = h.nodes.BExplainsInspectRefPacks().inspect(labelled('Stage', 'from the wings', role='location'))
        self.assertIn('| location 1 | label: from the wings', located['result'][1])
        clip = h.RecordingClip()
        vae = types.SimpleNamespace(first_stage_model=MiniMaxH3VideoVAE())
        h.nodes.BExplainsRefPackToH3().compile(
            h.FakeModel(), clip, refs, '<Eve> waves.', '', 64, 64, 124, False, vae,
            log_performance=False, generation_mode='Video', prompt_structure=GUIDE)
        self.assertEqual(clip.calls[0][0], out['result'][2])
        self.assertIn('<Picture 5> is a close-up of the earrings of <Subject 1>.', clip.calls[0][0])


if __name__ == '__main__':
    unittest.main()
