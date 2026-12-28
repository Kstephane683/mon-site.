"""Essais de l'ordre des envois et de l'envoi quotidien. python3 blog/_moteur/essais_contenus.py"""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contenus_du_jour as cdj  # noqa: E402
import horaires  # noqa: E402


def heure(h): return dt.datetime(2026, 12, 31, h, tzinfo=dt.timezone.utc)


class Essais(unittest.TestCase):
    def test_la_veille_apres_16_h(self):
        self.assertEqual(cdj.jusqu_a(heure(15)), dt.date(2026, 12, 31))
        self.assertEqual(cdj.jusqu_a(heure(16)), dt.date(2027, 1, 1))

    def test_seulement_les_jours_atteints_dans_l_ordre(self):
        with tempfile.TemporaryDirectory() as d:
            for n in ("2027-01-02-b", "2026-12-29-a", "2027-01-05-c", "brouillon"):
                (Path(d) / n).mkdir()
            self.assertEqual([x.name for _, x in cdj.a_envoyer(dt.date(2027, 1, 2), Path(d))], ["2026-12-29-a", "2027-01-02-b"])

    def test_file_absente(self):
        self.assertEqual(cdj.a_envoyer(dt.date(2027, 1, 2), Path("/n/existe/pas")), [])

    def test_ordre_et_inconnu_a_la_fin(self):
        e = [{"titre": t} for t in ("AUTRE", "TIKTOK · carrousel", "VIDÉO VERTICALE · x", "LINKEDIN · PDF")]
        self.assertEqual([(x["titre"][:6], x["heure"]) for x in horaires.ranger(e)], [("LINKED", "10 h"), ("VIDÉO ", "12 h 30"), ("TIKTOK", "20 h"), ("AUTRE", "")])

    def test_plan_sans_reseau_absent(self):
        p = horaires.plan({"title": "T", "envois": [{"titre": "VIDÉO VERTICALE", "textes": [["TIKTOK · texte de la vidéo", "a"]]}]}, dt.date(2027, 1, 1))
        self.assertIn("À PUBLIER VENDREDI 1ER JANVIER", p); self.assertIn("1. TikTok", p); self.assertNotIn("LinkedIn", p)

    def test_tous_les_paquets_en_file_sont_complets(self):
        blog = Path(__file__).resolve().parents[1]
        for m in [*blog.glob("_a-paraitre/*/reseaux/manifest.json"), *blog.glob("_contenus-du-jour/*/manifest.json")]:
            q = json.loads(m.read_text(encoding="utf-8"))
            noms = [f for e in q["envois"] for f in [*e["fichiers"], *(t[1] for t in e["textes"] if t[1])]]
            self.assertEqual([f for f in noms if not (m.parent / f).is_file()], [], m)
            if any("TIKTOK · texte de la vidéo" in t[0] for e in q["envois"] for t in e["textes"]):
                self.assertIn("TikTok : la vidéo", horaires.plan(q), m)


if __name__ == "__main__":
    unittest.main()
