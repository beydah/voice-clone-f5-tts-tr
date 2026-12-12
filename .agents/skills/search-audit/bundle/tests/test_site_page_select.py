import importlib.util
import math
from pathlib import Path

import pytest

pytestmark = pytest.mark.static

_spec = importlib.util.spec_from_file_location(
    "site_page_select", Path(__file__).resolve().parents[1] / "tools" / "site_page_select.py")
sps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sps)

BASE = "https://www.example.com"
COUNTRIES = ["ingiltere", "malta", "almanya", "kanada"]


def urlset(urls):
    return "<urlset>" + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>"


def make_site(n_school=40, n_post=60, n_cat=30, n_page=20, extra=()):
    schools = [f"{BASE}/yurtdisi_dil_okullari/{COUNTRIES[i % 4]}/okul-{i}/" for i in range(n_school)]
    posts = [f"{BASE}/blog/yazi-{i}/" for i in range(n_post)]
    cats = [f"{BASE}/kategori/k{i}/" for i in range(n_cat)]
    pages = [f"{BASE}/sayfa-{i}/" for i in range(n_page)]
    bad = [f"{BASE}/a.pdf", f"{BASE}/b.jpg", f"{BASE}/cart/", f"{BASE}/checkout/", f"{BASE}/wp-admin/x",
           f"{BASE}/feed/", f"{BASE}/blog/page/2/", f"{BASE}/tag/x/", f"{BASE}/yazi/?replytocom=3"]
    maps = {
        "/sitemap_index.xml": "<sitemapindex>" + "".join(
            f"<sitemap><loc>{BASE}/{n}</loc></sitemap>" for n in
            ("school-sitemap.xml", "post-sitemap.xml", "category-sitemap.xml", "page-sitemap.xml")) + "</sitemapindex>",
        "/school-sitemap.xml": urlset(schools + bad),
        "/post-sitemap.xml": urlset(posts),
        "/category-sitemap.xml": urlset(cats),
        "/page-sitemap.xml": urlset(pages + [f"{BASE}/hakkimizda/", f"{BASE}/iletisim/", f"{BASE}/sss/", f"{BASE}/kvkk/", f"{BASE}/ekip/", f"{BASE}/franchise/", f"{BASE}/about/", f"{BASE}/faq/", f"{BASE}/contact/"] + list(extra)),
    }
    home = ("<html><header><a href='/hakkimizda/'>H</a><a href='/blog/'>B</a></header>"
            "<nav><a href='/yurtdisi_dil_okullari/'>O</a><a href='/iletisim/'>I</a>"
            "<a href='https://other.com/x'>ext</a><a href='/cart/'>c</a></nav><body><a href='/gizli/'>x</a></body></html>")
    return home, maps


class Fake:
    def __init__(self, home, maps, block_on=None, block_body=""):
        self.home, self.maps, self.calls = home, maps, []
        self.block_on, self.block_body = block_on, block_body

    def __call__(self, url):
        self.calls.append(url)
        path = url.replace(BASE, "") or "/"
        if self.block_on and path == self.block_on:
            return (429, "") if not self.block_body else (200, self.block_body)
        if path == "/":
            return 200, self.home
        if path in self.maps:
            return 200, self.maps[path]
        return 404, ""


def go(fake, n=25):
    cfg = {"sites": {"s": BASE}, "pages_per_site": n, "delay_s": 3}
    return sps.run(cfg, fetch=fake, sleep=lambda s: None)


def test_selects_25_homepage_first_no_dupes():
    res = go(Fake(*make_site()))
    pages = res["sites"]["s"]["pages"]
    urls = [p["url"] for p in pages]
    assert res["status"] == "ok" and len(pages) == 25
    assert pages[0]["type"] == "ana" and urls[0] == BASE + "/"
    assert len(set(urls)) == 25


def test_even_distribution():
    res = go(Fake(*make_site()))
    s = res["sites"]["s"]
    dist = s["distribution"]
    content = {t: c for t, c in dist.items() if t != "ana"}
    assert len(content) >= 3
    remaining = 25 - 1
    floor = math.floor(remaining / len(content)) - 1
    assert all(c >= floor for c in content.values()), dist
    assert max(content.values()) <= 25 * 0.5


def test_excludes_junk():
    res = go(Fake(*make_site()))
    for p in res["sites"]["s"]["pages"]:
        u = p["url"]
        assert not any(x in u for x in (".pdf", ".jpg", "cart", "checkout", "wp-admin", "feed", "/page/", "/tag/", "?"))


def test_deterministic():
    a = go(Fake(*make_site()))
    b = go(Fake(*make_site()))
    assert a["sites"] == b["sites"]


def test_spreads_subfolders():
    res = go(Fake(*make_site(n_school=40)))
    schools = [p["url"] for p in res["sites"]["s"]["pages"] if p["type"] == "okul"]
    assert len({u.split("/")[4] for u in schools}) >= 3


@pytest.mark.parametrize("block_on,body", [("/sitemap_index.xml", ""), ("/", "<html>Imunify360 Bir dakika lütfen</html>")])
def test_block_stops_fetching(block_on, body):
    fake = Fake(*make_site(), block_on=block_on, block_body=body)
    cfg = {"sites": {"a": BASE, "b": BASE}, "delay_s": 3}
    res = sps.run(cfg, fetch=fake, sleep=lambda s: None)
    assert res["status"] == "blocked" and res["blocked_reason"]
    n = len(fake.calls)
    assert n <= 2
    assert "b" not in res["sites"]
    assert len(fake.calls) == n


def test_fewer_than_n_returns_all():
    home, maps = make_site(n_school=2, n_post=3, n_cat=2, n_page=1)
    maps["/school-sitemap.xml"] = urlset([f"{BASE}/yurtdisi_dil_okullari/malta/o{i}/" for i in range(2)])
    res = go(Fake(home, maps))
    pages = res["sites"]["s"]["pages"]
    all_urls = {u for m in ("/school-sitemap.xml", "/post-sitemap.xml", "/category-sitemap.xml", "/page-sitemap.xml")
                for u in sps.parse_sitemap(maps[m])[1]} | {BASE + "/"}
    menu = set(sps.extract_menu_links(home, BASE))
    assert len(pages) < 25
    assert {p["url"] for p in pages} == all_urls | menu


def test_menu_links_extracted():
    links = sps.extract_menu_links(make_site()[0], BASE)
    assert BASE + "/hakkimizda/" in links and BASE + "/iletisim/" in links
    assert not any("other.com" in u or "cart" in u or "gizli" in u for u in links)


def test_parse_sitemap():
    assert sps.parse_sitemap("<sitemapindex><loc>https://a/x.xml</loc></sitemapindex>") == (True, ["https://a/x.xml"])
    assert sps.parse_sitemap(urlset(["https://a/1"])) == (False, ["https://a/1"])


@pytest.mark.parametrize("url,sm,expected", [
    (BASE + "/", "", "ana"),
    (BASE + "/hakkimizda/", "page-sitemap.xml", "kurumsal"),
    (BASE + "/iletisim", "", "kurumsal"),
    (BASE + "/blog/", "", "liste"),
    (BASE + "/okullar/", "", "liste"),
    (BASE + "/sehirler/", "", "liste"),
    (BASE + "/kategori/x/", "", "liste"),
    (BASE + "/yurtdisi_dil_okullari/malta/", "", "liste"),
    (BASE + "/yurtdisi_dil_okullari/malta/okul-x/", "", "okul"),
    (BASE + "/blog/bir-yazi/", "", "icerik"),
    (BASE + "/rehber/vize/", "", "icerik"),
    (BASE + "/yazi-x/", "post-sitemap.xml", "icerik"),
    (BASE + "/abc/def/", "school-sitemap.xml", "okul"),
    (BASE + "/abc/def/", "product-sitemap.xml", "okul"),
    (BASE + "/xyz/", "category-sitemap.xml", "liste"),
    (BASE + "/rastgele/", "page-sitemap.xml", "liste"),
    (BASE + "/rastgele/alt/", "page-sitemap.xml", "diger"),
])
def test_classify(url, sm, expected):
    assert sps.classify(url, sm) == expected
