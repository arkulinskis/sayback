"""Server tests against the strict mock of Anvil (tools/testing/mock).

    python tools/testing/test_server.py          -> prints ALL OK, or the first failure

call(name, ...) runs a server function the way the browser does: by name, with require_user enforced,
and the reply must be JSON (a datetime or a row in a reply fails here, like it would break the page).
Add tests for every new server function: the happy path, bad input, and someone who isn't allowed.
"""
import datetime as dt
import importlib
import json
import os
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_tmp = pathlib.Path(tempfile.mkdtemp())
shutil.copytree(PROJECT / "server_code", _tmp / "app")
shutil.copy(PROJECT / "client_code" / "courses.py", _tmp / "app" / "courses.py")  # shared client+server module
(_tmp / "app" / "__init__.py").write_text("")
os.environ["ANVIL_APP_YAML"] = str(PROJECT / "anvil.yaml")  # the mock's tables follow the app's own schema
sys.path[:0] = [str(HERE / "mock"), str(_tmp)]
import anvil.server  # noqa: E402
import anvil.users  # noqa: E402
import anvil.secrets  # noqa: E402
anvil.secrets.SECRETS["admin_emails"] = "admin@example.com"  # the App Secret, faked
from anvil.tables import app_tables as T  # noqa: E402

M = {p.stem: importlib.import_module("app." + p.stem) for p in sorted((PROJECT / "server_code").glob("*.py"))}
now = dt.datetime.now(dt.timezone.utc)


def call(name, *args):
    r = anvil.server.call(name, *args)
    json.dumps(r)  # strict: must be JSON-able
    return r


def as_user(row):
    anvil.users.CURRENT[0] = row
    anvil.server.session.use(row.get_id() if row is not None else None)


def denied(name, *args):
    try:
        call(name, *args)
    except anvil.server.PermissionDenied:
        return True
    return False


def ok(r, msg=""):
    assert isinstance(r, dict) and r.get("ok"), (msg, r)
    return r


def bad(r, msg=""):
    assert isinstance(r, dict) and r.get("ok") is False and r.get("error"), (msg, r)
    return r


def person(email, name=None, **kw):
    return T.users.add_row(email=email, enabled=True, signed_up=now, display_name=name, **kw)


# ---------------------------------------------------------------------------------- accounts
admin = person("admin@example.com", "The Admin")
ana = person("ana@example.com", "Ana")
bob = person("bob@example.com")

as_user(None)
assert call("get_me") is None
assert denied("update_profile", "X")
as_user(admin)
assert call("get_me")["is_admin"] is True, "ADMIN_EMAILS become admins on first sign-in"
as_user(ana)
me = call("get_me")
assert me["name"] == "Ana" and me["is_admin"] is False
assert ana["last_seen"] is not None
as_user(bob)
assert call("get_me")["name"] == "Bob", "a name comes from the email when none is set"
bad(call("update_profile", " x "))
assert ok(call("update_profile", "  Bob   Stone "))["me"]["name"] == "Bob Stone"

# ---------------------------------------------------------------------------------- feedback
as_user(None)
bad(call("submit_feedback", "bug", "hi"))
ok(call("submit_feedback", "bug", "The button is broken", "guest@example.com", {"page": "#home", "evil": "x" * 9999}))
fb = T.feedback.search()[0]
assert fb["name"] == "Guest" and fb["email"] == "guest@example.com" and "evil" not in fb["context"] and fb["status"] == "new"
for i in range(4):
    ok(call("submit_feedback", "idea", "Idea number %d" % i))
bad(call("submit_feedback", "idea", "One too many this hour"), "rate limit")
as_user(ana)
ok(call("submit_feedback", "nonsense-kind", "Signed-in feedback"))
assert T.feedback.get(message="Signed-in feedback")["kind"] == "other"
assert denied("list_feedback")
as_user(admin)
lst = call("list_feedback")
assert lst["counts"]["new"] == 6 and len(lst["items"]) == 6
fid = lst["items"][0]["id"]
ok(call("set_feedback_status", fid, "done", "Fixed it"))
assert call("list_feedback", "done")["items"][0]["note"] == "Fixed it"
bad(call("set_feedback_status", fid, "weird"))
bad(call("set_feedback_status", "nope", "done"))
ok(call("delete_feedback", fid))
assert len(call("list_feedback")["items"]) == 5

# ---------------------------------------------------------------------------------- admin
as_user(ana)
for fn, args in [("admin_overview", ()), ("list_users", ()), ("set_admin", (bob.get_id(), True)), ("demo_load", ()), ("demo_remove", ())]:
    assert denied(fn, *args), fn
as_user(admin)
ov = call("admin_overview")
assert ov["users"] == 3 and ov["admins"] == 1 and ov["feedback_new"] == 5
assert len(call("list_users")["users"]) == 3 and len(call("list_users", "bob")["users"]) == 1
ok(call("set_admin", bob.get_id(), True))
assert bob["is_admin"] is True
bad(call("set_admin", admin.get_id(), False), "can't remove your own admin")
ok(call("set_enabled", bob.get_id(), False))
assert bob["enabled"] is False
bad(call("set_enabled", admin.get_id(), False))
ok(call("set_enabled", bob.get_id(), True))
ok(call("set_admin", bob.get_id(), False))
assert bob["is_admin"] is False

# ---------------------------------------------------------------------------------- Sayback: catalog + access
import hashlib as _h, hmac as _hm, time as _t
import anvil.secrets as _sec
Cat, Shop, L, A = M["Catalog"], M["Shop"], M["Listening"], M["Audio"]
assert len(Cat.lessons("en-es")) == 150 and len(Cat.lessons("es-en")) == 150
assert all(len(x["pairs"]) == 20 for x in Cat.lessons("en-es")), "20 new sentences in every lesson"
assert Cat.neighbours("en-es", "L1-01") == (None, "L1-02") and Cat.neighbours("en-es", "L5-30")[1] is None
assert Cat.is_free("L1-01") and not Cat.is_free("L1-02")
carla = person("carla@example.com", "Carla")
as_user(None)
assert denied("library") and denied("get_lesson", "en-es", "L1-01") and denied("save_progress", "en-es", "L1-01", 10)
as_user(carla)
lib = call("library", None, None, now.date().isoformat())
assert lib["course"] == "en-es" and len(lib["lessons"]) == 30 and lib["lessons"][0]["state"] == "open"
assert lib["lessons"][1]["state"] == "locked" and lib["next"]["code"] == "L1-01" and lib["stats"]["streak"] == 0
assert M["DemoData"].state() == "loaded", "demo loads on first library visit"
les = ok(call("get_lesson", "en-es", "L1-01"))
assert les["locked"] == "" and les["url"] is None and les["audio"] is False, "no storage set up yet: no link"
assert len(les["pairs"]) == 20 and les["next"]["code"] == "L1-02" and les["next"]["locked"]
lk = ok(call("get_lesson", "en-es", "L1-02"))
assert lk["locked"] == "level1" and len(lk["pairs"]) == 3 and lk["url"] is None, "locked: a taste of 3 sentences, no audio"
assert ok(call("get_lesson", "en-es", "L2-01"))["locked"] == "level2"
bad(call("get_lesson", "en-es", "L9-99"))
bad(call("get_lesson", "xx-yy", "L1-01"))

# audio: a public test address, then private R2 links
as_user(admin)
ok(call("admin_save_shop", {"audio_base": "https://media.example.com/sb"}))
as_user(carla)
assert ok(call("get_lesson", "en-es", "L1-01"))["url"] == "https://media.example.com/sb/en-es/L1/L1-01.mp3"
_sec.SECRETS["r2_url"] = "r2://AKIDEXAMPLE:secretKEY@acc123/sayback-audio"
les = ok(call("get_lesson", "es-en", "L1-01"))
assert les["url"].startswith("https://acc123.r2.cloudflarestorage.com/sayback-audio/es-en/L1/L1-01.mp3?X-Amz-Algorithm=AWS4-HMAC-SHA256")
assert "response-content-disposition=attachment" in les["download"] and les["transcript"].split("?")[0].endswith("L1-01.txt")
assert A.parse_r2("r2://nope") is None and A.status() == "r2"
cfg = {"key": "AKIAIOSFODNN7EXAMPLE", "secret": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", "host": "examplebucket.s3.amazonaws.com", "region": "us-east-1"}
assert A.presign(cfg, "GET", "/test.txt", 86400, when=dt.datetime(2013, 5, 24, tzinfo=dt.timezone.utc)).endswith(
    "X-Amz-Signature=aeeed9bbccd4d02ee5c0109b86d86835f995330da4c265957d157751f604d404"), "AWS's own presign example"

# progress + streak
bad(call("save_progress", "en-es", "L1-02", 100, 30), "locked lessons don't save")
ok(call("save_progress", "en-es", "L1-01", 600, 60, False, now.date().isoformat()))
ok(call("save_progress", "en-es", "L1-01", 620, 9999, False, now.date().isoformat()))  # listened is capped at 120
lib = call("library", "en-es", 1, now.date().isoformat())
assert lib["lessons"][0]["state"] == "started" and lib["next"]["position"] == 620 and lib["stats"]["today_minutes"] == 3
assert lib["stats"]["streak"] == 1
T.listening.add_row(user=carla, course="en-es", day=now.date() - dt.timedelta(days=1), seconds=900, is_demo=False)
T.listening.add_row(user=carla, course="en-es", day=now.date() - dt.timedelta(days=3), seconds=900, is_demo=False)
st = call("library", "en-es", 1, now.date().isoformat())["stats"]
assert st["streak"] == 3 and st["rest_used"], "one missed day in 7 is a rest day"
T.listening.add_row(user=carla, course="en-es", day=now.date() - dt.timedelta(days=5), seconds=900, is_demo=False)
assert call("library", "en-es", 1, now.date().isoformat())["stats"]["streak"] == 3, "a second gap within 7 days ends it"
r = ok(call("save_progress", "en-es", "L1-01", 2600, 60, False, now.date().isoformat()))
assert r["done"] and r["newly_done"]
ok(call("save_progress", "en-es", "L1-01", 2650, 30, False, now.date().isoformat()))
pr = T.progress.get(user=carla, course="en-es", code="L1-01")
assert pr["completions"] == 1 and pr["position"] == 0, "a finish counts once, and the next play starts at the top"
assert call("library", "en-es", 1, now.date().isoformat())["lessons"][0]["state"] == "done"
ok(call("set_done", "en-es", "L1-01", False))
assert not T.progress.get(user=carla, course="en-es", code="L1-01")["done"]
bad(call("set_done", "en-es", "L3-01", True))

# shop: closed -> waitlist, then Payment Links
info = ok(call("shop_info", "en-es"))
assert [p["kind"] for p in info["products"]] == ["level", "complete", "bundle"] and not any(p["open"] for p in info["products"])
assert [p["price"] for p in info["products"]] == [15, 59, 119], "$15 a level, $59 the course"
assert [g["kind"] for g in info["gifts"]] == ["level", "complete", "bundle"] and info["gifts"][0]["product"] == "es1"
assert [p["kind"] for p in ok(call("shop_info", "es-en"))["products"]] == ["level", "complete"], "no bundle for Spanish speakers"
assert [p["product"] for p in ok(call("shop_info", "en-fr"))["products"]] == ["fr1", "frall", "trio"]
assert ok(call("shop_info", "en-fr", "fr3"))["products"][0]["product"] == "fr3", "a locked lesson's level is offered first"
bad(call("shop_info", "zz"))
assert ok(call("checkout", "es1"))["waitlist"] is True
bad(call("checkout", "nope"))
as_user(None)
assert denied("checkout", "es1")
bad(call("join_waitlist", "not-an-email", "en-es"))
ok(call("join_waitlist", "fan@example.com", "en-es", "landing"))
assert ok(call("join_waitlist", "FAN@example.com", "en-es"))["already"] is True
as_user(admin)
bad(call("admin_save_shop", {"links": {"es1": "http://not-secure"}}))
bad(call("admin_save_shop", {"prices": {"level": "free"}}))
sh = ok(call("admin_save_shop", {"links": {"es1": "https://buy.stripe.com/test_es1", "esall": "https://buy.stripe.com/test_esall"},
                                  "prices": {"level": 35}, "free_lessons": 2}))
assert sh["settings"]["prices"]["level"] == 35 and sh["free_lessons"] == 2
assert not any(x["kind"] == "upgrade" for x in sh["products"]), "the old upgrade isn't offered any more"
assert sh["products"][0]["success_url"].endswith("/#thanks/es1") and sh["webhook_url"].endswith("/_/api/stripe")
as_user(carla)
assert ok(call("get_lesson", "en-es", "L1-02"))["locked"] == "", "free lessons follow the setting"
url = ok(call("checkout", "es1"))["url"]
ref = "%s-es1" % Shop.user_ref(carla)
assert url.startswith("https://buy.stripe.com/test_es1?client_reference_id=" + ref) and "prefilled_email=carla%40example.com" in url
assert Shop.user_from_ref(Shop.user_ref(carla)) == carla and Shop.user_from_ref("x") is None

# webhook: signature, grant, duplicate, refund
secret = "whsec_test"
body = json.dumps({"type": "checkout.session.completed", "data": {"object": {
    "id": "cs_1", "client_reference_id": ref, "payment_status": "paid", "amount_total": 3500, "currency": "usd",
    "payment_intent": "pi_1", "customer_details": {"email": "carla@example.com"}}}}).encode()
ts = int(_t.time())
sig = "t=%d,v1=%s" % (ts, _hm.new(secret.encode(), str(ts).encode() + b"." + body, _h.sha256).hexdigest())
assert Shop.verify(body, sig, secret) and not Shop.verify(body + b" ", sig, secret) and not Shop.verify(body, sig, "other")
assert not Shop.verify(body, sig, secret, now=ts + 999), "old signatures are refused"
anvil.server.request.body, anvil.server.request.headers = body, {"Stripe-Signature": sig}
assert anvil.server.ENDPOINTS["/stripe"]().status == 503, "no secret set yet"
_sec.SECRETS["stripe_webhook_secret"] = secret
res = anvil.server.ENDPOINTS["/stripe"]()
assert res.status == 200 and json.loads(res.body)["result"] == "granted", res.body
assert json.loads(anvil.server.ENDPOINTS["/stripe"]().body)["result"] == "duplicate"
anvil.server.request.headers = {"Stripe-Signature": "t=%d,v1=bad" % ts}
assert anvil.server.ENDPOINTS["/stripe"]().status == 400
assert Cat.owned_levels(carla, "en-es") == {1}
assert call("has_product", "es1")["owned"] and not call("has_product", "esall")["owned"]
lib = call("library", "en-es", 1, now.date().isoformat())
assert lib["lessons"][5]["state"] == "open" and lib["lessons"][0]["state"] != "locked"
assert [(p["product"], p["kind"]) for p in lib["shop"]["products"]] == [("es2", "level"), ("esall", "complete"), ("trio", "bundle")], \
    "Level 1 owners see Level 2 and the rest of the course"
bad(call("checkout", "es1"), "already owned")
assert len(call("my_purchases")["purchases"]) == 1
assert Shop.handle_event({"type": "checkout.session.completed", "data": {"object": {"id": "cs_2", "payment_status": "unpaid",
                                                                                  "client_reference_id": ref}}}) == "waiting"
assert Shop.handle_event({"type": "checkout.session.completed", "data": {"object": {"id": "cs_3", "payment_status": "paid",
                                                                                  "client_reference_id": "1_2-bogus"}}}) == "unknown product"
assert Shop.handle_event({"type": "charge.refunded", "data": {"object": {"payment_intent": "pi_1", "refunded": False}}}) == "partial refund ignored"
assert Shop.handle_event({"type": "charge.refunded", "data": {"object": {"payment_intent": "pi_1", "refunded": True}}}) == "refunded 1"
assert Cat.owned_levels(carla, "en-es") == set(), "a refund locks the levels again"
assert Shop.handle_event({"type": "invoice.paid"}) == "ignored"

# admin: sales, grants (also before the account exists), refunds, waitlist, audio test
as_user(carla)
for fn, args in [("admin_shop", ()), ("admin_save_shop", ({},)), ("admin_sales", ()), ("admin_grant", ("a@b.co", "es1")),
                 ("admin_waitlist", ()), ("admin_audio_test", ()), ("admin_set_refunded", ("x", True))]:
    assert denied(fn, *args), fn
as_user(admin)
sales = call("admin_sales")
assert sales["total"] >= 1 and sales["refunded"] >= 1 and sales["purchases"][0]["email"]
carla_buy = [p for p in sales["purchases"] if p["email"] == "carla@example.com"][0]
ok(call("admin_set_refunded", carla_buy["id"], False))
assert Cat.owned_levels(carla, "en-es") == {1}
bad(call("admin_grant", "nope", "esall"))
bad(call("admin_grant", "dora@example.com", "zzz"))
assert ok(call("admin_grant", "dora@example.com", "enall"))["has_account"] is False
dora = person("dora@example.com", "Dora")
as_user(dora)
call("get_me")
assert Cat.owned_levels(dora, "es-en") == {1, 2, 3, 4, 5}, "a gift waiting for an email joins the new account"
assert ok(call("get_lesson", "es-en", "L5-30"))["locked"] == ""
as_user(admin)
wl = call("admin_waitlist")
assert any(i["email"] == "fan@example.com" for i in wl["items"]) and "fan@example.com" in wl["csv"] and "demo@example.com" not in wl["csv"]
ok(call("admin_waitlist_remove", [i for i in wl["items"] if i["email"] == "fan@example.com"][0]["id"]))
assert ok(call("admin_audio_test"))["url"].startswith("https://acc123.r2")
ov = call("admin_overview")
assert ov["shop"]["sales"] >= 1 and ov["listening"]["minutes_week"] >= 1 and ov["shop"]["shop_open"]
assert ok(call("get_lesson", "en-es", "L4-10"))["locked"] == "", "admins hear everything"

# demo data
ok(call("demo_remove"))
assert M["DemoData"].state() == "removed" and not T.users.search(is_demo=True) and not T.purchases.search(is_demo=True)
assert T.purchases.get(email="carla@example.com") is not None, "removing demo data keeps real data"
as_user(carla)
call("library")
assert M["DemoData"].state() == "removed", "removed demo data doesn't come back by itself"
as_user(admin)
ok(call("demo_load"))
ok(call("demo_load"))
assert len(T.users.search(is_demo=True)) == len(M["DemoData"].DEMO_USERS), "reloading replaces the demo instead of doubling it"

# ---------------------------------------------------------------------------------- Stripe Checkout (secret key): exact prices, credit, $59 cap
import anvil.http as _http  # noqa: E402
as_user(admin)
ok(call("admin_save_shop", {"prices": {"level": 15, "complete": 59, "bundle": 119}}))
_sec.SECRETS["stripe_secret_key"] = "sk_test_x"
_http.REPLIES["https://api.stripe.com/v1/checkout/sessions"] = {"id": "cs_new", "url": "https://checkout.stripe.com/c/pay/cs_new"}
gus = person("gus@example.com", "Gus")
as_user(gus)
assert all(p["open"] for p in ok(call("shop_info", "en-fr"))["products"]), "a secret key opens the shop"
r = ok(call("checkout", "fr2"))
assert r["url"] == "https://checkout.stripe.com/c/pay/cs_new"
sent = _http.CALLS[-1]
assert "unit_amount%5D=1500" in sent["data"] and ("client_reference_id=%s-fr2" % Shop.user_ref(gus)) in sent["data"]
assert sent["headers"]["Authorization"] == "Bearer sk_test_x" and "thanks%2Ffr2" in sent["data"]


def paid(user, product, cents, sid):
    return Shop.handle_event({"type": "checkout.session.completed", "data": {"object": {
        "id": sid, "client_reference_id": "%s-%s" % (Shop.user_ref(user), product), "payment_status": "paid",
        "amount_total": cents, "currency": "usd", "payment_intent": "pi_" + sid}}})


assert paid(gus, "fr1", 1500, "g1") == "granted" and paid(gus, "fr2", 1500, "g2") == "granted"
offers = ok(call("shop_info", "en-fr"))["products"]
assert [(o["product"], o["price"]) for o in offers[:2]] == [("fr3", 15), ("frall", 29)], offers
assert offers[1]["credit"] and offers[1]["levels"] == [3, 4, 5]
call("checkout", "frall")
assert "unit_amount%5D=2900" in _http.CALLS[-1]["data"], "the rest of the course: $59 minus two levels"
assert paid(gus, "fr3", 1500, "g3") == "granted"
assert ok(call("shop_info", "en-fr"))["products"][0]["price"] == 14, "a level never costs more than the rest of the course"
assert paid(gus, "fr4", 1400, "g4") == "granted"
last = ok(call("shop_info", "en-fr"))["products"]
assert [(o["product"], o["price"]) for o in last] == [("fr5", 0), ("trio", 119)], last
n = len(_http.CALLS)
r = ok(call("checkout", "fr5"))
assert r["granted"] and len(_http.CALLS) == n, "the last level is free once $59 is paid, no Stripe call"
assert Cat.owned_levels(gus, "en-fr") == {1, 2, 3, 4, 5}
assert ok(call("shop_info", "en-fr"))["products"][0] == dict(ok(call("shop_info", "en-fr"))["products"][0], kind="complete", owned=True)
gr = call("checkout", "esall", True)
assert "unit_amount%5D=5900" in _http.CALLS[-1]["data"] and "client_reference_id=%s-gesall" % Shop.user_ref(gus) in _http.CALLS[-1]["data"]
_http.REPLIES["https://api.stripe.com/v1/checkout/sessions"] = _http.HttpError(402, "card_declined")
bad(call("checkout", "es1"), "Stripe down -> a friendly error")
del _http.REPLIES["https://api.stripe.com/v1/checkout/sessions"]
del _sec.SECRETS["stripe_secret_key"]
as_user(admin)
assert call("admin_shop")["status"]["stripe_secret_key"] is False

# ---------------------------------------------------------------------------------- Spoken Miles: 4 courses, bundle, gifts, offline, ads
assert Cat.COURSES == ("en-es", "en-fr", "en-it", "es-en"), Cat.COURSES
assert len(Cat.lessons("en-fr")) == 150 and len(Cat.lessons("en-it")) == 150
assert all(len(x["pairs"]) >= 17 for x in Cat.lessons("en-fr") + Cat.lessons("en-it")), "about 20 phrases a lesson"
assert Cat.lesson("en-fr", "L1-01")["pairs"][0][1].startswith("Bonjour"), Cat.lesson("en-fr", "L1-01")["pairs"][0]
eva = person("eva@example.com", "Eva")
as_user(eva)
lib = call("library", "en-it", 1, now.date().isoformat())
assert lib["course"] == "en-it" and [c["course"] for c in lib["courses"]] == list(Cat.COURSES)
assert ok(call("get_lesson", "en-it", "L1-01"))["locked"] == "" and ok(call("get_lesson", "en-it", "L1-05"))["locked"] == "level1"
# the bundle: one payment -> Spanish, French and Italian, all five levels
as_user(admin)
ok(call("admin_save_shop", {"links": {"trio": "https://buy.stripe.com/test_trio", "itall": "https://buy.stripe.com/test_itall"}}))
as_user(eva)
url = ok(call("checkout", "trio"))["url"]
eref = Shop.user_ref(eva)
assert "client_reference_id=%s-trio" % eref in url
assert Shop.handle_event({"type": "checkout.session.completed", "data": {"object": {
    "id": "cs_trio", "client_reference_id": eref + "-trio", "payment_status": "paid", "amount_total": 24900,
    "currency": "usd", "payment_intent": "pi_trio", "customer_details": {"email": "eva@example.com"}}}}) == "granted"
assert all(Cat.owned_levels(eva, c) == {1, 2, 3, 4, 5} for c in ("en-es", "en-fr", "en-it")) and not Cat.owned_levels(eva, "es-en")
assert call("has_product", "trio")["owned"] and len(T.purchases.search(session="cs_trio")) == 3
assert [r["amount"] for r in T.purchases.search(session="cs_trio")].count(24900) == 1, "the amount is counted once"
assert Shop.handle_event({"type": "checkout.session.completed", "data": {"object": {
    "id": "cs_trio", "client_reference_id": eref + "-trio", "payment_status": "paid"}}}) == "duplicate"
bad(call("checkout", "trio"), "already owned")
# a gift: the buyer pays, gets a code, personalises it; someone else redeems it; a refund closes it
gurl = ok(call("checkout", "itall", True))["url"]
assert "client_reference_id=%s-gitall" % eref in gurl, "owners can still buy it as a gift"
bad(call("checkout", "itup", True), "upgrades aren't gifts")
bad(call("checkout", "it3", True), "level gifts start at Level 1")
assert Shop.handle_event({"type": "checkout.session.completed", "data": {"object": {
    "id": "cs_gift", "client_reference_id": eref + "-gitall", "payment_status": "paid", "amount_total": 14900,
    "currency": "usd", "payment_intent": "pi_gift", "customer_details": {"email": "eva@example.com"}}}}) == "gift"
g = call("latest_gift", "itall")["gift"]
assert g and g["kind"] == "complete" and len(g["code"]) == 12 and not g["redeemed"]
assert ok(call("set_gift_note", g["code"], "Dad", "For all those miles to work."))["gift"]["to_name"] == "Dad"
assert len(call("my_gifts")["gifts"]) == 1
dad = person("dad@example.com", "Dad")
as_user(dad)
bad(call("set_gift_note", g["code"], "x", "y"), "only the buyer edits the card")
bad(call("gift_card", g["code"]))
pub = ok(call("gift_public", g["nice"].lower()))["gift"]
assert pub["to_name"] == "Dad" and pub["from_name"] == "Eva" and "buyer_email" not in pub
bad(call("gift_public", "NOPE-NOPE-NOPE"))
r = ok(call("redeem_gift", g["code"]))
assert r["course"] == "en-it" and Cat.owned_levels(dad, "en-it") == {1, 2, 3, 4, 5}
assert ok(call("redeem_gift", g["code"]))["already"] is True
as_user(eva)
assert Cat.owned_levels(eva, "en-it") == {1, 2, 3, 4, 5}
as_user(person("thief@example.com", "Thief"))
bad(call("redeem_gift", g["code"]), "a gift opens once")
assert Shop.handle_event({"type": "charge.refunded", "data": {"object": {"payment_intent": "pi_gift", "refunded": True}}}) == "refunded 2"
assert Cat.owned_levels(dad, "en-it") == set(), "refunding a gift locks it again"
as_user(admin)
ag = call("admin_gifts")
assert ag["total"] == 1 and ag["gifts"][0]["redeemed_email"] == "dad@example.com"
fg = ok(call("admin_make_gift", "frall", "Podcast giveaway"))["gift"]
as_user(dad)
assert ok(call("redeem_gift", fg["code"]))["course"] == "en-fr" and Cat.owned_levels(dad, "en-fr") == {1, 2, 3, 4, 5}
# offline + downloads
as_user(eva)
di = call("downloads_info", "en-fr")
assert di["course"] == "en-fr" and len(di["levels"]) == 5 and all(lv["open"] for lv in di["levels"]) and di["levels"][0]["mb"] > 100
op = ok(call("offline_pack", "en-fr", ["L1-01", "L1-02", "L9-99"]))
assert [x["code"] for x in op["items"]] == ["L1-01", "L1-02"] and op["items"][0]["meta"]["pairs"] and op["items"][0]["url"].startswith("https://")
assert "response-content-disposition" in ok(call("offline_pack", "en-fr", ["L1-01"], True))["items"][0]["url"]
as_user(ana)
assert [x["code"] for x in ok(call("offline_pack", "en-fr", ["L1-01", "L2-01"]))["items"]] == ["L1-01"], "locked lessons are left out"
bad(call("offline_pack", "zz", ["L1-01"]))
# ads: first touch kept on the account, counted per source
as_user(eva)
assert ok(call("note_ad", {"source": "meta", "campaign": "dad-gift", "page": "#gift", "bogus": "x"}))["saved"] is True
assert ok(call("note_ad", {"source": "google"}))["saved"] is False, "first touch wins"
assert eva["ad_source"] == {"source": "meta", "campaign": "dad-gift", "page": "#gift"}
as_user(eva)
for fn, args in [("admin_customers", ()), ("admin_ads", ()), ("admin_gifts", ()), ("admin_make_gift", ("frall",))]:
    assert denied(fn, *args), fn
as_user(admin)
cu = call("admin_customers", "eva@")
assert cu["customers"][0]["email"] == "eva@example.com" and cu["customers"][0]["source"] == "meta" and "eva@example.com" in cu["csv"]
ads = call("admin_ads")
meta_row = [r for r in ads["rows"] if r["source"] == "meta"][0]
assert meta_row["signups"] == 1 and meta_row["buyers"] == 1 and meta_row["revenue_cents"] >= 24900 and meta_row["conversion"] == 100.0
assert any(p["page"] == "#learn/french" for p in ads["pages"])

# ---------------------------------------------------------------------------------- New Dawn: timelines, marks, parked review, miles
import base64  # noqa: E402
TL = M["Timeline"]
for c in ("en-es", "en-fr", "en-it", "es-en"):
    rows = TL.phrases(c, "L1-01")
    assert len(rows) > 60 and all(a["end"] <= b["t"] + 1.6 for a, b in zip(rows, rows[1:])), c
    assert TL.words(c, "L1-01", rows[0]["num"])[0], c
as_user(ana)
line = ok(call("get_lesson", "en-es", "L1-01"))
assert len(line["line"]) % 10 == 0 and line["seconds"] == 2700 and line["teachers"] == [], "no teacher is claimed until there is one"
p5 = TL.phrases("en-es", "L1-01")[5]
assert ok(call("save_marks", [{"course": "en-es", "code": "L1-01", "t": p5["t"] + 2, "kind": "saved"},
                              {"course": "en-es", "code": "L1-01", "t": p5["t"] + 2, "kind": "again"},
                              {"course": "en-es", "code": "L2-05", "t": 100, "kind": "saved"},      # locked for Ana
                              {"course": "en-es", "code": "L1-01", "t": -4, "kind": "saved"}, "junk"]))["saved"] == 2
bad(call("save_marks", "junk"))
assert call("marks_count")["count"] == 1
rv = ok(call("parked_review", "en-es"))
it = rv["items"][0]
assert it["from"] < it["turn"] < it["reveal"] < it["to"] and it["prompt"] and it["answer"] and it["times"] == 2 and it["kind"] == "saved"
bad(call("report_line", it["id"], ""))
assert ok(call("report_line", it["id"], "The second word is cut off"))["mark"]["report"] == "open"
as_user(bob)
bad(call("mark_known", it["id"]), "only your own phrases")
bad(call("report_line", it["id"], "not mine"))
assert ok(call("parked_review"))["items"] == []
assert denied("admin_reports") and denied("admin_teachers") and denied("admin_trip") and denied("admin_teacher_add", "en-es", 1, "X Y", "", "2026-12-01", True)
as_user(admin)
rep = call("admin_reports")["reports"]
assert len(rep) == 1 and rep[0]["note"].startswith("The second")
ok(call("admin_report_status", it["id"], "fixed"))
as_user(ana)
assert ok(call("parked_review"))["reports"][0]["report"] == "fixed"
ok(call("mark_known", it["id"]))
assert call("marks_count")["count"] == 0
assert ok(call("mile_log"))["trip"] is None
bad(call("set_trip", "abc", 5, "km"))
bad(call("set_trip", 500, 10, "km"), "faster than a car")
assert ok(call("set_trip", 18, 25, "km"))["trip"] == {"dist": 18.0, "minutes": 25, "unit": "km"}
assert ok(call("mile_log"))["trip"]["dist"] == 18.0
assert ok(call("set_trip", 0, 0, "km"))["trip"] is None

# teachers: only a real, dated, agreed check is shown
as_user(admin)
bad(call("admin_teacher_add", "en-es", 1, "Test Teacher", "", "2026-12-01", False))
bad(call("admin_teacher_add", "en-es", 1, "Test Teacher", "", "2999-01-01", True))
tid = ok(call("admin_teacher_add", "en-es", 1, "Test Teacher", "From Madrid", "2026-12-01", True))["teacher"]["id"]
as_user(ana)
assert ok(call("get_lesson", "en-es", "L1-01"))["teachers"][0]["name"] == "Test Teacher"
assert ok(call("get_lesson", "en-fr", "L1-01"))["teachers"] == []
as_user(admin)
ok(call("admin_teacher_remove", tid))

# trip pack: nothing to buy until it is imported, connected and switched on
as_user(ana)
assert ok(call("trip_info", "en-es"))["open"] is False and ok(call("trip_info", "en-es"))["lessons"] == []
bad(call("checkout", "estrip"), "not on sale")
bad(call("trip_info", "es-en"))
assert not any(o["kind"] == "trip" for o in ok(call("shop_info", "en-es"))["products"])
as_user(admin)
one = {"seconds": 700, "mb": 5.0, "marks": [10, 20, 650, 690], "tl": "02s0f0g000" + "0500f0g4mp",
       "title": {"en": "Test", "es": "Prueba"}, "situation": {"en": "A test", "es": "Una prueba"}, "pairs": [["Hello", "Hola", "F"], ["Thanks", "Gracias", "M"]]}
bad(call("admin_trip_import", "{}"))
bad(call("admin_trip_import", json.dumps({"kind": "spoken-miles-trip-pack", "lessons": [dict(one, n=1, course="en-es", code="T-09")]})))
bad(call("admin_trip_switch", "en-es", True), "not complete")
packs = [dict(one, n=n, course="en-es", code="T-%02d" % n) for n in range(1, 7)]
assert ok(call("admin_trip_import", json.dumps({"kind": "spoken-miles-trip-pack", "lessons": packs})))["count"] == 6
assert ok(call("admin_trip_switch", "en-es", True))["courses"][0]["selling"]
tina = person("tina@example.com", "Tina")
as_user(tina)
ti = ok(call("trip_info", "en-es"))
assert ti["open"] and not ti["owned"] and len(ti["lessons"]) == 6 and ti["price"] == 9
assert ok(call("get_lesson", "en-es", "T-01"))["locked"] == "trip", "locked before buying"
assert any(o["kind"] == "trip" and not o["owned"] for o in ok(call("shop_info", "en-es"))["products"])
bad(call("checkout", "estrip", True), "not a gift")
ok(call("checkout", "estrip"))
before = [(o["product"], o["price"]) for o in ok(call("shop_info", "en-es"))["products"] if o["kind"] != "trip"]
assert paid(tina, "estrip", 900, "t1") == "granted"
assert Cat.owned_levels(tina, "en-es") == set() and TL.phrases("en-es", "T-01")[1]["new"]
assert before == [(o["product"], o["price"]) for o in ok(call("shop_info", "en-es"))["products"] if o["kind"] != "trip"], "the pack changes no course price"
tl = ok(call("get_lesson", "en-es", "T-01"))
assert not tl["locked"] and tl["seconds"] == 700 and tl["next"]["code"] == "T-02" and len(tl["pairs"]) == 2, tl
assert ok(call("get_lesson", "en-es", "L1-07"))["locked"] == "level1", "the pack opens no course lesson"
ok(call("save_progress", "en-es", "T-01", 690, 60))
lib = call("library", "en-es")
assert lib["trip"] == {"owned": True, "count": 6, "done": 1} and lib["next"]["code"] == "L1-01", lib["next"]
ok(call("save_marks", [{"course": "en-es", "code": "T-01", "t": 12, "kind": "saved"}]))
assert ok(call("parked_review"))["items"][0]["prompt"] == "Hello"
assert Shop.handle_event({"type": "charge.refunded", "data": {"object": {"payment_intent": "pi_t1", "refunded": True}}}).startswith("refunded")
assert ok(call("get_lesson", "en-es", "T-01"))["locked"] == "trip", "a refund locks it again"

# waitlists for things that don't exist yet
ok(call("join_waitlist", "quebec@example.com", "en-qc", "quebec page"))
bad(call("join_waitlist", "quebec@example.com", "en-xx", ""))
as_user(admin)
assert any(w["course_name"] == "Québec French" for w in call("admin_waitlist")["items"])

# a gift with a day and a voice message
as_user(eva)
assert paid(eva, "gfr1", 1500, "gv") == "gift"
gc = call("latest_gift", "fr1")["gift"]["code"]
later = (now + dt.timedelta(days=3)).isoformat()
as_user(dad)
bad(call("set_gift_date", gc, later, "x", "x"), "only the giver")
as_user(eva)
bad(call("set_gift_date", gc, "tomorrow", "", ""))
bad(call("set_gift_date", gc, (now - dt.timedelta(days=1)).isoformat(), "", ""))
voice = base64.b64encode(b"v" * 4000).decode()
bad(call("set_gift_voice", gc, voice, "text/html", 5))
bad(call("set_gift_voice", gc, voice, "audio/webm", 400))
bad(call("set_gift_voice", gc, base64.b64encode(b"v" * 950000).decode(), "audio/webm", 50))
ok(call("set_gift_voice", gc, voice, "audio/webm;codecs=opus", 5))
ex = ok(call("set_gift_date", gc, later, "2027-06-20 08:00", "America/Toronto"))["extras"]
assert ex["sealed"] and ex["voice"] and ex["voice_until"] > later
ok(call("set_gift_note", gc, "Papa", "A secret note"))
as_user(None)
sealed = ok(call("gift_public", gc))["gift"]
assert sealed["sealed"] and "message" not in sealed and "label" not in sealed and "voice" not in sealed and sealed["tz"] == "America/Toronto", sealed
bad(call("gift_voice", gc), "not before the day")
as_user(dad)
bad(call("redeem_gift", gc), "not before the day")
xr = T.gift_extras.get(code=gc)
xr["opens_at"] = now - dt.timedelta(minutes=1)
as_user(None)
opened = ok(call("gift_public", gc))["gift"]
assert not opened["sealed"] and opened["message"] == "A secret note" and opened["voice"]
assert base64.b64decode(ok(call("gift_voice", gc))["data"]) == b"v" * 4000
as_user(dad)
ok(call("redeem_gift", gc))
bad(call("delete_gift_voice", gc), "only the giver")
as_user(eva)
bad(call("set_gift_date", gc, later, "", ""), "already opened")
assert ok(call("delete_gift_voice", gc))["extras"]["voice"] is False
bad(call("gift_voice", gc))
xr.update(voice=__import__("anvil").BlobMedia("audio/webm", b"x" * 900), voice_until=now - dt.timedelta(days=1))
assert M["GiftDates"].clean_up() == 1 and xr["voice"] is None, "gone after its end date"
# a giver without a typed name is never shown by their email
nn = person("no.name.giver@example.com")
as_user(nn)
assert paid(nn, "gfr1", 1500, "gn") == "gift"
assert ok(call("gift_public", call("latest_gift", "fr1")["gift"]["code"]))["gift"]["from_name"] == ""

# ---------------------------------------------------------------------------------- Privacy & Terms
if "legal_server" in M:
    as_user(ana)
    st = call("legal_state")
    assert st["signedIn"] and st["accepted_version"] is None
    ok(call("legal_accept", st["version"], "signup"))
    assert ana["legal_source"] == "signup" and call("legal_state")["accepted_version"] == st["version"]

# ---------------------------------------------------------------------------------- schema check (App Board): names only, never data
r = anvil.server.ENDPOINTS["/schema-check"](tables="users, purchases,no_such_table")
json.dumps(r)
assert "email" in r["tables"]["users"] and "product" in r["tables"]["purchases"] and r["tables"]["no_such_table"] is None, r

# ---------------------------------------------------------------------------------- every callable is covered by a permission check
# A callable that changes data without require_user / a C.require_* check is a security hole. List the public ones here.
PUBLIC = {"log_client_error", "session_ping", "get_me", "submit_feedback", "legal_state", "legal_accept", "shop_info", "join_waitlist",
          "gift_public", "gift_voice", "trip_info"}
for name, (f, need) in sorted(anvil.server.CALLABLES.items()):
    if name in PUBLIC:
        continue
    assert need, "%s is callable by anyone: add require_user=True (or list it in PUBLIC in test_server.py)" % name

print("ALL OK (%d server functions)" % len(anvil.server.CALLABLES))
