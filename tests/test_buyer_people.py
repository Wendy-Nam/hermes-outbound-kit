"""Public contact and role evidence from official company sites."""
from email.message import Message
from io import BytesIO
import unittest
from urllib.error import HTTPError
from unittest.mock import patch

import src  # noqa: F401
import buyer_people


HOME = "https://buyer.example/"
TEAM = HOME + "about/team/"
CONTACT = HOME + "contact-us/"
LEGAL = HOME + "impressum/"


class BuyerPeopleTest(unittest.TestCase):
    def test_official_role_and_public_contact_never_capture_email(self):
        pages = {
            HOME: """<a href='/about/team/'>Our team</a><a href='/contact-us/'>Contact Us</a>
                 <a href='https://buyer.example.evil.test/team'>Team</a>
                 <a href='https://buyer.example/private?auth=token'>About</a>
                 <a href='/impressum/'>Impressum</a>""",
            TEAM: """<h2>Our People</h2>
                 <div>JANE MORGAN</div><div>Global Sourcing Specialist</div>
                 <p>Jane works with suppliers for paper packaging.</p>
                 <div>Alan Bailey - Head of Purchasing</div>
                 <div><h3>Former Leadership</h3><p>Bill Wilson</p><p>Procurement Director</p></div>
                 <div>Sarah Gray</div><div>Former Procurement Manager</div>
                 <script>Fictional Person, Procurement Director</script>
                 <p>Alex White</p><p>Product Development Director</p>""",
            CONTACT: """<h1>Contact form</h1><form><textarea name='message'></textarea></form>
                    <a href='tel:+1-413-525-1010'>Phone</a>
                    <a href='mailto:never-collect@buyer.example'>Email</a>""",
            LEGAL: """<p><strong>Geschäftsführung</strong><br>Manfred Hahn - Reiner Bauhammer</p>""",
        }
        visited = []

        def fetch(url, **kwargs):
            visited.append(url)
            return pages[url].encode()

        with patch("radar_web.fetch", side_effect=fetch):
            profile, warnings = buyer_people.inspect_company(
                HOME, [TEAM, "https://other.example/contact", "http://127.0.0.1/"]
            )
        self.assertEqual(set(visited), set(pages))
        self.assertFalse(warnings)
        people = {p["name"]: p for p in profile["people"]}
        self.assertEqual(set(people), {"Jane Morgan", "Alan Bailey", "Alex White",
                                       "Manfred Hahn", "Reiner Bauhammer"})
        self.assertEqual(people["Jane Morgan"]["url"], TEAM)
        self.assertEqual(people["Jane Morgan"]["kind"], "procurement")
        self.assertEqual(people["Reiner Bauhammer"]["kind"], "management")
        self.assertEqual(people["Alex White"]["kind"], "other")
        self.assertEqual(profile["contacts"][0], {"url": CONTACT, "phone": "+14135251010", "form": True})
        self.assertNotIn("never-collect", repr(profile))

    def test_article_attribution_marks_job_at_publication(self):
        article = HOME + "careers/report"
        paragraph = "An attributed statement. " * 12
        markup = (f"<p>{paragraph} (Lauren Starkey – Skincare &amp; Body Senior Buyer)</p>"
                  "<p>Second statement. (Jo Hart — Buyer)</p>"
                  "<p>Earlier interview. (Kim Hall – Former Buyer)</p>")
        pages = {HOME: "", article: markup}
        with patch("radar_web.fetch", side_effect=lambda url, **kwargs: pages[url].encode()):
            profile, _ = buyer_people.inspect_company(HOME, urls=[article])
        people = {p["name"]: p for p in profile["people"]}
        self.assertEqual(set(people), {"Lauren Starkey", "Jo Hart"})
        self.assertEqual(people["Lauren Starkey"]["kind"], "procurement")
        self.assertEqual(people["Lauren Starkey"]["role_context"], "publication")
        self.assertEqual(people["Lauren Starkey"]["quote"], "(Lauren Starkey – Skincare & Body Senior Buyer)")
        self.assertEqual(people["Jo Hart"]["role"], "Buyer")

    def test_retailer_interview_role(self):
        html = "<p>Retailer's Senior Buying Manager, Jane Morgan, tells us how she selects brands.</p>"
        with patch("radar_web.fetch", return_value=html.encode()):
            profile, _ = buyer_people.inspect_company(HOME)
        self.assertEqual(profile["people"][0]["name"], "Jane Morgan")
        self.assertEqual(profile["people"][0]["role_context"], "publication")

    def test_empty_and_unavailable_sites(self):
        with patch("radar_web.fetch", side_effect=ValueError("HTTP 403")) as fetch:
            profile, warnings = buyer_people.inspect_company(HOME)
            self.assertFalse(profile["people"])
            self.assertFalse(profile["contacts"])
            self.assertIn(HOME, warnings[0])
            buyer_people.inspect_company("https://127.0.0.1/")
            fetch.assert_called_once()

    def test_restricts_redirects_to_official_hostname(self):
        opener = unittest.mock.Mock()
        def redirect(target):
            headers = Message()
            headers["Location"] = target
            return HTTPError(HOME, 302, "redirect", headers, BytesIO())
        with patch("radar_web.urllib.request.build_opener", return_value=opener), patch(
            "radar_web.public_url", return_value=True
        ):
            opener.open.side_effect = redirect("https://other.example/team/")
            with self.assertRaisesRegex(ValueError, "공식 사이트 밖"):
                buyer_people.web.fetch(HOME, same_host=True)
            opener.open.assert_called_once()
            opener.open.reset_mock()
            opener.open.side_effect = [redirect("https://www.buyer.example/team/"), BytesIO(b"team")]
            self.assertEqual(buyer_people.web.fetch(HOME, same_host=True), b"team")
            self.assertEqual(opener.open.call_count, 2)

    def test_unsupported_plain_number_is_not_extracted(self):
        html = """<h1>Contact</h1><p>Phone 413-525-21010</p><p>Fax 413-525-1010</p><p>Invoice 413-525-1010</p>
                  <div class="nf-form-cont"></div>"""
        with patch("radar_web.fetch", return_value=html.encode()):
            profile, _ = buyer_people.inspect_company(CONTACT)
        self.assertEqual(profile["contacts"], [{"url": CONTACT, "phone": "", "form": True}])


if __name__ == "__main__":
    unittest.main()
