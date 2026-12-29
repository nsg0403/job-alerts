"""Checks company job boards and two public internship feeds for new software, data, AI and security internships.
New postings are sent as a GitHub issue. Everything already seen is kept in seen.json."""
import collections, datetime as dt, html, json, os, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

# One board per line, "type:board = Company". Add or delete lines freely.
# gh = Greenhouse, lv = Lever, as = Ashby, sr = SmartRecruiters, wd = Workday, or = Oracle, ef = Eightfold, jv = Jobvite, jb = Jibe,
# av = Avature, pp = Pinpoint, sm = a careers site's own sitemap, az = Amazon, site = the company's own site
# Meta and Goldman Sachs are not here on purpose: their sites don't allow automated collection of the job list.
# Tesla, Citadel, Rippling, Docusign, AMD, ICE, Publicis, Blackhawk, ZS and X don't answer GitHub's servers. The feeds cover them.
# IBM and MathWorks also block automated reading. The feeds cover IBM but not MathWorks.
BOARDS = """
site:google = Google
site:apple = Apple
site:microsoft = Microsoft
site:tiktok = TikTok
wd:arrow.wd1/AC = Arrow
wd:kohls.wd504/kohlscareers = Kohl s
sm:www.yelp.careers/sitemap.xml = Yelp
pp:careers.wolve.com = Wolverine Trading
as:character = Character AI
site:retool = Retool
sm:www.deshaw.com/sitemap.xml = D E Shaw
sm:jobs.intuit.com/sitemap.xml = Intuit
sm:www.att.jobs/sitemap.xml = AT T
sm:jobs.nucor.com/sitemap.xml = Nucor
sm:jobs.l3harris.com/sitemap.xml = L3Harris
sm:careers.activision.com/sitemap.xml = Activision
sm:jobs.sap.com/en/jobs/sitemap.xml = SAP
sm:jobs.ebayinc.com/sitemap.xml = eBay
sm:jobs.spectrum.com/sitemap.xml = Spectrum
sm:careers.arm.com/sitemap.xml = Arm
av:careers.twosigma.com/careers/OpenRoles = Two Sigma
av:jobs.siemens.com/en_US/externaljobs/SearchJobs/intern = Siemens
av:jobs.ea.com/en_US/careers/SearchJobs/intern = Electronic Arts
jv:nutanix = Nutanix
jv:tylertech = Tyler Technologies
jb:www.github.careers = GitHub
ef:morganstanley.eightfold.ai/morganstanley.com = Morgan Stanley
ef:career.mlp.com/mlp.com = Millennium
gh:veritiongroupllc = Verition
wd:broadcom.wd1/External_Career = Broadcom
wd:mutualofomaha.wd108/External = Mutual of Omaha
site:bytedance = ByteDance
gh:roku = Roku
gh:stokespacetechnologies = Stoke Space
gh:keystone = Keystone
gh:trillium = Trillium
gh:sagesure = SageSure
gh:squarepointcapital = Squarepoint
gh:aqr = AQR
gh:radixuniversity = Radix
gh:radixexperienced = Radix
gh:aquaticcapitalmanagement = Aquatic
gh:weissassetmanagement = Weiss Asset
gh:bridgewater89 = Bridgewater
gh:optiverus = Optiver
gh:akunacapital = Akuna
gh:enfos = Enfos
gh:riotgames = Riot Games
as:kraken.com = Kraken
as:thinkingmachines = Thinking Machines
as:temporal = Temporal
as:alchemy = Alchemy
as:gimlet = Gimlet Labs
as:aven = Aven
as:mechanize = Mechanize
lv:analyticpartners = Analytics Partners
wd:expedia.wd108/search = Expedia
wd:kla.wd1/Search = KLA
wd:cibc.wd3/search = CIBC
or:jpmc.fa.oraclecloud.com/CX_1001 = JPMorgan
or:egug.fa.us2.oraclecloud.com/CX_1 = American Express
or:efet.fa.us2.oraclecloud.com/CX_1009 = Hilton
or:eofe.fa.us2.oraclecloud.com/CX_1001 = BNY
or:ecnf.fa.us2.oraclecloud.com/CX = Tradeweb
or:fa-exhh-saasfaprod1.fa.ocs.oraclecloud.com/StaplesInc = Staples
or:ibqbjb.fa.ocs.oraclecloud.com/Honeywell = Honeywell
or:icfcjb.fa.ocs.oraclecloud.com/Aerospace = Honeywell
or:eeho.fa.us2.oraclecloud.com/CX_45001 = Oracle
or:ibwujb.fa.ocs.oraclecloud.com/CX_1001 = Tektronix
ef:explore.jobs.netflix.net/netflix.com = Netflix
ef:careers.qualcomm.com/qualcomm.com = Qualcomm
wd:my7elevenhr.wd12/Careers = 7 Eleven
gh:addepar1 = Addepar
wd:adobe.wd5/external_experienced = Adobe
wd:aero.wd5/external = Aerospace Corporation
gh:affirm = Affirm
gh:airbnb = Airbnb
gh:airtable = Airtable
gh:akunacapitaloci = Akuna
az:amazon = Amazon
gh:andurilindustries = Anduril
as:antares = Antares
gh:anthropic = Anthropic
as:applied = Applied Intuition
sr:AristaNetworks = Arista
wd:arrowstreetcapital.wd5/Campus_Careers = Arrowstreet
gh:asana = Asana
wd:asml.wd3/asmlext1 = ASML
gh:cssmerge = Atoms
gh:atoms = Atoms
as:aurora-operations-inc = Aurora
wd:autodesk.wd1/Ext = Autodesk
wd:autodesk.wd1/uni = Autodesk
wd:accenture.wd103/AvanadeCareers = Avanade
gh:axontalentcommunity = Axon
wd:badgermeter.wd5/US_CareerSite = Badger Meter
wd:ghr.wd1/us-emplsv = Bank of America
lv:belvederetrading = Belvedere
as:benchling = Benchling
wd:blackrock.wd1/BlackRock_Professional = BlackRock
wd:blackrock.wd1/BlackRock_Early_Careers_Program = BlackRock
gh:block = Block
wd:bloomberg.wd1/Bloombergindustrygroup_External_Career_Site = Bloomberg
wd:bah.wd1/bah_jobs = Booz Allen
wd:bah.wd1/Confidential = Booz Allen
gh:boxinc = Box
as:brainco = Brain Co
gh:brex = Brex
gh:c3ascend = C3 AI
wd:capitalone.wd12/Capital_One = Capital One
gh:censys = Censys
as:cerebras = Cerebras
gh:chaosindustries = CHAOS Industries
as:cheiron = Cheiron
gh:ctccampusboard = Chicago Trading Company
gh:chicagotradingcampus = Chicago Trading Company
gh:chime = Chime
wd:cibc.wd3/campus = CIBC
as:circleback = Circleback
wd:cisco.wd5/cisco_careers = Cisco
as:clickhouse = ClickHouse
gh:cloudflare = Cloudflare
as:cognition = Cognition
as:cohere = Cohere
wd:cohesity.wd5/Cohesity_Careers = Cohesity
gh:coinbase = Coinbase
as:commure = Commure
as:confluent = Confluent
gh:coreweave = CoreWeave
wd:crowdstrike.wd5/crowdstrikecareers = CrowdStrike
wd:crowe.wd12/external_careers = Crowe
as:crusoe = Crusoe
as:ctgt = CTGT
gh:databricks = Databricks
gh:datadog = Datadog
as:decagon = Decagon
gh:discord = Discord
wd:disney.wd5/disneycareerdc = Disney
wd:disney.wd5/disneycareer = Disney
gh:doordashusa = DoorDash
gh:doordashcanada = DoorDash
gh:dropbox = Dropbox
gh:drweng = DRW
gh:drwuniversityjobs = DRW
gh:drwfr = DRW
gh:duolingounirecruitment = Duolingo
gh:elastic = Elastic
as:ellipsislabs = Ellipsis Labs
wd:ensemblehp.wd5/ensemblehealthpartnerscareers = Ensemble Health
gh:epicgames = Epic
wd:equifax.wd5/UR_External = Equifax
wd:equinix.wd1/External = Equinix
gh:studentprogram = Esri
as:etched = Etched
gh:faire = Faire
gh:figma = Figma
gh:figureai = Figure
gh:fiveringsllc = Five Rings
gh:flexport = Flexport
gh:flowtraders = Flow Traders
gh:ftsp27co-ops = Flow Traders
wd:fox.wd1/Domestic = Fox
wd:geaerospace.wd5/ge_externalsite = GE Aerospace
wd:gehc.wd5/GEHC_ExternalSite = GE HealthCare
gh:gemini = Gemini
wd:generalmotors.wd5/Careers_GM = General Motors
gh:genevatrading = Geneva Trading
as:geniusai = Genius AI
gh:geniussports = Genius Sports
wd:gilead.wd1/gileadcareers = Gilead
gh:gleanwork = Glean
as:grow-therapy = Grow Therapy
gh:gusto = Gusto
as:harvey = Harvey
gh:headlandstechnologiesllc = Headlands Tech
as:heliux = Heliux
gh:hpiq = HP
wd:hp.wd5/externalcareersite = HP
wd:hp.wd5/EXTEU-AC-CareerSite = HP
gh:hubspotjobs = HubSpot
gh:wehrtyou = Hudson River Trading
wd:igsenergy.wd1/IGS = IGS Energy
gh:imc = IMC
gh:instacart = Instacart
wd:intel.wd1/external = Intel
sr:Intuitive = Intuitive
wd:jainglobal.wd5/ExternalSite = Jain Global
gh:janestreet = Jane Street
wd:jci.wd5/JCI = Johnson Controls
wd:jci.wd5/JCI_Confidential = Johnson Controls
wd:jj.wd5/JJ = Johnson Johnson
gh:jumptrading = Jump Trading
as:kastle = Kastle
wd:spgi.wd5/Kensho_Careers = Kensho
wd:kla.wd1/UR = KLA
wd:kla.wd1/annarbor = KLA
as:lambda = Lambda
sr:LinkedIn3 = LinkedIn
wd:liveramp.wd5/LiveRampCareers = LiveRamp
gh:lyft = Lyft
wd:marvell.wd1/MarvellCareers2 = Marvell
wd:marvell.wd1/MarvellCareers = Marvell
wd:mastercard.wd1/Campus = Mastercard
wd:mastercard.wd1/CorporateCareers = Mastercard
gh:mavensecuritiesholdingltd = Maven Securities
gh:emergingtalent = Maven Securities
as:mercor = Mercor
gh:method = Method
gh:moloco = Moloco
gh:mongodb = MongoDB
wd:nasdaq.wd1/Global_External_Site = Nasdaq
gh:nasdaq = Nasdaq
sr:NBCUniversal3 = NBCUniversal
as:netic = Netic
gh:neuralink = Neuralink
gh:thenewyorktimes = New York Times
wd:nike.wd1/nke = Nike
wd:ngc.wd1/northrop_grumman_restricted_site = Northrop Grumman
wd:ngc.wd1/Northrop_Grumman_External_Site = Northrop Grumman
as:notion = Notion
gh:nuro = Nuro
wd:nvidia.wd5/NVIDIAExternalCareerSite = NVIDIA
wd:oclc.wd1/OCLC_Careers = OCLC
gh:okta = Okta
as:old-mission-capital = Old Mission
as:openai = OpenAI
gh:optiverprivate = Optiver
gh:pacificfusion = Pacific Fusion
lv:palantir = Palantir
wd:paloaltonetworks.wd5/panwexternalcareers = Palo Alto Networks
wd:paypal.wd1/jobs = PayPal
gh:pdtpartners = PDT Partners
wd:peak6group.wd1/CapMan = PEAK6
wd:peak6group.wd1/PEAK6 = PEAK6
gh:perpay = Perpay
as:perplexity = Perplexity
wd:pimco.wd1/pimco-careers = PIMCO
gh:pinterest = Pinterest
as:plaid = Plaid
gh:point72 = Point72
wd:postman.wd108/careers = Postman
wd:pg.wd5/1000 = Procter Gamble
wd:proofpoint.wd5/proofpointcareers = Proofpoint
gh:purestorage = Pure Storage
wd:pwc.wd3/Global_Experienced_Careers = PwC
wd:pwc.wd3/Global_Campus_Careers = PwC
wd:pwc.wd3/US_Entry_Level_Careers = PwC
as:pylon-labs = Pylon
gh:quberesearchandtechnologies = Qube Research
as:quora = Quora
wd:rakuten.wd1/RakutenAdvertising = Rakuten
wd:rakuten.wd1/RakutenAmericas = Rakuten
as:ramp = Ramp
gh:reddit = Reddit
as:replit = Replit
gh:riotgamesup = Riot Games
gh:ripple = Ripple
as:rivianvw.tech = Rivian
gh:robinhood = Robinhood
gh:roblox = Roblox
gh:rocketlab = Rocket Lab
wd:globalhr.wd5/rec_rtx_ext_gateway = RTX
wd:globalhr.wd5/Private_Posting_No_TMP = RTX
gh:rubrik = Rubrik
wd:spgi.wd5/SPGI_Careers = S P Global
gh:sage49 = Sage
wd:salesforce.wd12/External_Career_Site = Salesforce
wd:salesforce.wd12/Futureforce_Internships = Salesforce
wd:salesforce.wd12/Futureforce_NewGradRoles = Salesforce
gh:samsara = Samsara
wd:sec.wd3/Samsung_Careers = Samsung
gh:samsungresearchamericainternship = Samsung
gh:samsungsemiconductor = Samsung
gh:scaleai = Scale AI
gh:schonfeld = Schonfeld
as:semgrep = Semgrep
as:serval = Serval
sr:ServiceNow = ServiceNow
wd:shawinc.wd1/External = Shaw Industries
lv:shieldai = Shield AI
as:shield = Shield AI
lv:shopback-2 = ShopBack
as:sierra = Sierra
gh:sigmacomputing = Sigma
as:skydio = Skydio
gh:smartsheetur = Smartsheet
gh:smartsheetjobads = Smartsheet
wd:snapchat.wd1/sourced = Snap
as:snowflake = Snowflake
gh:sofi = SoFi
sr:Solidigm = Solidigm
wd:sonos.wd1/Sonos = Sonos
gh:spacex = SpaceX
lv:spotify = Spotify
gh:stripe = Stripe
as:subtotal = Subtotal
as:suno = Suno
as:superhuman platform inc = Superhuman
wd:tmobile.wd1/External = T Mobile
gh:tanium = Tanium
as:telus-digital = TELUS
as:tensorwave = TensorWave
gh:thenuclearcompany = The Nuclear Company
lv:matchgroup = Tinder
gh:togetherai = Together AI
gh:towerresearchcapital = Tower Research
wd:trimble.wd1/TrimbleCareers = Trimble
gh:twilio = Twilio
gh:twitch = Twitch
wd:usbank.wd1/US_Bank_Careers = U S Bank
gh:uberfreight = Uber
as:uipath = UiPath
wd:uline.wd1/Uline_Careers = Uline
wd:unisys.wd5/External = Unisys
wd:unitytech.wd1/Unity = Unity
gh:veeamsoftware = Veeam
gh:vercel = Vercel
gh:verkada = Verkada
gh:virtu = Virtu
wd:visa.wd5/Visa = Visa
wd:visa.wd5/Visa_Early_Careers = Visa
as:voleon = Voleon
gh:voloridgeinvestmentmanagement = Voloridge
gh:walleyecapital-external-students = Walleye
wd:walmart.wd504/WalmartExternal = Walmart
gh:waymo = Waymo
sr:WesternDigital = Western Digital
wd:wexinc.wd5/WEXInc = WEX
wd:workday.wd5/Workday_Early_Career = Workday
gh:worldquant = WorldQuant
wd:zebra.wd501/Zebra_careers = Zebra
wd:zillow.wd5/Zillow_Group_External = Zillow
as:zip = Zip
gh:flyzipline = Zipline
gh:ziprecruiter = ZipRecruiter
lv:zoox = Zoox
gh:zscaler = Zscaler
"""

# Boards of all other companies are in more_boards.txt, in the same format. Delete that file to follow only your own list.
OTHERS_FILE = "more_boards.txt"
OTHERS_EVERY_MINUTES = 60
WORKDAY_OTHERS_PER_RUN = 50   # Workday limits how much one computer may ask, so its other boards take turns

# Public internship feeds. They also cover companies whose own site can't be read.
FEEDS = {
    "feed:simplify": "https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/.github/scripts/listings.json",
    "feed:vansh": "https://raw.githubusercontent.com/vanshb03/Summer2027-Internships/dev/.github/scripts/listings.json",
}

# One company per line. "|" separates other names for it. A trailing * also matches longer names that start with it.
COMPANIES = """
Jane Street*
Five Rings*
CTGT
Circleback
D E Shaw* | DE Shaw*
BlackRock*
LiveRamp*
Ellipsis Labs
Gemini
Hudson River Trading* | HRT
Salesforce*
Apple
Notion*
Anduril*
TikTok*
Google*
Goldman Sachs*
Bank of America*
Netflix*
SAP
Netic
IMC*
Databricks*
Capital One*
Microsoft*
Trillium*
Axon
The Nuclear Company | Nuclear Company
Adobe*
Millennium | Millennium Management*
Roblox*
Palantir*
Old Mission*
Chicago Trading Company* | CTC
JPMorgan* | JP Morgan* | J P Morgan*
Western Digital*
Workday*
New York Life*
Hilton*
Zipline*
Intel
NVIDIA*
Pylon
Nuro
Heliux | Helius | Helux
AMD | Advanced Micro Devices*
Springs Window Fashions*
BNY* | Bank of New York*
IBM*
PIMCO*
Caption Partners
Zip
Shaw Industries*
Mastercard*
Cvent*
RTX* | Raytheon* | Collins Aerospace* | Pratt Whitney*
Stripe*
Garmin*
Sierra
GE Aerospace*
Analytics Partners | Analytic Partners*
MathWorks*
Morgan Stanley*
Stellantis*
TELUS*
S P Global*
Kastle*
CHAOS Industries*
American Express* | Amex*
PwC* | PricewaterhouseCoopers*
Anthropic*
Vercel*
Tanium*
ByteDance*
Commure*
Pacific Fusion*
Lyft*
Procter Gamble* | P G
Robinhood*
Aerospace Corporation* | The Aerospace Corporation*
Postman*
Activision*
Kohl s* | Kohls*
Equinix*
Rocket Lab*
Northrop Grumman*
NBCUniversal* | NBC Universal*
Etched*
Stoke Space*
Veeam*
Rakuten*
Avanade*
Citadel*
Tower Research*
Jump Trading*
Point72* | Cubist*
DimeHealth* | Dime Health*
Intercontinental Exchange* | ICE
ABC News*
IGS Energy* | IGS
Equifax*
Hanover* | The Hanover*
Mutual of Omaha*
Publicis*
Genius AI
Voleon* | The Voleon*
Brain Co*
Datadog*
Nike*
Verkada*
HP | HP IQ | HP Inc | Hewlett Packard
Antares*
Keystone | Keystone Strategy* | Keystone AI*
ZS*
Nutanix*
Censys*
Ensemble Health* | EnsembleHP*
Cloudflare*
Rippling*
U S Bank* | US Bank*
Method
General Motors* | GM
Amazon*
Nasdaq*
Qualcomm*
AT T*
Fox | Fox Corporation* | Fox Corp*
Skyworks*
Esri*
Cheiron*
Solidigm*
Gilead*
Meta | Meta Platforms*
Honeywell*
Marvell*
Walmart*
L3Harris* | L3 Harris*
Neuralink*
Trimble*
KLA*
Glean
Waymo*
Atlassian*
TensorWave*
CIBC*
Delta | Delta Air Lines*
Expedia*
WEX
Superhuman* | Grammarly*
Figma*
DoorDash*
Uline*
Pinterest*
Sigma | Sigma Computing*
Jain Global*
Johnson Johnson*
Mechanize*
Airbnb*
OpenAI*
Cisco*
GE HealthCare*
Tyler Technologies*
SageSure*
Decagon*
Serval
Rivian*
Affirm*
Grow Therapy*
Palo Alto Networks*
Zillow*
Uber*
Tesla*
Disney* | The Walt Disney* | Walt Disney*
Two Sigma*
Roku*
Alaska Air*
Costco*
Zebra*
Sonos*
Arrow | Arrow Electronics*
Samsung*
Arine*
Staples*
PayPal* | Venmo*
T Mobile*
Spectrum | Charter Communications*
Tinder* | Match Group*
New York Times* | The New York Times* | NY Times*
UiPath*
Shield AI*
7 Eleven* | Seven Eleven*
Beli
Nuvo*
Nucor*
C3 AI* | C3ai*
Blackhawk Network*
Skydio*
Atoms
Samsara*
SpaceX* | xAI*
Crowe*
Subtotal
Intuitive | Intuitive Surgical*
Perpay*
Proofpoint*
Epic | Epic Systems* | Epic Games*
Docusign*
Semgrep*
Epsilon
Johnson Controls*
ASML*
Tektronix*
ZipRecruiter* | Zip Recruiter*
MongoDB*
Moloco*
ShopBack*
Cohesity*
OCLC*
LinkedIn*
Siemens*
Badger Meter*
Sage
Enfos*
Balyasny*
Smartsheet*
Genius Sports*
Booz Allen*
Unisys*
Benchling*
eBay*
Snap | Snap Inc | Snapchat*
Radix | Radix Trading*
Susquehanna* | SIG
Optiver*
Aquatic | Aquatic Capital*
Virtu*
Walleye*
DRW*
Voloridge*
Weiss Asset*
Verition*
Belvedere*
Akuna*
Aven
Ramp
Intuit*
Crusoe*
X Development* | X The Moonshot Factory* | Google X
Alchemy
Gimlet Labs*
Suno*
Harvey | Harvey AI
Coinbase*
Snowflake*
Scale AI* | Scale
Perplexity*
Cursor* | Anysphere*
Cognition | Cognition AI* | Cognition Labs*
Plaid*
Block | Block Inc | Square
Bloomberg*
Schonfeld*
Squarepoint*
Arrowstreet*
Flow Traders*
Qube Research* | QRT
PDT Partners*
Headlands Tech*
Wolverine Trading*
PEAK6*
Geneva Trading*
Maven Securities*
WorldQuant*
AQR*
Bridgewater*
Tradeweb*
Visa
Kensho*
Addepar*
SoFi*
Chime | Chime Financial*
Brex*
Ripple
Kraken
Discord*
Reddit*
Dropbox*
Instacart*
Twitch*
GitHub*
Spotify*
Quora*
Yelp*
Duolingo*
Whatnot*
Asana*
Airtable*
Retool*
Gusto*
Faire
Flexport*
Box
Okta*
Twilio*
Confluent*
Elastic | Elasticsearch*
HubSpot*
ServiceNow*
Oracle*
Autodesk*
CrowdStrike*
Zscaler*
Rubrik*
Pure Storage* | Everpure*
Arista*
Broadcom*
Arm
Cerebras*
CoreWeave*
Lambda | Lambda Labs*
Together AI*
Cohere
Character AI*
Thinking Machines*
Replit*
Mercor*
ClickHouse*
Temporal | Temporal Technologies*
Applied Intuition*
Zoox*
Aurora | Aurora Innovation*
Figure | Figure AI*
Electronic Arts*
Riot Games*
Unity | Unity Technologies*
"""

def norm(s):
    s = re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()
    return re.sub(r"( (inc|llc|ltd|corp|co|lp|l p))+$", "", s) or s

NAMES = []
for line in COMPANIES.strip().splitlines():
    names = [n.strip() for n in line.split("|") if n.strip()]
    NAMES += [(norm(n.rstrip("*")), n.endswith("*"), names[0].rstrip("*")) for n in names]

def company(name):
    n = norm(name)
    return next((label for p, longer, label in NAMES if n == p or (longer and n.startswith(p + " "))), None)

# Location filter: False = any country, True = US jobs only.
US_ONLY = False

# ---- Filters (matched against the job title) ----
INTERN=re.compile(r"student researcher|\bintern(s|ship|ships)?\b|\bco-?op\b",re.I)
YES=re.compile(r"student researcher|compiler|\bhpc\b|summer (analyst|associate)\b.*\bengineering|software|\bswe\b|\bsde\b|developer|back.?end|front.?end|full.?stack|machine learning|\bml\b|\bai\b|artificial|\bdata\b|platform|infrastructure|distributed|cloud|devops|reliability|\bsre\b|production engineer|programm|computer science|technology|security|cyber|research engineer|applied scien|algorithm|systems? engineer|web|\bit\b|forward deployed|solutions engineer",re.I)
NO=re.compile(r"\bph\.?d\b|postdoc|high school|data cent(er|re)|\b(sales|marketing|legal|accounting|recruit\w*|human resources|supply chain|mechanical|electrical|civil|manufacturing|hvac|facilities)\b",re.I)
SW=re.compile(r"software|developer|machine learning|back.?end|full.?stack",re.I)
DROP=re.compile(r"\bembedded\b|firmware|\bquant(s|itative)?\b",re.I)
MOB=re.compile(r"\bmobile\b|android|\bios\b",re.I)
WEB=re.compile(r"back.?end|full.?stack|\bweb\b",re.I)
US=re.compile(r"\b(AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC|USA?|NYC|SF)\b|United States|Remote")
FOREIGN=re.compile(r"Canada|UK\b|United Kingdom|\bIndia\b|Ireland|Germany|France|Singapore|China|Japan|Israel|Poland|(?<!New )Mexico|Australia|, (ON|BC|QC|AB)\b")
ABROAD=re.compile(FOREIGN.pattern+r"|London|Toronto|Vancouver|Montreal|Bengaluru|Bangalore|Hyderabad|Pune|Dublin|Berlin|Munich|Paris|Amsterdam|Netherlands|Sydney|Tokyo|Hong Kong|Shanghai|Beijing|Taiwan|Korea|Seoul|Spain|Brazil|Switzerland|Zurich|Sweden|Romania|Hungary|Italy|Malaysia|Vietnam|Philippines|Costa Rica|EMEA|APAC|\b(GB|DE|FR|IE|NL|SG|JP|CN|TW|KR|PL|IL|MX|BR|ES)$")
PHD=re.compile(r"\bph\.?d\b",re.I)
BSMS=re.compile(r"\b(BS|MS|BA|MA|bachelor\S*|master\S*|undergrad\S*)\b",re.I)

def wanted(title, locs):
    t = title.replace("T-Mobile", "")
    if not INTERN.search(t): return False
    if re.search(r"20(25|26)", t) and "2027" not in t: return False
    if re.search(r"\b(spring|winter)\b", t, re.I) and not re.search(r"summer|fall", t, re.I): return False
    if PHD.search(t) and not BSMS.search(t): return False
    if DROP.search(t) or (MOB.search(t) and not WEB.search(t)): return False
    if not YES.search(t) or (NO.search(t) and not SW.search(t)): return False
    return not US_ONLY or any(US.search(l) or not ABROAD.search(l) for l in locs or [""])

# ---- Reading the boards ----
pace = threading.local()   # seconds to wait before each request, for systems that limit requests

def fetch(url, body=None, headers=None, text=False, tries=2):
    h = {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "Mozilla/5.0", **(headers or {})}
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers=h)
    time.sleep(getattr(pace, "seconds", 0))
    try: r = urllib.request.urlopen(req, timeout=30)
    except urllib.error.HTTPError as e:
        if e.code != 429 or tries <= 1: raise
        wait = e.headers.get("Retry-After") or ""   # asked to slow down, so wait and try once more
        time.sleep(min(int(wait) if wait.isdigit() else 30, 90))
        return fetch(url, body, headers, text, tries - 1)
    with r: return r.read().decode("utf-8", "replace") if text else json.load(r)

def as_intern(title):
    """For lists that only hold internships, where the title may not say so."""
    return title if INTERN.search(title) else title + " (Intern)"

def links(page, pattern):
    """Return [(url, text)] for each link that matches, using the first text seen for a url."""
    found = {}
    for url, text in re.findall(r'<a\b[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', page, re.S):
        url, text = html.unescape(url), " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())
        if re.match(r"(https?://[^/?]+)?[^?]*" + pattern, url) and text: found.setdefault(url, text)
    return list(found.items())

def read_sitemap(name):
    """Job titles are taken from the links, because a sitemap has no titles."""
    get = lambda u: [html.unescape(x) for x in re.findall(r"<loc>\s*([^<\s]+)", fetch(u, headers={"Accept": "application/xml"}, text=True))]
    urls = get("https://" + name)
    if not urls: raise ValueError("empty sitemap")
    for child in [u for u in urls if u.endswith(".xml")][:20]: urls += get(child)
    out = []
    for u in dict.fromkeys(urls):
        path = urllib.parse.unquote(urllib.parse.urlparse(u).path)
        if not re.search(r"\d{4,}|/details/", path) or re.search(r"/(category|employment|c|event)/|/blog", path): continue
        slug = next((p for p in path.split("/") if INTERN.search(p.replace("-", " "))), None)
        if not slug: continue
        title = " ".join(slug.replace("-", " ").replace("_", " ").split())
        m = re.search(r" ([A-Z]{2}) \d{5}$", title)          # some links end with a state and zip code
        if m: title = title[:m.start()]
        title = re.sub(r" \d{4,}$", lambda d: d[0] if d[0].strip() in ("2027", "2028") else "", title)
        out.append((title if title != title.lower() else title.title(), [m[1] if m else ""], u))
    return out

def read_workday_sitemap(name):
    """Smaller Workday source, used when its search is refused: one request, up to 100 jobs."""
    host, site = name.split("/")
    page = fetch(f"https://{host}.myworkdayjobs.com/{site}/siteMap.xml", headers={"Accept": "application/xml"}, text=True, tries=1)
    out = []
    for u in dict.fromkeys(html.unescape(x) for x in re.findall(r"<loc>\s*([^<\s]+)", page)):
        m = re.search(r"/job/(?:([^/]+)/)?([^/]+)_[^/_]+$", urllib.parse.unquote(u))
        if m: out.append((" ".join(m[2].replace("-", " ").split()), [(m[1] or "").replace("-", " ")], u))
    return out

RECENT = 30 * 86400   # newest first on Eightfold, so stop once jobs are older than this

def read_site(name):
    out = []
    if name == "google":
        base = "https://www.google.com/about/careers/applications/jobs/results/"
        for q in ("software engineering intern", "data intern", "security intern", "student researcher"):
            page = fetch(f"{base}?q={urllib.parse.quote(q)}&employment_type=INTERN&sort_by=date", headers={"Accept": "text/html"}, text=True)
            m = re.search(r"key: 'ds:1', hash: '\d+', data:(.*?), sideChannel: \{\}\}\);", page, re.S)
            if not m: raise ValueError("page layout changed")
            out += [(j[1], [l[0] for l in j[9] or []], base + j[0]) for j in json.loads(m[1])[0] or []]
    elif name == "apple":
        for n in range(1, 16):
            page = fetch(f"https://jobs.apple.com/en-us/search?team=internships-STDNT-INTRN&sort=newest&page={n}", headers={"Accept": "text/html"}, text=True)
            m = re.search(r'__staticRouterHydrationData = JSON\.parse\((".*?")\);', page, re.S)
            if not m: raise ValueError("page layout changed")
            d = json.loads(json.loads(m[1]))["loaderData"]["search"]
            jobs = d.get("searchResults") or []
            for j in jobs:
                locs = [", ".join(filter(None, [l.get("name"), "USA" if l.get("countryID") == "iso-country-USA" else l.get("countryName")])) for l in j.get("locations") or []]
                out.append((as_intern(j["postingTitle"]), locs, f"https://jobs.apple.com/en-us/details/{j['id']}/{j['transformedPostingTitle']}"))
            if not jobs or n * 20 >= d.get("totalRecords", 0): break
    elif name == "microsoft":
        base = "https://apply.careers.microsoft.com"
        for start in range(0, 300, 10):
            d = fetch(f"{base}/api/pcsx/search?domain=microsoft.com&query=intern&location=&start={start}&sort_by=timestamp")["data"]
            jobs = d.get("positions") or []
            new = [j for j in jobs if (j.get("postedTs") or time.time()) > time.time() - RECENT]
            out += [(j["name"], j.get("standardizedLocations") or j.get("locations") or [], base + j["positionUrl"]) for j in new]
            if len(new) < 10 or start + 10 >= d.get("count", 0): break
    elif name == "tesla":
        d = fetch("https://www.tesla.com/cua-api/apps/careers/state")
        intern = {k for k, v in d["lookup"]["types"].items() if v == "intern"}
        for j in d["listings"]:
            if str(j.get("y")) in intern:
                out.append((as_intern(j["t"]), [d["lookup"]["locations"].get(str(j.get("l")), "")], f"https://www.tesla.com/careers/search/job/{j['id']}"))
    elif name in ("tiktok", "bytedance"):
        api, path, link = {"tiktok": ("https://api.lifeattiktok.com", "tiktok", "https://lifeattiktok.com/search/{}"),
                           "bytedance": ("https://jobs.bytedance.com", "en", "https://jobs.bytedance.com/en/position/{}/detail")}[name]
        for offset in range(0, 3000, 100):
            d = fetch(api + "/api/v1/public/supplier/search/job/posts",
                      {"recruitment_id_list": ["202"], "job_category_id_list": [], "subject_id_list": [], "location_code_list": [],   # 202 = intern
                       "keyword": "", "limit": 100, "offset": offset}, {"website-path": path, "accept-language": "en-US"})["data"]
            jobs = d.get("job_post_list") or []
            for j in jobs:
                place, c = [], j.get("city_info")
                while c: place.append(c.get("en_name") or ""); c = c.get("parent")
                out.append((as_intern(j["title"]), [", ".join(filter(None, place)).replace("United States of America", "USA")], link.format(j["id"])))
            if not jobs or offset + 100 >= d.get("count", 0): break
    elif name == "retool":
        page = fetch("https://retool.com/careers", headers={"Accept": "text/html"}, text=True)
        for path in dict.fromkeys(re.findall(r'href="(/careers/[^"#?]+--[^"#?]+)"', page)):
            title, *rest = path.split("/")[-1].split("--")
            out.append((title.replace("-", " ").title(), [rest[-1].replace("-", " ").title()], "https://retool.com" + path))
    if not out: raise ValueError("no jobs found, so the site may have changed")
    return out

def read(kind, name):
    """Return [(title, [locations], url)] for one board."""
    if kind == "site": return read_site(name)
    out = []
    if kind == "gh":
        for j in fetch(f"https://boards-api.greenhouse.io/v1/boards/{name}/jobs")["jobs"]:
            out.append((j["title"], re.split(r"[;|]", (j.get("location") or {}).get("name") or ""), j["absolute_url"]))
    elif kind == "lv":
        for j in fetch(f"https://api.lever.co/v0/postings/{name}?mode=json"):
            c = j.get("categories") or {}
            out.append((j["text"], c.get("allLocations") or [c.get("location") or ""], j["hostedUrl"]))
    elif kind == "as":
        for j in fetch("https://api.ashbyhq.com/posting-api/job-board/" + urllib.parse.quote(name))["jobs"]:
            out.append((j["title"], [j.get("location") or ""] + [l.get("location") or "" for l in j.get("secondaryLocations") or []], j["jobUrl"]))
    elif kind == "sr":
        jobs = {}
        for q in ("intern", "internship"):
            jobs.update({j["id"]: j for j in fetch(f"https://api.smartrecruiters.com/v1/companies/{name}/postings?q={q}&limit=100").get("content") or []})
        for j in jobs.values():
            l = j.get("location") or {}
            country = (l.get("country") or "").upper()
            out.append((j["name"], [", ".join(filter(None, [l.get("city"), l.get("region"), "USA" if country == "US" else country]))],
                        f"https://jobs.smartrecruiters.com/{name}/{j['id']}"))
    elif kind == "or":
        host, site = name.split("/")
        recent = (dt.date.today() - dt.timedelta(days=30)).isoformat()   # newest first, so older jobs are not needed
        for offset in range(0, 300, 100):
            d = fetch(f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true&expand=requisitionList.secondaryLocations"
                      f"&finder=findReqs;siteNumber={site},limit=100,offset={offset},keyword=intern,sortBy=POSTING_DATES_DESC")["items"][0]
            jobs = d.get("requisitionList") or []
            for j in jobs:
                if (j.get("PostedDate") or "9") >= recent:
                    locs = [j.get("PrimaryLocation") or ""] + [l.get("Name") or "" for l in j.get("secondaryLocations") or []]
                    out.append((j["Title"], locs, f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{j['Id']}"))
            if len(jobs) < 100 or (jobs[-1].get("PostedDate") or "9") < recent: break
    elif kind == "sm": return read_sitemap(name)
    elif kind == "av":
        seen, offset = {}, 0
        for _ in range(40):
            url = f"https://{name}/" + (f"?jobRecordsPerPage={step}&jobOffset={offset}" if offset else "")
            page = [(u, t) for u, t in links(fetch(url, headers={"Accept": "text/html"}, text=True), r"/JobDetail/") if u not in seen]
            if not page: break
            step = len(page) if not offset else step
            offset += step
            seen.update(page)
        if not seen: raise ValueError("no jobs found, so the site may have changed")
        out = [(t, [""], u) for u, t in seen.items()]
    elif kind == "pp":
        for j in fetch(f"https://{name}/postings.json")["data"]:
            out.append((j["title"], [(j.get("location") or {}).get("name") or ""], j["url"]))
    elif kind == "jv":
        page = fetch(f"https://jobs.jobvite.com/{name}/search?q=intern", headers={"Accept": "text/html"}, text=True)
        out = [(t, [""], "https://jobs.jobvite.com" + u) for u, t in links(page, r"/job/\w+")]
    elif kind == "jb":
        for n in range(1, 11):
            d = fetch(f"https://{name}/api/jobs?keywords=intern&page={n}&limit=100")
            jobs = [j["data"] for j in d.get("jobs") or []]
            out += [(j["title"], [j.get("full_location") or ""], f"https://{name}/jobs/{j['slug']}") for j in jobs]
            if not jobs or len(out) >= d.get("totalCount", 0): break
    elif kind == "ef":
        host, domain = name.split("/")
        base = f"https://{host}"
        try:
            for start in range(0, 300, 10):
                d = fetch(f"{base}/api/pcsx/search?domain={domain}&query=intern&location=&start={start}&sort_by=timestamp")["data"]
                jobs = d.get("positions") or []
                new = [j for j in jobs if (j.get("postedTs") or time.time()) > time.time() - RECENT]
                out += [(j["name"], j.get("standardizedLocations") or j.get("locations") or [], base + j["positionUrl"]) for j in new]
                if len(new) < 10 or start + 10 >= d.get("count", 0): break
        except urllib.error.HTTPError as e:   # some companies use the older version
            if e.code == 429: raise
            for j in fetch(f"{base}/api/apply/v2/jobs?domain={domain}&start=0&num=100&query=intern&sort_by=new").get("positions") or []:
                out.append((j["name"], j.get("locations") or [], j.get("canonicalPositionUrl") or f"{base}/careers/job/{j['id']}"))
    elif kind == "wd":
        host, site = name.split("/")
        base = f"https://{host}.myworkdayjobs.com"
        for offset in range(0, 300, 20):
            page = fetch(f"{base}/wday/cxs/{host.split('.')[0]}/{site}/jobs",
                         {"appliedFacets": {}, "limit": 20, "offset": offset, "searchText": "intern"}).get("jobPostings") or []
            out += [(j["title"], [j.get("locationsText") or ""], f"{base}/{site}{j.get('externalPath', '')}") for j in page if j.get("title")]
            if len(page) < 20 or (offset and not any(INTERN.search(j.get("title") or "") for j in page)): break
    elif kind == "az":
        for j in fetch("https://www.amazon.jobs/en/search.json?base_query=intern&sort=recent&result_limit=100")["jobs"]:
            out.append((j["title"], [(j.get("location") or "").replace("US,", "USA,")], "https://www.amazon.jobs" + j["job_path"]))
    return out

def read_feed(source):
    """Return [(company, title, [locations], url, id)] for every company in one feed."""
    out = []
    for x in fetch(FEEDS[source]):
        c = company(x["company_name"]) or x["company_name"].strip()
        if not x.get("active") or not x.get("is_visible", True): continue
        term = x.get("terms") or [x.get("season") or "N/A"]
        if not any(k == "N/A" or re.fullmatch(r"(\w+/)?(Summer|Fall)( 2027)?", k) for k in term): continue
        locs = x.get("locations") or []
        if US_ONLY and locs and not any(US.search(l) and not FOREIGN.search(l) for l in locs): continue
        degrees = x.get("degrees") or []
        if degrees and all("ph" in d.lower() for d in degrees) or re.search(r"\bphd\b", x["url"], re.I): continue
        title = x["title"].strip()
        # Feeds only hold internships, so the word "intern" may be missing from the title.
        if wanted(title if INTERN.search(title) else title + " Intern", locs): out.append((c, title, locs, x["url"], x["id"]))
    return out

SITEMAP_ONLY = set()   # Workday boards read through their sitemap in this run

def check(item, sitemap=False):
    board, company = item
    try:
        if board in FEEDS: return board, company, read_feed(board), None
        jobs = [(company, t.strip(), [l.strip() for l in ls if l.strip()], u, u) for t, ls, u in (read_workday_sitemap(board[3:]) if sitemap else read(*board.split(":", 1))) if wanted(t, ls)]
        if sitemap: SITEMAP_ONLY.add(board)
        return board, company, jobs, None
    except urllib.error.HTTPError as e: return board, company, [], f"HTTP {e.code}"
    except Exception as e: return board, company, [], f"{type(e).__name__}: {e}"[:100]

def limited(board):
    """Name of the shared system that limits requests, or None."""
    if board.startswith("wd:"): return "Workday " + board.split("/")[0].split(".")[-1]
    if board.startswith("ef:") or board == "site:microsoft": return "Eightfold"

def check_slowly(items):
    """Check boards of one system one after another. Stop for this run once it keeps saying "too many requests"."""
    pace.seconds = 1 if limited(items[0][0]) == "Eightfold" else 0.4
    out, busy, sitemap, end = [], 0, False, time.time() + 600
    for board, name in items:
        if busy >= 2 or time.time() > end: out.append((board, name, [], "postponed")); continue
        res = check((board, name), sitemap)
        if res[3] == "HTTP 429" and board.startswith("wd:") and not sitemap:
            sitemap, pace.seconds = True, 1.5      # the search is refused, so use the lighter sitemap for the rest
            res = check((board, name), True)
        out.append(res)
        busy = busy + 1 if res[3] == "HTTP 429" else 0
    print(f"  {limited(items[0][0])}: {sum(not o[3] for o in out)} of {len(out)} read" + (" (search refused, used sitemaps)" if sitemap else ""))
    pace.seconds = 0
    return out

# ---- Sending the alert ----
def rank(job):
    l = " ".join(job[2])
    for i, p in enumerate((r"Mountain View|Palo Alto|Sunnyvale|Santa Clara|Menlo Park|Cupertino|Los Altos",
                           r"San Francisco|\bSF\b|San Jose|San Mateo|Redwood|Fremont|Foster City|Oakland|Bay Area",
                           r"\bCA\b|California|Los Angeles|San Diego", r"Seattle|Redmond|Bellevue|Kirkland|\bWA\b")):
        if re.search(p, l): return i, job[0].lower()
    return 9, job[0].lower()

def table(jobs):
    clean = lambda s: s.replace("|", "/").replace("[", "(").replace("]", ")").replace("@", "at ").replace("\n", " ")
    rows, seen = [], set()
    for j in sorted(jobs, key=rank):
        k = (j[0], j[1].lower(), tuple(j[2]))
        if k in seen: continue
        seen.add(k)
        rows.append(f"| {clean(j[0])} | [{clean(j[1])}]({j[3]}) | {clean('; '.join(j[2][:4])) or 'See posting'} |")
    return rows

def issue(title, body):
    repo = os.environ["GITHUB_REPOSITORY"]
    fetch(f"https://api.github.com/repos/{repo}/issues", {"title": title, "body": f"@{repo.split('/')[0]}\n\n{body}"[:65000]},
          {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Accept": "application/vnd.github+json"})

HEAD = "| Company | Role | Location |\n|---|---|---|\n"
def send_jobs(title, jobs, note=""):
    rows = table(jobs)
    parts, size = [[]], 0
    for row in rows:   # GitHub allows 65,536 characters per issue
        if size + len(row) > 40000: parts.append([]); size = 0
        parts[-1].append(row); size += len(row) + 1
    for i, p in enumerate(parts):
        issue(title.format(n=len(rows)) + (f" (part {i + 1})" if len(parts) > 1 else ""),
              (HEAD + "\n".join(p) if p else "No matching postings.") + (note if i == 0 else ""))

def parse(text):
    """Turn "type:board = Company" lines into {board: company}."""
    pairs = (l.split(" = ", 1) for l in text.splitlines() if " = " in l and not l.startswith("#"))
    return {b.strip(): c.strip() for b, c in pairs}

def main():
    now = dt.datetime.now(dt.timezone.utc)
    today = now.date().isoformat()
    first = not os.path.exists("seen.json")
    state = {"seen": {}, "failing": {}, "titles": {}} if first else json.load(open("seen.json"))

    if "checked" not in state: state["failing"], state["checked"] = {}, {}
    checked = state["checked"]      # when each Workday and Eightfold board was last read

    mine = parse(BOARDS)
    all_others = {b: c for b, c in parse(open(OTHERS_FILE, encoding="utf-8").read()).items() if b not in mine} if os.path.exists(OTHERS_FILE) else {}
    turn = sorted((b for b in all_others if b.startswith("wd:")), key=lambda b: checked.get(b, ""))[:WORKDAY_OTHERS_PER_RUN]
    others = {b: all_others[b] for b in turn}
    last = state.get("others_checked")
    if all_others and (not last or now - dt.datetime.fromisoformat(last) > dt.timedelta(minutes=OTHERS_EVERY_MINUTES - 10)):
        others.update({b: c for b, c in all_others.items() if not b.startswith("wd:")})
        state["others_checked"] = now.isoformat()
    boards = {**mine, **others, **{f: "Internship feed" for f in FEEDS}}   # feeds go last, after the career pages
    slow = collections.defaultdict(list)
    for b, c in boards.items():
        if limited(b): slow[limited(b)].append((b, c))
    for items in slow.values(): items.sort(key=lambda i: (i[0] in others, checked.get(i[0], "")))   # yours first, then the longest unread
    with ThreadPoolExecutor(32) as ex:
        waiting = [ex.submit(check_slowly, items) for items in slow.values()]
        found = {res[0]: res for res in ex.map(check, [i for i in boards.items() if not limited(i[0])])}
        for w in waiting: found.update({res[0]: res for res in w.result()})
    results = [found[b] for b in boards]
    for b, _, _, e in results:
        if limited(b) and e not in ("postponed", "HTTP 429"): checked[b] = now.isoformat()

    main_results = [r for r in results if r[0] not in others]
    good, bad = [r for r in main_results if not r[3]], [r for r in main_results if r[3]]
    print(f"{len(good)} sources read, {len(bad)} failed")
    for b, c, _, e in sorted(bad, key=lambda x: x[3]): print(f"  FAILED {c} ({b}): {e}")
    if others: print(f"{sum(not r[3] for r in results if r[0] in others)} of {len(others)} other boards read")
    if not good: sys.exit("No source could be read. Nothing was saved.")

    new, new_other, broken, catch_up, joined = [], [], [], [], 0
    state["failing"] = {b: f for b, f in state["failing"].items() if b in boards}
    cutoff = (now.date() - dt.timedelta(days=45)).isoformat()
    titles = {k: {s: d for s, d in w.items() if d >= cutoff} for k, w in state.get("titles", {}).items()}
    titles = state["titles"] = {k: w for k, w in titles.items() if w}
    kind = lambda b: b if b in FEEDS else "career page"
    # Job numbers in links show that a feed job is one a career page already gave us.
    numbers = lambda c, url: {f"{norm(c)}|{n}" for n in re.findall(r"\d{6,}", url)}
    names = {**all_others, **mine}
    on_pages = set()
    for b, urls in state["seen"].items():
        if b in names:
            for url in urls: on_pages |= numbers(names[b], url)

    partial = set(state.get("partial", []))   # boards read only through a sitemap so far
    for b, c, jobs, e in results:
        if e:
            if b in others: continue
            f = state["failing"].setdefault(b, {"since": now.isoformat(), "told": first})
            if not f["told"] and now - dt.datetime.fromisoformat(f["since"]) > dt.timedelta(hours=24):
                f["told"] = True; broken.append(f"- {c} (`{b}`): {e}")
            continue
        state["failing"].pop(b, None)
        full = b not in SITEMAP_ONLY
        known = b in state["seen"] and not (full and b in partial)                      # other companies' boards are only recorded the first time
        joined += b not in state["seen"] and b in mine and not first
        if full: partial.discard(b)
        elif not known: partial.add(b)
        old = set(state["seen"].get(b, []))
        for j in jobs:
            tracked = company(j[0]) is not None
            where = titles.setdefault(f"{norm(j[0])}|{re.sub(r'[^a-z0-9]', '', j[1].lower())}", {})
            if b in FEEDS:     # skip if the title is on the career page, or if only the other feed has had it so far
                repeat = "career page" in where or (where and b not in where) or on_pages & numbers(j[0], j[3])
            else:              # other companies are read less often, so a feed may have sent the job already
                repeat = b in others and where and "career page" not in where
            if not known and not first and b in mine:   # one of your boards works for the first time
                if not where and tracked and j[4] not in old: catch_up.append(j)
            elif j[4] not in old and not repeat:
                if tracked and (known or first): new.append(j)
                elif not tracked and known: new_other.append(j)
            where[kind(b)] = today
            if b not in FEEDS: on_pages |= numbers(j[0], j[3])
        state["seen"][b] = sorted(old | {j[4] for j in jobs})

    # Send first, save after, so a failed alert is tried again next time.
    if first:
        extra = sum(len(r[2]) for r in results if r[0] in others)
        send_jobs("Setup works: {n} matching internships open right now at your companies", new,
                  f"\n\n**{len(good)} sources read, {len(bad)} failed.** From now on you only get new postings."
                  + (f" Other companies have {extra} matching internships open, which are saved but not listed here." if others else ""))
        if bad: issue(f"{len(bad)} sources failed on the first run", "\n".join(f"- {c} (`{b}`): {e}" for b, c, _, e in bad))
    else:
        if catch_up: send_jobs((f"{joined} more career pages connected" if joined else "Career pages now read in full") + ": {n} internships already open there", catch_up)
        if new: send_jobs("Your companies: {n} new internship posting(s)", new)
        if new_other: send_jobs("Other companies: {n} new internship posting(s)", new_other)
    if broken: issue("Some sources have failed for a day", "\n".join(broken))
    state["partial"] = sorted(partial)
    with open("seen.json", "w") as f: json.dump(state, f, indent=0, sort_keys=True)
    print(f"{len(new)} new at your companies, {len(new_other)} new at other companies")

if __name__ == "__main__": main()
