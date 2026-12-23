#!/usr/bin/env python3
"""
Finds remote product and business transformation jobs and saves them to jobs.json for the website.
GitHub runs this a few times a day. Nothing personal belongs in this file: it is public.
"""

import hashlib
import html
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

# ============================ SETTINGS YOU CAN CHANGE ============================

DAYS_BACK = 7              # days of jobs to collect. The page shows 3 days unless 7 is chosen
TARGET_SALARY = 165000     # the pay wanted
LOWEST_SALARY = 155000     # lowest starting pay to list
KEEP_UNLISTED_PAY = True   # keep jobs that do not show pay

# Words typed into each company's own job search
COMPANY_SEARCHES = [
    "product manager", "AI product", "director product", "forward deployed", "AI transformation",
    "business transformation", "business analysis manager", "strategic initiatives",
]

# Words typed into the Himalayas remote job board
BOARD_SEARCHES = [
    "forward deployed product manager", "digital product manager", "AI product manager",
    "senior product manager healthcare", "product manager pharma", "product manager life sciences",
    "applied AI product", "senior product manager", "product manager",
    "business analysis manager", "business transformation",
    "forward deployed strategist", "AI strategist", "AI transformation", "AI enablement", "director product management",
    "principal product manager", "group product manager", "product owner", "product operations", "strategic initiatives",
]

# Company careers sites: (name, careers site, site name, sector, Fortune 500?)
COMPANIES = [
    ("Pfizer", "pfizer.wd1.myworkdayjobs.com", "PfizerCareers", "pharma", True),
    ("Johnson & Johnson", "jj.wd5.myworkdayjobs.com", "JJ", "pharma", True),
    ("Merck", "msd.wd5.myworkdayjobs.com", "SearchJobs", "pharma", True),
    ("Elevance Health", "elevancehealth.wd1.myworkdayjobs.com", "ANT", "healthcare", True),
    ("CVS Health / Aetna", "cvshealth.wd1.myworkdayjobs.com", "CVS_Health_Careers", "healthcare", True),
    ("The Cigna Group", "cigna.wd5.myworkdayjobs.com", "cignacareers", "healthcare", True),
    ("Humana", "humana.wd5.myworkdayjobs.com", "Humana_External_Career_Site", "healthcare", True),
    ("Bristol Myers Squibb", "bristolmyerssquibb.wd5.myworkdayjobs.com", "BMS", "pharma", True),
    ("Centene", "centene.wd5.myworkdayjobs.com", "Centene_External", "healthcare", True),
    ("Amgen", "amgen.wd1.myworkdayjobs.com", "Careers", "pharma", True),
    ("IQVIA", "iqvia.wd1.myworkdayjobs.com", "IQVIA", "pharma", True),
    ("Gilead Sciences", "gilead.wd1.myworkdayjobs.com", "gileadcareers", "pharma", True),
    ("Regeneron", "regeneron.wd1.myworkdayjobs.com", "Careers", "pharma", True),
    ("Biogen", "biibhr.wd3.myworkdayjobs.com", "external", "pharma", True),
    ("McKesson", "mckesson.wd3.myworkdayjobs.com", "External_Careers", "healthcare", True),
    ("Cencora", "myhrabc.wd5.myworkdayjobs.com", "Global", "pharma", True),
    ("Thermo Fisher Scientific", "thermofisher.wd5.myworkdayjobs.com", "ThermoFisherCareers", "pharma", True),
    ("Cardinal Health", "cardinalhealth.wd1.myworkdayjobs.com", "EXT", "healthcare", True),
    ("Labcorp", "labcorp.wd1.myworkdayjobs.com", "External", "healthcare", True),
    ("Abbott", "abbott.wd5.myworkdayjobs.com", "abbottcareers", "healthcare", True),
    ("GE HealthCare", "gehc.wd5.myworkdayjobs.com", "GEHC_ExternalSite", "healthcare", True),
    ("Medtronic", "medtronic.wd1.myworkdayjobs.com", "MedtronicCareers", "healthcare", False),
    ("Salesforce", "salesforce.wd12.myworkdayjobs.com", "External_Career_Site", "technology", True),
    ("athenahealth", "athenahealth.wd1.myworkdayjobs.com", "External", "healthcare", False),
    ("Highmark Health", "highmarkhealth.wd1.myworkdayjobs.com", "highmark", "healthcare", False),
    ("Allstate", "allstate.wd5.myworkdayjobs.com", "allstate_careers", "other", True),
    ("Capital One", "capitalone.wd12.myworkdayjobs.com", "Capital_One", "other", True),
    ("Zillow", "zillow.wd5.myworkdayjobs.com", "Zillow_Group_External", "technology", False),
]

# Companies that publish all their openings in one public list: (name, service, name on that service, sector)
FEEDS = [
    ("AcuityMD", "greenhouse", "acuitymd", "healthcare"),
    ("Ambience Healthcare", "ashby", "ambiencehealthcare", "healthcare"),
    ("Ascertain", "ashby", "ascertain", "healthcare"),
    ("Care Access", "greenhouse", "careaccess", "pharma"),
    ("CertifyOS", "ashby", "certifyos", "healthcare"),
    ("Clarium", "ashby", "clarium", "healthcare"),
    ("Collective Health", "greenhouse", "collectivehealth", "healthcare"),
    ("Doctronic", "ashby", "doctronic", "healthcare"),
    ("Flatiron Health", "greenhouse", "flatironhealth", "pharma"),
    ("Fullscript", "lever", "fullscript", "healthcare"),
    ("Included Health", "lever", "includedhealth", "healthcare"),
    ("Iterative Health", "greenhouse", "iterativehealth", "pharma"),
    ("Komodo Health", "greenhouse", "komodohealth", "pharma"),
    ("Maven Clinic", "greenhouse", "mavenclinic", "healthcare"),
    ("Natera", "greenhouse", "natera", "healthcare"),
    ("NeueHealth", "greenhouse", "neuehealth", "healthcare"),
    ("Omada Health", "greenhouse", "omadahealth", "healthcare"),
    ("Oscar Health", "greenhouse", "oscar", "healthcare"),
    ("Parachute Health", "greenhouse", "parachutehealth", "healthcare"),
    ("Veeva", "lever", "veeva", "pharma"),
    ("Zocdoc", "greenhouse", "zocdoc", "healthcare"),
    ("Airbnb", "greenhouse", "airbnb", "technology"),
    ("Assured", "ashby", "assured", "technology"),
    ("Cresta", "greenhouse", "cresta", "technology"),
    ("Experian", "smartrecruiters", "Experian", "technology"),
    ("GitLab", "greenhouse", "gitlab", "technology"),
    ("Glean", "greenhouse", "gleanwork", "technology"),
    ("Instacart", "greenhouse", "instacart", "technology"),
    ("Lattice", "greenhouse", "lattice", "technology"),
    ("Samsara", "greenhouse", "samsara", "technology"),
    ("ServiceTrade", "greenhouse", "servicetrade", "technology"),
    ("Tribe AI", "ashby", "tribe-ai", "technology"),
    ("Upstart", "greenhouse", "upstart", "technology"),
    ("Vanta", "ashby", "vanta", "technology"),
]

# A job is skipped if its TITLE contains any of these
SKIP_TITLES = [
    r"(medical|clinical|managing|executive|art|creative) director", r"\bdirector,? (of )?(engineering|design)\b", r"\bvp\b", r"vice president", r"\bhead of\b", r"\bchief\b", r"\bintern(ship)?\b",
    r"\bjunior\b", r"\bjr\b", r"entry[- ]level", r"\bassociate product (manager|owner)\b", r"product (design|pricing|support|security|counsel)", r"\bassistant\b", r"\bco-?op\b",
    r"product marketing", r"\bbrand\b", r"\bsales\b", r"engineer(?!ing)", r"developer", r"scientist",
    r"\bmarketing manager\b", r"\bmerchandis", r"\(contract\)|\bcontract (role|position|to hire)\b", r"\bpart[- ]time\b", r"\bphysician\b", r"\bnurse\b",
]

# ========================== END OF SETTINGS ======================================

HERE = os.path.dirname(os.path.abspath(__file__))
JOBS_FILE = os.path.join(HERE, "jobs.json")
SEARCHES_FILE = os.path.join(HERE, "searches.txt")

# Used to label jobs that come from the job board. Matched on the whole company name.
FORTUNE_NAMES = {re.sub(r"[^a-z0-9]", "", n.lower()) for n in (
    "UnitedHealth Group|UnitedHealthcare|Optum|CVS Health|Aetna|Cigna|The Cigna Group|Evernorth|Elevance Health|Carelon|"
    "Centene|Humana|Molina Healthcare|GuideWell|Florida Blue|Oscar Health|Oscar|McKesson|Cencora|Cardinal Health|Labcorp|"
    "Quest Diagnostics|HCA Healthcare|Tenet Healthcare|Community Health Systems|Universal Health Services|DaVita|"
    "Encompass Health|Henry Schein|Owens & Minor|Pfizer|Johnson & Johnson|Merck|AbbVie|Eli Lilly|Eli Lilly and Company|Lilly|"
    "Bristol Myers Squibb|Bristol-Myers Squibb|Amgen|Gilead Sciences|Gilead|Regeneron|Biogen|Vertex Pharmaceuticals|Vertex|Viatris|Zoetis|"
    "IQVIA|Thermo Fisher Scientific|Danaher|Abbott|Becton Dickinson|BD|Stryker|Boston Scientific|Baxter|Baxter International|"
    "Intuitive|Intuitive Surgical|GE HealthCare|Walgreens|Kroger|Walmart|Target|Costco|Amazon|Apple|Microsoft|Alphabet|Google|"
    "Meta|NVIDIA|Oracle|IBM|Cisco|Intel|Salesforce|Adobe|Intuit|ServiceNow|Workday|PayPal|Block|Uber|Airbnb|Netflix|Dell|"
    "Dell Technologies|HP|Hewlett Packard Enterprise|Broadcom|Qualcomm|AMD|Cognizant|DXC Technology|Leidos|SAIC|CACI|"
    "Booz Allen Hamilton|Fiserv|FIS|Mastercard|Visa|American Express|Capital One|JPMorgan Chase|JPMorganChase|Bank of America|"
    "Citigroup|Citi|Wells Fargo|U.S. Bank|Truist|PNC|Goldman Sachs|Morgan Stanley|Charles Schwab|Fidelity National Financial|"
    "State Farm|Progressive|Allstate|Liberty Mutual|Travelers|USAA|Nationwide|The Hartford|MetLife|Prudential|"
    "Prudential Financial|New York Life|MassMutual|Northwestern Mutual|Guardian Life|Lincoln Financial|Unum|Aflac|Principal Financial Group|"
    "Disney|The Walt Disney Company|Comcast|NBCUniversal|Verizon|AT&T|T-Mobile|Charter Communications|Lowe's|The Home Depot|"
    "Home Depot|Best Buy|Nike|Starbucks|McDonald's|PepsiCo|Procter & Gamble|General Motors|Ford|Tesla|Boeing|Lockheed Martin|"
    "RTX|Honeywell|Caterpillar|John Deere|3M|UPS|FedEx|Marriott International|Hilton|Delta Air Lines|United Airlines|"
    "American Airlines|ADP|Automatic Data Processing|Equinix|Wayfair|eBay|Chewy|Expedia Group|Booking Holdings|Lennar|CDW|GE Vernova|CenturyLink|Lumen|Lumen Technologies|General Dynamics|"
    "General Dynamics Information Technology|Cencora").split("|")}


def is_fortune(company):
    company = re.sub(r" - internal$", "", company.strip(), flags=re.I)
    name = re.sub(r",? (inc|llc|corporation|corp|co)\.?$", "", company.strip(), flags=re.I)
    return re.sub(r"[^a-z0-9]", "", name.lower()) in FORTUNE_NAMES


STATES = (
    "Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|"
    "Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|"
    "Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|"
    "New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|"
    "Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|"
    "Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming")


# ------------------------------ reading web pages --------------------------------

class SourceError(Exception):
    pass


class OutOfTime(SourceError):
    pass


def make_ssl_context():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


SSL_CONTEXT = make_ssl_context()


# Seconds between requests, kept apart for each service. They grow if a site says to slow down.
PACES = {"workday": {"gap": 1.5, "last": 0.0}, "feeds": {"gap": 0.7, "last": 0.0}, "himalayas": {"gap": 1.5, "last": 0.0}}
STARTED = time.time()
TIME_LIMIT = 42 * 60               # stop before GitHub's one hour limit so the results are saved


def take_turn(url):
    """Wait until it is polite to ask this service again."""
    host = urllib.parse.urlsplit(url).netloc
    pace = PACES["workday" if "myworkdayjobs" in host else "himalayas" if "himalayas" in host else "feeds"]
    if time.time() - STARTED > TIME_LIMIT:
        raise OutOfTime("the search ran out of time")
    wait = pace["last"] + pace["gap"] - time.time()
    if wait > 0:
        time.sleep(wait)
    pace["last"] = time.time()
    return pace


def get_json(url, body=None, tries=4):
    headers = {"Accept": "application/json", "User-Agent": "ProductJobFinder/1.0 (personal job search)"}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    problem = "unknown problem"
    for attempt in range(tries):
        wait = 3 * (attempt + 1)
        pace = take_turn(url)
        try:
            request = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(request, timeout=30, context=SSL_CONTEXT) as reply:
                return json.loads(reply.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            problem = "the site answered with error %s" % error.code
            if error.code == 429:
                pace["gap"] = min(pace["gap"] * 1.5, 6)
                try:
                    wait = min(max(int(error.headers.get("Retry-After") or 0), 30 * (attempt + 1)), 180)
                except ValueError:
                    wait = 30 * (attempt + 1)
                problem = "the site asked the search to slow down"
            elif error.code < 500:
                break
        except (urllib.error.URLError, OSError) as error:
            problem = str(getattr(error, "reason", error))
            if "CERTIFICATE_VERIFY_FAILED" in problem:
                problem = ("Python is missing its security certificates. On a Mac, open "
                           "Applications > Python and double-click 'Install Certificates.command'")
                break
        except ValueError:
            problem = "the site sent something that is not job data"
            break
        if attempt < tries - 1:
            time.sleep(wait)
    raise SourceError(problem)


def plain_text(markup):
    text = html.unescape(html.unescape(markup or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# ------------------------------- deciding on jobs --------------------------------

def extra_searches():
    """Your own searches, one per line in searches.txt."""
    try:
        with open(SEARCHES_FILE, encoding="utf-8-sig") as saved:
            lines = [re.sub(r"\s+", " ", line).strip().lower() for line in saved]
    except OSError:
        return []
    return [line for line in lines if line and not line.startswith("#")][:15]


EXTRA = extra_searches()


SENIOR = r"\b(manager|mgr|lead|leader|principal|partner|consultant|advisor|strategist|director|sr|senior|staff)\b"


def title_fits(title):
    t = title.lower()
    if not re.search(r"project|program|construction", t):
        t = re.sub(r"\bpm\b", "product manager", t)
    if any(re.search(pattern, t) for pattern in SKIP_TITLES):
        return False
    if any(all(word in t for word in line.split()) for line in EXTRA):
        return True
    if re.search(r"\bproduct (manager|owner|lead)\b|\bproduct management\b|\bmanager,? (\w+ ){0,3}products?\b|"
                 r"\bproduct (solutions|innovation|strategy|performance|operations|development)\b.*\b(manager|lead|director|principal)\b|"
                 r"\b(manager|lead|director|principal)\b.*\bproduct (solutions|innovation|strategy|performance|operations|ai)\b|"
                 r"\bdirector,? (of )?([\w&]+,? ){0,3}products?\b(?! (engineer|development|manufact|quality|supply|safety))|"
                 r"\bai product\b|\bdigital product\b|"
                 r"forward[- ]deployed (ai |business |senior )*(product|strateg|lead|manager|consultant)", t):
        return True
    if re.search(r"\bai (strateg(y|ist)|enablement|transformation|adoption|innovation)\b|"
                 r"business (process )?transformation|digital transformation|strategic initiatives|technology enablement|"
                 r"business applications|(ai|digital|product) (engagement|delivery)", t):
        return bool(re.search(SENIOR, t))
    return bool(re.search(r"business (systems )?(analysis|analyst|analysts|analytics & analysis)\b", t)
                and re.search(r"\b(manager|mgr|lead|leader|principal|practice|director)\b", t))


PHARMA_WORDS = ["pharmaceutical", "biotech", "biopharma", "life sciences", "clinical trial", "clinical development", "gxp",
                "drug development", "drug discovery", "medical affairs", "regulatory submission", "fda", "clinical research"]
CARE_WORDS = ["medicare", "medicaid", "health plan", "payer", "healthcare", "health care", "patient", "clinician", "ehr", "epic",
              "hipaa", "hospital", "health system", "care management", "prior authorization", "provider network", "telehealth",
              "population health", "value-based care", "member experience", "electronic health record"]
TECH_WORDS = ["saas", "software", "platform", "cloud", "api", "developer", "machine learning", "artificial intelligence",
              "llm", "generative ai", "data platform", "cybersecurity", "b2b"]


def count_words(words, text):
    return sum(1 for w in words if re.search(r"\b%s" % re.escape(w), text))


def find_sector(company, title, text):
    """Return pharma, healthcare, technology or other."""
    name = (company + " " + title).lower()
    low = re.sub(r"health ?care (benefits|coverage|plan|insurance)|(benefits|perks)[^.]{0,200}", " ", text.lower())
    pharma, care = count_words(PHARMA_WORDS, low), count_words(CARE_WORDS, low)
    if re.search(r"pharma|therapeutics|biotech|biosciences|life sciences|clinical research|oncology", name) or pharma >= 3 and pharma >= care:
        return "pharma"
    if re.search(r"health|medic|hospital|clinic|patient|dental|blue ?cross|payer|natera", name) or care >= 4:
        return "healthcare"
    return "technology" if count_words(TECH_WORDS, low) >= 3 else "other"


def is_digital(title, text):
    """Leaves out product managers of physical goods, brands and equipment."""
    if re.search(r"\b(ai|digital|software|data|platform|technical|forward|business)\b", title, re.I):
        return True
    words = ["software", "digital", "agile", "user stor", "backlog", "saas", "engineering team", "ux", "api",
             "machine learning", "platform", "scrum", "product roadmap", "prd", "ai-", "ai "]
    return count_words(words, text.lower()) >= 3


def which_resume(title, sector):
    t = title.lower()
    if re.search(r"forward[- ]deployed|client partner|implementation|strategist|engagement|delivery", t):
        return "Forward Deployed PM / Client Partner"
    if re.search(r"business (process )?transformation|business (systems )?analy|strategic initiatives|enablement|business applications", t):
        return "BA Leader"
    return {"pharma": "PHLS (pharma)", "healthcare": "HCR (healthcare payer)"}.get(sector, "AI Digital PM")


def find_pay(text):
    """Return (low, high) yearly pay from the ad's text, or None."""
    money = r"\$\s?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s?(k\b)?"
    unit = r"(?:\s?(?:/|per|an)?\s?(?:hour|hr|year|yr|annum|annually|hourly|usd))*"
    ranges = []
    for match in re.finditer(money + unit + r"\s?(?:-|–|—|to|and)\s?(?:usd\s?)?" + money, text, re.I):
        pair = []
        thousands = match.group(2) or match.group(4)
        for number in (match.group(1), match.group(3)):
            value = float(number.replace(",", ""))
            pair.append(value * 1000 if thousands and value < 1000 else value)
        low, high = min(pair), max(pair)
        if 20 <= low and high <= 300:
            ranges.append((low * 2080, high * 2080))
        elif low >= 40000 and high <= 900000 and high <= low * 4:
            ranges.append((low, high))
    if ranges:
        return min(r[0] for r in ranges), max(r[1] for r in ranges)
    return None


def board_pay(job):
    low, high = job.get("minSalary"), job.get("maxSalary")
    if not (low or high) or (job.get("currency") or "USD") != "USD":
        return None
    low, high = float(low or high), float(high or low)
    period = (job.get("salaryPeriod") or "annual").lower()
    times = {"hourly": 2080, "daily": 260, "weekly": 52, "biweekly": 26, "monthly": 12}.get(period, 1)
    return low * times, high * times


REMOTE_PLACE = re.compile(r"\bremote\b|work (at|from) home|\bvirtual\b|telecommut|telework", re.I)
REMOTE_TEXT = re.compile(
    r"\b(100%|fully|full[- ]time) remote\b|work virtually full[- ]time|"
    r"\b(is|as) (a |an )?(\w+[- ]){0,2}(remote|work[- ](at|from)[- ]home)\b|"
    r"\bremote (position|role|opportunity|job)\b|\bremote[- ]eligible\b|may be performed remotely|"
    r"\b(position|role|job) (is|will be) (\w+ )?remote\b", re.I)
OFFICE_TEXT = re.compile(
    r"requires associates to be in[- ]office|this (is a|role is|position is)( a)? hybrid|"
    r"\bnot (a )?remote\b|remote (work )?is not|work location assignment:? ?(hybrid|on)", re.I)
HYBRID_DAYS = re.compile(
    r"\b(hybrid|onsite|on-site|in[- ]office)[^.]{0,60}\b(\d|two|three|four|five)\b[^.]{0,15} days", re.I)


def remote_status(places, remote_type, title, text):
    """Return 'yes', 'maybe' (hybrid near an office) or 'no'."""
    kind = remote_type or ""
    if kind:
        has_remote = REMOTE_PLACE.search(kind)
        if re.search("hybrid", kind, re.I):
            return "maybe" if has_remote else "no"
        if has_remote:
            return "yes"
        return "no"
    if OFFICE_TEXT.search(text):
        return "no"
    if REMOTE_PLACE.search(places + " " + title) or REMOTE_TEXT.search(text):
        return "maybe" if HYBRID_DAYS.search(text) else "yes"
    return "no"


CODES = ("AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|"
         "NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY")


CODE_OF = dict(zip(STATES.split("|"), (
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY "
    "NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()))


def states_in(text):
    """Two-letter codes of the states named in some text."""
    # Longest names first, so "West Virginia" is not also read as "Virginia"
    names = re.findall(r"\b(%s)\b" % "|".join(sorted(CODE_OF, key=len, reverse=True)), text)
    return sorted({CODE_OF[n] for n in names})


def state_rules(places, text):
    """Return (states ruled out, only states allowed, states listed) for the website to use."""
    out, only, listed = set(), [], set()
    for found in re.finditer(r"\b(?:excluding|except(?: for)?|not (?:available|eligible|open) (?:in|to)(?: residents of)?) "
                             r"((?:%s)[^.]{0,160})" % STATES, text):
        out.update(states_in(found.group(1)))
    found = re.search(r"\b(?:must (?:\w+ )?|open to candidates who )(?:reside|live) (?:in|within)([^.]{0,200})", text, re.I)
    if found and not re.search(r"\b(or|unless|prefer\w*) [^.]*remote", found.group(1), re.I):
        only = states_in(found.group(1))
    commute = re.search(r"candidates not within a (?:reasonable )?commuting distance", text, re.I)
    for place in places:
        here = set(states_in(place)) | set(re.findall(r"\b(%s)\b" % CODES, place))
        if not here:
            listed = set()  # a nationwide listing
            break
        listed |= here
    if commute and listed and not only:
        only = sorted(listed)  # this employer only considers people near the offices it lists
    return sorted(out), only, sorted(listed)


def things_to_check(text):
    """Requirements worth checking before applying."""
    found = []
    # Ignore anything that is only "preferred"
    parts = re.split(r"preferred (?:qualifications|skills|education|experience|requirements)|nice to have", text, 1, re.I)
    if len(parts[0]) > 400:
        text = parts[0]
    if re.search(r"(degree|background) in (computer science|engineering|software)[^.]{0,40}required|"
                 r"(hands-on|strong|proficient)[^.]{0,30}(coding|programming|python|java\b)|former (software )?engineer", text, re.I):
        found.append("Ad asks for a coding or engineering background")
    if re.search(r"\b(MD|PharmD|RN|active nursing license)\b[^.]{0,20}required", text):
        found.append("Ad asks for a clinical degree or license")
    years = [int(y) for y in re.findall(r"\b(\d{1,2})\s?(?:\+|or more|plus)?\s*(?:-\s?\d+\s*)?years?[^.;]{0,60}?product", text, re.I)]
    if years and 11 <= max(years) <= 20:
        found.append("Ad mentions %d+ years of product experience" % max(years))
    return found


def strong_match(title, sector, checks):
    t = title.lower()
    if checks:
        return False
    if re.search(r"\b(ai|digital)\b|forward[- ]deployed", t):
        return True
    return sector in ("pharma", "healthcare") and bool(
        re.search(r"\b(sr|senior|lead|principal|staff|group|director|manager, product)\b|business (process )?transformation|business (systems )?analy", t))


def build_notes(text, pay, remote):
    notes = []
    if re.search(r"candidates not within a (?:reasonable )?commuting distance", text, re.I):
        notes.append("You must live within commuting distance of a listed office")
    if re.search(r"in-?\s?person training", text, re.I):
        notes.append("Some in-person training")
    if remote == "maybe":
        notes.append("Ad mentions office days for some people. Check that fully remote is allowed")
    if pay and pay[1] < TARGET_SALARY:
        notes.append("Pay tops out below ${:,}".format(TARGET_SALARY))
    elif pay and pay[0] < TARGET_SALARY:
        notes.append("Pay range starts below ${:,}".format(TARGET_SALARY))
    if re.search(r"\btravel\b[^.]{0,40}\b([2-9]\d|100) ?%|\b([2-9]\d|100) ?%[^.]{0,30}\btravel", text, re.I):
        notes.append("Ad mentions 20% or more travel")
    found = re.search(r"((?:must|should) (?:\w+ )?(?:reside|live)[^.]{0,140})", text, re.I)
    if found and re.search(STATES, found.group(1)):
        notes.append("Location rule: " + found.group(1).strip())
    found = re.search(r"\bexcluding ((?:%s)[^.]{0,100})" % STATES, text)
    if found:
        notes.append("Not open in " + found.group(1).strip())
    return notes


def judge(job, text, pay, remote):
    """Fill in and return the job if it passes every rule, otherwise None."""
    if remote == "no" or not is_digital(job["title"], text):
        return None
    if job["posted"] < (date.today() - timedelta(days=DAYS_BACK)).isoformat():
        return None
    if pay is None and not KEEP_UNLISTED_PAY:
        return None
    # Ranges that start too low but reach the target are kept aside. The page hides them unless asked.
    job["wide"] = bool(pay and pay[0] < LOWEST_SALARY)
    if job["wide"] and pay[1] < TARGET_SALARY:
        return None
    job["sector"] = job.get("sector") or find_sector(job["company"], job["title"], text)
    job["pay_low"], job["pay_high"] = (round(pay[0]), round(pay[1])) if pay else (None, None)
    checks = things_to_check(text)
    job["notes"] = checks + build_notes(text, pay, remote)
    job["resume"] = which_resume(job["title"], job["sector"])
    job["out"], job["only"], job["listed"] = state_rules(job.pop("places", []), text)
    job["match"] = strong_match(job["title"], job["sector"], checks)
    return job


# ------------------------------------ sources ------------------------------------

def days_ago(posted_on):
    """Turn 'Posted 3 Days Ago' into 3. 'Posted 30+ Days Ago' becomes 31."""
    low = (posted_on or "").lower()
    if "today" in low:
        return 0
    if "yesterday" in low:
        return 1
    found = re.search(r"(\d+)(\+?)", low)
    if found:
        return int(found.group(1)) + (1 if found.group(2) else 0)
    return None


def last_day(end):
    """Workday takes an ad down just before its end date, so the day before is the last one."""
    try:
        return (date.fromisoformat((end or "")[:10]) - timedelta(days=1)).isoformat()
    except ValueError:
        return ""


# Ads already read on an earlier run, so each one is only opened once
KNOWN = {"jobs": {}, "no": {}}


def ad_id(*parts):
    return hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:10]


def rules_id():
    """Changes whenever this file or searches.txt does, so every ad is read again under the new rules."""
    with open(os.path.abspath(__file__), "rb") as this_file:
        return hashlib.sha1(this_file.read() + "|".join(EXTRA).encode("utf-8")).hexdigest()[:10]


def search_company(name, host, site, sector, fortune):
    base = "https://%s/wday/cxs/%s/%s" % (host, host.split(".")[0], site)
    checked, problems, searches = set(), [], COMPANY_SEARCHES + EXTRA
    for words in searches:
        for offset in range(0, 80, 20):
            try:
                reply = get_json(base + "/jobs", {
                    "appliedFacets": {}, "limit": 20, "offset": offset, "searchText": words})
            except OutOfTime:
                raise
            except SourceError as error:
                problems.append(str(error))
                break
            postings = reply.get("jobPostings") or []
            for posting in postings:
                path, title = posting.get("externalPath"), posting.get("title") or ""
                if not path or path in checked:
                    continue
                checked.add(path)
                age = days_ago(posting.get("postedOn"))
                if (age is not None and age > DAYS_BACK) or not title_fits(title):
                    continue
                ad = ad_id(host, path)
                if ad in KNOWN["no"]:
                    continue
                if ad in KNOWN["jobs"]:
                    yield dict(KNOWN["jobs"][ad])
                    continue
                try:
                    info = get_json(base + path).get("jobPostingInfo") or {}
                except OutOfTime:
                    raise
                except SourceError as error:
                    problems.append(str(error))
                    continue
                KNOWN["no"][ad] = date.today().isoformat()  # taken back below if the job passes
                country = (info.get("country") or {}).get("descriptor") or "United States"
                if "United States" not in country or info.get("canApply") is False:
                    continue
                places = [p for p in [info.get("location")] + (info.get("additionalLocations") or []) if p]
                text = plain_text(info.get("jobDescription"))
                posted = info.get("startDate") or (date.today() - timedelta(days=age or 0)).isoformat()
                shown = "; ".join(places[:4]) + (" and %d more" % (len(places) - 4) if len(places) > 4 else "")
                link = info.get("externalUrl") or "https://%s/%s%s" % (host, site, path)
                job = {"title": title, "company": name, "place": shown, "posted": posted[:10],
                       "link": link, "source": name, "via": "Company careers site", "fortune": fortune, "sector": sector,
                       "req": info.get("jobReqId") or "", "places": places,
                       "closes": last_day(info.get("endDate")), "ad": ad}
                remote = remote_status(" ".join(places), info.get("remoteType"), title, text)
                job = judge(job, text, find_pay(text), remote)
                if job:
                    del KNOWN["no"][ad]
                    yield job
            # Results come best match first, so a page with nothing suitable means the rest will not fit
            if len(postings) < 20 or not any(title_fits(p.get("title") or "") for p in postings):
                break
        if len(problems) >= 3:
            break
    if problems:
        raise SourceError(problems[-1])


ABROAD = re.compile(
    r"\b(canada|toronto|vancouver|montreal|ottawa|united kingdom|uk|england|london|ireland|dublin|germany|berlin|munich|"
    r"france|paris|spain|madrid|barcelona|portugal|lisbon|netherlands|amsterdam|italy|poland|warsaw|krakow|romania|hungary|"
    r"budapest|czech\w*|prague|switzerland|sweden|denmark|israel|tel aviv|india|bengaluru|bangalore|mumbai|pune|hyderabad|delhi|"
    r"china|beijing|shanghai|japan|tokyo|korea|seoul|singapore|philippines|manila|australia|sydney|melbourne|new zealand|brazil|"
    r"mexico(?<!new mexico)|colombia|argentina|costa rica|latam|emea|apac|europe|serbia|ukraine|turkey|dubai|uae|taiwan|malaysia|"
    r"vietnam|thailand|indonesia|south africa|kenya|nigeria|egypt)\b", re.I)


def in_us(place):
    if re.search(r"\b(US|USA|U\.S\.|United States|North America)(?!\w)|\b(%s)\b|, (?!CA\b)(%s)\b" % (STATES, CODES), place):
        return True
    return not ABROAD.search(place)


def read_greenhouse(token):
    reply = get_json("https://boards-api.greenhouse.io/v1/boards/%s/jobs?content=true" % token)
    for item in reply["jobs"]:
        yield {"id": item["id"], "title": item.get("title"), "link": item.get("absolute_url"),
               "posted": item.get("first_published") or item.get("updated_at"),
               "places": [(item.get("location") or {}).get("name")] + [o.get("location") or o.get("name") for o in item.get("offices") or []
                          if REMOTE_PLACE.search(o.get("name") or "")],
               "text": item.get("content")}


def read_ashby(token):
    reply = get_json("https://api.ashbyhq.com/posting-api/job-board/%s?includeCompensation=true" % token)
    for item in reply["jobs"]:
        if item.get("isListed") is False:
            continue
        pay = None
        for part in (item.get("compensation") or {}).get("summaryComponents") or []:
            if (part.get("compensationType"), part.get("interval"), part.get("currencyCode")) == ("Salary", "1 YEAR", "USD"):
                low, high = part.get("minValue"), part.get("maxValue")
                pay = (low or high, high or low) if low or high else None
        kind = item.get("workplaceType") or ""
        yield {"id": item["id"], "title": item.get("title"), "link": item.get("jobUrl"), "posted": item.get("publishedAt"),
               "places": [item.get("location")] + [p.get("location") for p in item.get("secondaryLocations") or []],
               "kind": kind, "text": item.get("descriptionHtml") or item.get("descriptionPlain"), "pay": pay}


def read_lever(token):
    for item in get_json("https://api.lever.co/v0/postings/%s?mode=json" % token):
        if item.get("country") not in (None, "", "US"):
            continue
        groups, kind, salary = item.get("categories") or {}, item.get("workplaceType") or "", item.get("salaryRange") or {}
        pay = None
        if salary.get("currency") == "USD" and (salary.get("min") or 0) >= 40000 and salary.get("max"):
            pay = (salary["min"], salary["max"])
        text = " ".join([item.get("description") or ""] + ["%s %s" % (part.get("text"), part.get("content")) for part in item.get("lists") or []]
                        + [item.get("additional") or ""])
        yield {"id": item["id"], "title": item.get("text"), "link": item.get("hostedUrl"),
               "posted": datetime.fromtimestamp((item.get("createdAt") or 0) / 1000).date().isoformat(),
               "places": groups.get("allLocations") or [groups.get("location")],
               "kind": "" if kind == "unspecified" else kind, "text": text, "pay": pay}


def read_smartrecruiters(token):
    base = "https://api.smartrecruiters.com/v1/companies/%s/postings" % token
    seen = set()
    for words in ("product", "business", "AI"):
        for offset in range(0, 300, 100):
            page = get_json("%s?country=us&limit=100&offset=%d&q=%s" % (base, offset, words))["content"]
            for item in page:
                if item["id"] in seen or not title_fits(item.get("name") or ""):
                    continue
                seen.add(item["id"])
                place = item.get("location") or {}
                if not place.get("remote"):
                    continue
                info = get_json("%s/%s" % (base, item["id"]))
                parts = ((info.get("jobAd") or {}).get("sections") or {}).values()
                yield {"id": item["id"], "title": item.get("name"), "kind": "Remote",
                       "link": info.get("postingUrl") or "https://jobs.smartrecruiters.com/%s/%s" % (token, item["id"]),
                       "posted": item.get("releasedDate"), "places": ["Remote, United States"],
                       "text": " ".join(p.get("text") or "" for p in parts if isinstance(p, dict))}
            if len(page) < 100:
                break


READERS = {"greenhouse": read_greenhouse, "ashby": read_ashby, "lever": read_lever, "smartrecruiters": read_smartrecruiters}


def search_feed(name, service, token, sector):
    oldest, listed = (date.today() - timedelta(days=DAYS_BACK)).isoformat(), set()
    for item in READERS[service](token):
        title = re.sub(r"\s+", " ", html.unescape(item["title"] or "")).strip()
        posted = (item["posted"] or "")[:10]
        if posted < oldest or not title_fits(title) or not item["link"]:
            continue
        places = [p for p in dict.fromkeys(item["places"]) if p]
        near = [p for p in places if in_us(p)]
        if places and not near:
            continue
        text = plain_text(item["text"])
        same = (title.lower(), text[:600])
        remote = remote_status(" ".join(near), item.get("kind"), title, text)
        if remote == "yes" and HYBRID_DAYS.search(text):
            remote = "maybe"
        if remote == "no" or same in listed:   # one opening is often repeated for each city
            continue
        listed.add(same)
        job = {"title": title, "company": name, "place": "; ".join(near[:4]) or "Remote", "posted": posted, "link": item["link"],
               "source": name, "via": "Company careers site", "fortune": is_fortune(name), "sector": sector,
               "req": str(item["id"]), "places": near}
        job = judge(job, text, item.get("pay") or find_pay(text), remote)
        if job:
            yield job


def search_molina():
    api = "https://hckd.fa.us2.oraclecloud.com/hcmRestApi/resources/latest/"
    checked, missed = set(), []
    oldest = (date.today() - timedelta(days=DAYS_BACK)).isoformat()
    for words in COMPANY_SEARCHES + EXTRA:
        for offset in range(0, 100, 25):
            reply = get_json(
                api + "recruitingCEJobRequisitions?onlyData=true&expand=requisitionList.secondaryLocations"
                "&finder=findReqs;siteNumber=CX_1,limit=25,offset=%d,keyword=%s,sortBy=POSTING_DATES_DESC"
                % (offset, urllib.parse.quote(words)))
            postings = ((reply.get("items") or [{}])[0]).get("requisitionList") or []
            for posting in postings:
                number, title = str(posting.get("Id") or ""), posting.get("Title") or ""
                posted = (posting.get("PostedDate") or "")[:10]
                if not number or number in checked:
                    continue
                checked.add(number)
                if posted < oldest or not title_fits(title) or posting.get("PrimaryLocationCountry") not in (None, "US"):
                    continue
                try:
                    items = get_json(api + "recruitingCEJobRequisitionDetails?expand=all&onlyData=true"
                                     "&finder=ById;Id=%%22%s%%22,siteNumber=CX_1" % number).get("items") or []
                except SourceError as error:
                    missed.append(str(error))
                    continue
                if not items:
                    continue
                info = items[0]
                text = plain_text(" ".join(info.get(k) or "" for k in (
                    "ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr")))
                salary = " ".join(f.get("Value") or "" for f in info.get("requisitionFlexFields") or []
                                  if "salary" in (f.get("Prompt") or "").lower())
                try:
                    closes = datetime.fromisoformat(info.get("ExternalPostedEndDate") or "").astimezone().date().isoformat()
                except ValueError:
                    closes = ""
                place = info.get("PrimaryLocation") or "United States"
                job = {"title": title, "company": "Molina Healthcare", "place": place, "posted": posted,
                       "link": "https://hckd.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/job/" + number,
                       "source": "Molina Healthcare", "via": "Company careers site", "fortune": True, "req": number,
                       "sector": "healthcare",
                       "closes": closes}
                # Molina lists its remote jobs as "United States" with no city or state
                remote = "yes" if place == "United States" else remote_status(place, "", title, text)
                job = judge(job, text, find_pay(salary) or find_pay(text), remote)
                if job:
                    yield job
            if len(postings) < 25 or (postings and (postings[-1].get("PostedDate") or "") < oldest):
                break
    if missed:
        raise SourceError(missed[-1])


def search_board():
    seen = set()
    oldest = (date.today() - timedelta(days=DAYS_BACK)).isoformat()
    searches = [{"q": words} for words in BOARD_SEARCHES + EXTRA]
    problems = []
    for search in searches:
        for page in range(1, 6):
            query = dict(search, country="US", sort="recent", page=page)
            try:
                reply = get_json("https://himalayas.app/jobs/api/search?" + urllib.parse.urlencode(query))
            except SourceError as error:
                problems.append(str(error))
                break
            found = reply.get("jobs") or []
            newest_on_page = ""
            for item in found:
                posted = datetime.fromtimestamp(item.get("pubDate") or 0).date().isoformat()
                newest_on_page = max(newest_on_page, posted)
                title, link = html.unescape(item.get("title") or ""), item.get("applicationLink") or item.get("guid")
                key = item.get("guid") or link
                if not link or key in seen:
                    continue
                seen.add(key)
                if posted < oldest or not title_fits(title):
                    continue
                if (item.get("expiryDate") or 9e12) < time.time():
                    continue
                text = plain_text(item.get("description"))
                company = html.unescape(item.get("companyName") or "Unknown company")
                # This board lists only remote jobs, but some ads still describe office days
                remote = "no" if OFFICE_TEXT.search(text) else "maybe" if HYBRID_DAYS.search(text) else "yes"
                job = {"title": title, "company": company,
                       "place": "Remote: " + ", ".join(item.get("locationRestrictions") or ["United States"]),
                       "posted": posted, "link": link, "source": "Himalayas", "via": "Himalayas",
                       "fortune": is_fortune(company)}
                job = judge(job, text, board_pay(item) or find_pay(text), remote)
                if job:
                    yield job
            if not found or newest_on_page < oldest:
                break
    if problems:
        raise SourceError("%d of %d searches failed (%s)" % (len(problems), len(searches), problems[0]))



def company_id(name):
    """Bring different spellings of one company together."""
    low = name.lower()
    for pattern, common in (
            (r"united ?health|\buhg\b|optum", "unitedhealth"), (r"\bcvs\b|aetna", "cvs"),
            (r"\bfl blue|florida blue|guidewell", "floridablue"), (r"\babb?ott?\b", "abbott"),
            (r"cigna|evernorth", "cigna"), (r"elevance|anthem|carelon", "elevance"),
            (r"\bhca\b", "hca"), (r"\bsana\b", "sana"), (r"met ?life", "metlife")):
        if re.search(pattern, low):
            return common
    low = re.sub(r"\b(the|inc|llc|corp\w*|company|group|health|healthcare|solutions)\b", " ", low)
    return re.sub(r"[^a-z0-9]", "", low) or re.sub(r"[^a-z0-9]", "", name.lower())


def job_key(job):
    """Company sites give a job ID, so two openings with one title stay separate."""
    key = company_id(job["company"]) + "|" + re.sub(r"[^a-z0-9]", "", job["title"].lower())
    return key + "|" + job["req"] if job.get("req") else key


def load_saved():
    try:
        with open(JOBS_FILE, encoding="utf-8") as saved:
            data = json.load(saved)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


# -------------------------------------- run --------------------------------------

def main():
    saved = load_saved()
    before, checks = saved.get("jobs") or {}, saved.get("sources") or {}
    cutoff = (date.today() - timedelta(days=DAYS_BACK)).isoformat()
    clock = datetime.now(timezone.utc)
    now = clock.isoformat(timespec="seconds")
    began = saved.get("began") or min([j["found"] for j in before.values()] + [now])
    # Earlier jobs stay listed until their source has been checked again.
    jobs = {k: j for k, j in before.items() if j["posted"] >= cutoff}
    rules = rules_id()
    if saved.get("rules") == rules:
        KNOWN["no"] = {ad: day for ad, day in (saved.get("skipped") or {}).items() if day >= cutoff}
        KNOWN["jobs"] = {j["ad"]: j for j in jobs.values() if j.get("ad")}
    found_now, worked = set(), 0

    # The quick sources run every time. The slower company sites take turns, longest wait first.
    sources = [("Himalayas", search_board), ("Molina Healthcare", search_molina)]
    sources += [(c[0], lambda c=c: search_feed(*c)) for c in FEEDS]
    slow = [(c[0], lambda c=c: search_company(*c)) for c in COMPANIES]
    sources += sorted(slow, key=lambda source: (checks.get(source[0]) or {}).get("tried") or "")
    waiting = [(name, search, True) for name, search in sources]
    while waiting:
        name, search, again = waiting.pop(0)
        print("Checking %s..." % name, flush=True)
        note = checks.setdefault(name, {})
        finished = False
        try:
            for job in search():
                key = job_key(job)
                if key in found_now:
                    continue
                # The board often repeats a job from a company's own site. Keep the company's copy.
                if job.get("req"):
                    twin = key.rsplit("|", 1)[0]
                    if jobs.pop(twin, None):
                        found_now.discard(twin)
                elif any(k.startswith(key + "|") for k in jobs):
                    continue
                found_now.add(key)
                job["found"] = before.get(key, {}).get("found") or now
                jobs[key] = job
                print("   %s | %s\n      %s" % (job["title"], job["company"], job["link"]), flush=True)
            finished = True
            worked += 1
            note.update(ok=now, tried=now, why="")
        except OutOfTime:
            print("   Out of time. This one and the rest go first on the next run.", flush=True)
            break
        except SourceError as error:
            if again:
                waiting.append((name, search, False))
                print("   Will try again at the end: %s" % error, flush=True)
            else:
                print("   Not fully checked: %s" % error, flush=True)
            note.update(tried=now, why=str(error))
        except (KeyError, TypeError, AttributeError, ValueError) as error:
            note.update(tried=now, why="its job data has changed")
            print("   Skipped: this site's data has changed (%r)" % error, flush=True)
        if finished:  # drop jobs this source no longer lists
            jobs = {k: j for k, j in jobs.items() if j["source"] != name or k in found_now}

    names = [name for name, _ in sources]
    checks = {name: checks.get(name) or {} for name in names}
    late = (clock - timedelta(hours=30)).isoformat(timespec="seconds")
    problems = [{"name": n, "why": checks[n].get("why") or "waiting for its turn"} for n in names if (checks[n].get("ok") or "") < late]
    with open(JOBS_FILE, "w", encoding="utf-8") as out:
        json.dump({"searched": now, "began": began, "days": DAYS_BACK, "problems": problems, "extra": EXTRA, "sources": checks,
                   "rules": rules, "skipped": KNOWN["no"], "jobs": jobs}, out, indent=1)
    print("\nDone: %d jobs. %d of %d sources checked this time." % (len(jobs), worked, len(sources)))


if __name__ == "__main__":
    main()
